import cv2
import threading
import time
import logging

class CameraEngine:
    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.pending_index = None # For safe switching
        self.running = False
        self.thread = None
        self.cap = None
        self.latest_frame = None
        self.lock = threading.Lock()
        
        # Filter States: Basic
        self.blur_strength = 0 # 0 = off, 1 = on
        self.face_enhance = 0
        self.brightness = 1.0
        self.contrast = 1.0
        
        # Filter States: Zoom and Pan
        self.zoom_level = 1.0
        self.pan_x = 0.0 # -1.0 to 1.0
        self.pan_y = 0.0 # -1.0 to 1.0
        
        # Filter States: Pro / Color
        self.hdr_enabled = False
        self.color_preset = "none" # none, cinematic, warm, cool, bw_noir
        self.saturation = 1.0 # 0.0 to 2.0
        self.vignette_strength = 0.0 # 0.0 to 1.0
        self.sharpness = 0.0 # 0.0 to 2.0
        
        self.broadcast_enabled = False
        self.vcam = None
    
    @staticmethod
    def get_available_cameras(max_check=5):
        available = []
        for i in range(max_check):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                available.append(i)
                cap.release()
        return available
        
    def set_camera(self, index):
        # Non-blocking request to switch
        logging.info(f"Requesting switch to camera index {index}")
        self.pending_index = index
        
    def start(self):
        if self.running:
            return
        
        logging.info(f"Starting CameraEngine on index {self.camera_index}")
        # Initialization happens in loop now for consistency
        self.running = True
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()
        
    def stop(self):
        logging.info("Stopping CameraEngine...")
        self.running = False
        if self.thread:
            self.thread.join()
        if self.cap:
            self.cap.release()
        
        # Cleanup Virtual Camera
        if self.vcam:
            self.vcam.close()
            self.vcam = None
            
        logging.info("CameraEngine stopped.")

    def _open_camera_robust(self, index):
        """Attempts to open camera with resolution fallback: 1080p -> 720p -> Default"""
        resolutions = [
            (1920, 1080), # 1080p
            (1280, 720),  # 720p
            None          # Default
        ]
        
        for res in resolutions:
            cap = cv2.VideoCapture(index)
            if not cap.isOpened():
                continue
                
            if res:
                w, h = res
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
                logging.info(f"Trying camera {index} at {w}x{h}...")
            else:
                logging.info(f"Trying camera {index} at default resolution...")
            
            # Test read
            processed = False
            for _ in range(3): # Try reading a few frames to let it settle
                ret, frame = cap.read()
                if ret:
                    processed = True
                    break
                time.sleep(0.1)
                
            if processed:
                logging.info(f"Camera {index} initialized successfully.")
                return cap
            
            # Failed, release and try next
            logging.warning(f"Failed to read from camera {index} at requested settings.")
            cap.release()
            
        return None

    def _process_loop(self):
        import pyvirtualcam
        
        # Initial Setup
        self.cap = self._open_camera_robust(self.camera_index)
        
        while self.running:
            # Handle Camera Switch
            if self.pending_index is not None:
                if self.pending_index != self.camera_index:
                    prev_index = self.camera_index
                    logging.info(f"Switching camera from {prev_index} to {self.pending_index}...")
                    
                    # Release old
                    if self.cap:
                        self.cap.release()
                        
                    # Try new
                    new_cap = self._open_camera_robust(self.pending_index)
                    
                    if new_cap:
                        self.camera_index = self.pending_index
                        self.cap = new_cap
                    else:
                         logging.error(f"Failed to open camera {self.pending_index}! Reverting to {prev_index}...")
                         # Revert
                         self.camera_index = prev_index
                         self.cap = self._open_camera_robust(self.camera_index)
                         if not self.cap:
                             logging.critical("Fatal: Could not re-open previous camera either.")
                    
                    # Reset VCam to force resolution check
                    if self.vcam:
                        self.vcam.close()
                        self.vcam = None
                        
                self.pending_index = None

            if self.cap is None or not self.cap.isOpened():
                time.sleep(0.5)
                if self.pending_index is None: 
                     self.cap = cv2.VideoCapture(self.camera_index)
                continue
                
            ret, frame = self.cap.read()
            
            if not ret:
                logging.warning("Failed to read frame")
                time.sleep(0.1)
                continue
            
            # Apply Filters
            # Thread-safe read of parameters
            b = self.brightness
            c = self.contrast
            blur = self.blur_strength
            face = self.face_enhance
            
            zoom = self.zoom_level
            px = self.pan_x
            py = self.pan_y
            
            hdr = self.hdr_enabled
            preset = self.color_preset
            sat = self.saturation
            vig = self.vignette_strength
            sharp = self.sharpness
            
            broadcast = self.broadcast_enabled
            
            try:
                from filters import apply_brightness_contrast, apply_zoom, apply_hdr, apply_color_preset, apply_saturation, apply_vignette, apply_sharpness
            except ImportError as e:
                logging.error(f"Import Error in loop: {e}")
                time.sleep(1)
                continue
            
            if zoom > 1.0:
                frame = apply_zoom(frame, zoom_level=zoom, pan_x=px, pan_y=py)
            
            # Legacy filters (Blur/Face) removed
            
            if hdr:
                frame = apply_hdr(frame) # Now uses optimized CLAHE
                
            frame = apply_brightness_contrast(frame, brightness=b, contrast=c)
            
            # Pro Enhancements Application
            if preset != "none":
                frame = apply_color_preset(frame, preset)
            
            if sat != 1.0:
                frame = apply_saturation(frame, sat)
                
            if sharp > 0.0:
                frame = apply_sharpness(frame, sharp)
                
            if vig > 0.0:
                frame = apply_vignette(frame, vig)
            
            with self.lock:
                self.latest_frame = frame
            
            # Virtual Camera Output
            if broadcast:
                try:
                    h, w = frame.shape[:2]
                    
                    if self.vcam is None:
                        # Initialize matching output resolution
                        # fmt = pyvirtualcam.PixelFormat.BGR # OpenCV default
                        self.vcam = pyvirtualcam.Camera(width=w, height=h, fps=20) 
                        logging.info(f"Virtual Camera initialized: {self.vcam.device} at {w}x{h}")
                    elif self.vcam.width != w or self.vcam.height != h:
                         # Re-init if resolution changed
                        self.vcam.close()
                        self.vcam = pyvirtualcam.Camera(width=w, height=h, fps=20)
                        logging.info(f"Virtual Camera re-initialized: {self.vcam.device} at {w}x{h}")

                    # Convert to RGB for pyvirtualcam
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    self.vcam.send(frame_rgb)
                    
                except Exception as e:
                    logging.error(f"Virtual Camera Error: {e}")
                    self.broadcast_enabled = False
            elif self.vcam:
                self.vcam.close()
                self.vcam = None
            
            # Simulate processing time
            time.sleep(1/60) 
 
            
    def get_frame(self):
        with self.lock:
            if self.latest_frame is None:
                return None
            return self.latest_frame.copy()

    def get_frame_base64(self):
        import base64
        frame = self.get_frame()
        if frame is None:
            return None
        
    def get_frame_base64(self, width=640):
        import base64
        frame = self.get_frame()
        if frame is None:
            return None
        
        # Downscale for UI Preview Performance (critical for responsiveness)
        h, w = frame.shape[:2]
        if w > width:
            scale = width / w
            new_h = int(h * scale)
            frame = cv2.resize(frame, (width, new_h), interpolation=cv2.INTER_NEAREST)
        
        # Encode to JPEG
        # Lower quality slightly for speed if needed, but 640p is small enough
        _, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        
        # Convert to base64 string
        img_str = base64.b64encode(buffer).decode('utf-8')
        return img_str
