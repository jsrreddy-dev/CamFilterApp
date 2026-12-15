import logging
import threading
import time

import cv2
import pyvirtualcam

from filters import (
    apply_brightness_contrast,
    apply_color_preset,
    apply_hdr,
    apply_saturation,
    apply_sharpness,
    apply_vignette,
    apply_zoom,
)


class CameraEngine:
    """Captures, filters and broadcasts frames on a background thread.

    The UI sets the filter attributes directly; the loop reads them once per frame.
    """

    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.pending_index = None  # camera requested by the UI, picked up by the loop
        self.running = False
        self.thread = None
        self.cap = None
        self.latest_frame = None
        self.lock = threading.Lock()

        self.brightness = 1.0  # 0.0 to 2.0
        self.contrast = 1.0  # 0.0 to 2.0
        self.saturation = 1.0  # 0.0 to 2.0
        self.hdr_enabled = False
        self.zoom_level = 1.0  # 1.0 to 3.0
        self.pan_x = 0.0  # -1.0 to 1.0
        self.pan_y = 0.0  # -1.0 to 1.0
        self.color_preset = "none"  # none, cinematic, warm, cool, bw_noir
        self.vignette_strength = 0.0  # 0.0 to 1.0
        self.sharpness = 0.0  # 0.0 to 2.0

        self.broadcast_enabled = False
        self.broadcast_failed = False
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
        self.pending_index = index

    def set_broadcast(self, enabled):
        self.broadcast_failed = False
        self.broadcast_enabled = enabled

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        if self.cap:
            self.cap.release()
        self._close_vcam()
        logging.info("CameraEngine stopped.")

    def _close_vcam(self):
        if self.vcam:
            self.vcam.close()
            self.vcam = None

    def _open_camera(self, index):
        """Open a camera at 1080p, falling back to 720p, then its default resolution."""
        for res in ((1920, 1080), (1280, 720), None):
            cap = cv2.VideoCapture(index)
            if cap.isOpened():
                if res:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, res[0])
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, res[1])
                for _ in range(3):  # some cameras drop the first frames
                    if cap.read()[0]:
                        logging.info(f"Camera {index} opened at {res or 'default resolution'}")
                        return cap
                    time.sleep(0.1)
            cap.release()
        logging.error(f"Could not open camera {index}")
        return None

    def _switch_camera(self, index):
        if self.cap:
            self.cap.release()
        self.cap = self._open_camera(index)
        if self.cap:
            self.camera_index = index
        else:
            logging.error(f"Reverting to camera {self.camera_index}")
            self.cap = self._open_camera(self.camera_index)

    def _apply_filters(self, frame):
        frame = apply_zoom(frame, self.zoom_level, self.pan_x, self.pan_y)
        if self.hdr_enabled:
            frame = apply_hdr(frame)
        frame = apply_brightness_contrast(frame, self.brightness, self.contrast)
        frame = apply_color_preset(frame, self.color_preset)
        frame = apply_saturation(frame, self.saturation)
        frame = apply_sharpness(frame, self.sharpness)
        return apply_vignette(frame, self.vignette_strength)

    def _broadcast(self, frame):
        h, w = frame.shape[:2]
        try:
            if self.vcam and (self.vcam.width, self.vcam.height) != (w, h):
                self._close_vcam()
            if self.vcam is None:
                self.vcam = pyvirtualcam.Camera(width=w, height=h, fps=20, fmt=pyvirtualcam.PixelFormat.BGR)
                logging.info(f"Broadcasting to {self.vcam.device} at {w}x{h}")
            self.vcam.send(frame)
        except Exception as e:  # pyvirtualcam backends raise different types
            logging.error(f"Virtual camera error: {e}")
            self._close_vcam()
            self.broadcast_enabled = False
            self.broadcast_failed = True

    def _process_loop(self):
        self.cap = self._open_camera(self.camera_index)

        while self.running:
            # Clear the request before the slow open, so one made meanwhile isn't lost
            index, self.pending_index = self.pending_index, None
            if index is not None and index != self.camera_index:
                self._switch_camera(index)

            if self.cap is None:
                time.sleep(0.5)
                self.cap = self._open_camera(self.camera_index)
                continue

            ret, frame = self.cap.read()
            if not ret:
                logging.warning("Failed to read frame, reopening camera")
                self.cap.release()
                self.cap = None
                with self.lock:
                    self.latest_frame = None
                continue

            frame = self._apply_filters(frame)
            with self.lock:
                self.latest_frame = frame

            if self.broadcast_enabled:
                self._broadcast(frame)
            else:
                self._close_vcam()

            time.sleep(1 / 60)

    def get_preview_jpeg(self, width=640):
        """Latest frame as JPEG bytes, downscaled to keep the UI responsive. None if no frame yet."""
        with self.lock:
            frame = self.latest_frame  # never modified once published, so no copy needed
        if frame is None:
            return None
        h, w = frame.shape[:2]
        if w > width:
            frame = cv2.resize(frame, (width, h * width // w), interpolation=cv2.INTER_AREA)
        return cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()
