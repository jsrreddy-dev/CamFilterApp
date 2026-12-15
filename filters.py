import cv2
import numpy as np
import logging

# MediaPipe helper to avoid import errors crash
mp_selfie_segmentation = None
segmenter = None

def _init_mediapipe():
    global mp_selfie_segmentation, segmenter
    if segmenter is not None:
        return
    
    try:
        # Very explicit import for stubborn environments
        from mediapipe.python.solutions import selfie_segmentation
        mp_selfie_segmentation = selfie_segmentation
        segmenter = mp_selfie_segmentation.SelfieSegmentation(model_selection=1)
        logging.info("MediaPipe Selfie Segmentation initialized successfully.")
    except Exception as e:
        logging.error(f"Failed to initialize MediaPipe: {e}")
        segmenter = False # Sentinel for failure

def apply_brightness_contrast(frame, brightness=1.0, contrast=1.0):
    if brightness == 1.0 and contrast == 1.0:
        return frame
    
    alpha = contrast
    beta_val = (brightness - 1.0) * 100
    
    return cv2.convertScaleAbs(frame, alpha=alpha, beta=beta_val)

def apply_background_blur(frame, blur_intensity=0.5):
    # Lazy init
    _init_mediapipe()
    if not segmenter:
        return frame
        
    try:
        # Performance Optimization:
        h, w = frame.shape[:2]
        
        # 1. Get Mask
        scale = 0.5
        small_frame = cv2.resize(frame, (0,0), fx=scale, fy=scale)
        image_rgb = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
        
        results = segmenter.process(image_rgb)
        
        if results.segmentation_mask is None:
             return frame
             
        mask = cv2.resize(results.segmentation_mask, (w, h))
        condition = np.stack((mask,) * 3, axis=-1) > 0.5
        
        # 2. Optimized Blur
        blur_scale = 0.1 
        small_blur_input = cv2.resize(frame, (0,0), fx=blur_scale, fy=blur_scale)
        blurred_small = cv2.GaussianBlur(small_blur_input, (15, 15), 0)
        blurred_image = cv2.resize(blurred_small, (w, h), interpolation=cv2.INTER_LINEAR)
        
        # Combine
        output_image = np.where(condition, frame, blurred_image)
        return output_image
    except Exception as e:
        return frame

def apply_face_smooth(frame, intensity=0.5):
    # Bilateral filter for skin smoothing
    # Reduced strength to avoid "blurry video" look
    
    # Check resolution to adaptive params
    h, w = frame.shape[:2]
    
    # "Lite" smoothing parameters
    if w >= 1920:
        d = 5
        sigma = 25 # drastically reduced from 75
    else:
        d = 5
        sigma = 25
        
    return cv2.bilateralFilter(frame, d, sigma, sigma)

def apply_hdr(frame, intensity=1.0):
    # cv2.detailEnhance is too slow for real-time video (CPU bound).
    # Use CLAHE (Contrast Limited Adaptive Histogram Equalization) instead.
    # It gives a punchy, high-contrast look similar to HDR instantly.
    
    try:
        # Convert to LAB color space
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # Apply CLAHE to L-channel
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        cl = clahe.apply(l)
        
        # Merge back
        limg = cv2.merge((cl, a, b))
        
        # Convert back to BGR
        final = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
        return final
    except:
        return frame

def apply_saturation(frame, saturation=1.0):
    if saturation == 1.0:
        return frame
    
    # Fast saturation via HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype("float32")
    (h, s, v) = cv2.split(hsv)
    s = s * saturation
    s = np.clip(s, 0, 255)
    hsv = cv2.merge([h, s, v])
    return cv2.cvtColor(hsv.astype("uint8"), cv2.COLOR_HSV2BGR)

def apply_sharpness(frame, intensity=0.0):
    if intensity <= 0.0:
        return frame
        
    # Unsharp Masking
    # Gaussian Blur -> Subtract -> Add back
    # Amount of sharpening roughly proportional to intensity
    
    sigma = 1.0 + intensity # 1.0 to 3.0 range effective
    amount = intensity # 0.0 to 1.0+
    
    blurred = cv2.GaussianBlur(frame, (0, 0), sigma)
    weighted = cv2.addWeighted(frame, 1.0 + amount, blurred, -amount, 0)
    return weighted

def apply_vignette(frame, intensity=0.0):
    if intensity <= 0.0:
        return frame
        
    rows, cols = frame.shape[:2]
    
    # Create kernels (could be optimized by caching if size doesn't change)
    # Generating gaussian kernel
    kernel_x = cv2.getGaussianKernel(cols, cols/2.5) # 2.5 is spread
    kernel_y = cv2.getGaussianKernel(rows, rows/2.5)
    kernel = kernel_y * kernel_x.T
    
    # Normalize kernel to have max at center (mostly white) and falloff
    mask = kernel / kernel.max()
    
    # Adjust intensity: 0 means no vignette (mask=1), 1 means full vignette
    # We want mask to go from 1.0 to (1-intensity) at edges?
    # Actually standard multiply is: Result = Image * Mask
    # But we want to control strength.
    
    # Interpolate between 1.0 and Mask based on intensity
    # FinalVignette = 1.0*(1-intensity) + Mask*intensity  <-- Logic check?
    # If intensity 0 -> 1.0 (white). If intensity 1 -> Mask.
    
    mask_final = (1.0 - intensity) + (mask * intensity)
    mask_final = np.clip(mask_final, 0, 1)
    
    # Apply to all channels
    vignette_layer = np.dstack((mask_final, mask_final, mask_final))
    output = np.copy(frame) * vignette_layer
    return output.astype(np.uint8)

def apply_color_preset(frame, preset="none"):
    if preset == "none":
        return frame
        
    # Simulated Color Grading (Cheap & Fast)
    if preset == "cinematic":
        # Teal Shadows, Orange Highlights
        # Simple implementation: Blue channel boost in lows, Red boost in highs
        
        # 1. Lookup Table approach is best but complex to gen here.
        # 2. Math simulation
        
        b, g, r = cv2.split(frame)
        
        # Push Blue in shadows (Teal)
        b = cv2.add(b, 20)
        # Push Red in highlights (Orange)
        r = cv2.add(r, 20)
        
        # Desaturate slightly for "mood"
        merged = cv2.merge((b, g, r))
        fps_cheap_sat = apply_saturation(merged, 0.9)
        
        # Add contrast (S-curve simulation via cheap math)
        # Just use our existing contrast boost logic if needed, but let's assume preset just changes color
        return fps_cheap_sat

    elif preset == "warm":
        # Golden hour: Boost Red/Green, lower Blue
        b, g, r = cv2.split(frame)
        r = cv2.add(r, 30)
        g = cv2.add(g, 10)
        b = cv2.subtract(b, 20)
        return cv2.merge((b, g, r))
        
    elif preset == "cool":
        # Cold: Boost Blue
        b, g, r = cv2.split(frame)
        b = cv2.add(b, 30)
        r = cv2.subtract(r, 10)
        return cv2.merge((b, g, r))
        
    elif preset == "bw_noir":
        # High contrast B&W
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.convertScaleAbs(gray, alpha=1.2, beta=-10) # Contrast boost
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        
    return frame

def apply_zoom(frame, zoom_level=1.0, pan_x=0.0, pan_y=0.0):
    # ... (existing zoom logic)
    # pan_x: -1.0 (left) to 1.0 (right)
    # pan_y: -1.0 (top) to 1.0 (bottom)
    
    if zoom_level <= 1.0:
        return frame
        
    h, w = frame.shape[:2]
    new_w = int(w / zoom_level)
    new_h = int(h / zoom_level)
    
    # Calculate Center with Pan Offset
    # Max offset is half the difference between original and new size
    max_offset_x = (w - new_w) // 2
    max_offset_y = (h - new_h) // 2
    
    offset_x = int(pan_x * max_offset_x)
    offset_y = int(pan_y * max_offset_y)
    
    center_x = (w // 2) + offset_x
    center_y = (h // 2) + offset_y
    
    # Calculate crop coordinates
    x1 = center_x - (new_w // 2)
    y1 = center_y - (new_h // 2)
    x2 = x1 + new_w
    y2 = y1 + new_h
    
    # Clamp bounds (double check to prevent crash)
    x1 = max(0, x1)
    y1 = max(0, y1)
    x2 = min(w, x2)
    y2 = min(h, y2)
    
    # Adjust if clamping changed size (rare if math is right, but safe)
    # Actually, clamping x1/y1 might shrink the box if we are at edge.
    # Better logic: ensure x1/y1 are valid start points.
    
    x1 = max(0, min(x1, w - new_w))
    y1 = max(0, min(y1, h - new_h))
    x2 = x1 + new_w
    y2 = y1 + new_h
    
    cropped = frame[y1:y2, x1:x2]
    
    # Use Lanczos4 for high quality downscaling/upscaling
    zoomed = cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LANCZOS4)
    
    # Apply subtle sharpening to recover some perceived detail
    # Unsharp mask: Original + (Original - Blurred) * Amount
    gaussian = cv2.GaussianBlur(zoomed, (0, 0), 2.0)
    zoomed = cv2.addWeighted(zoomed, 1.5, gaussian, -0.5, 0)
    
    return zoomed
