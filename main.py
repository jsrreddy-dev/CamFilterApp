import flet as ft
from camera_engine import CameraEngine
import logging
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main(page: ft.Page):
    page.title = "CamFilter Pro"
    page.title = "CamFilter Pro"
    page.theme_mode = "dark" # String literal is safer
    page.padding = 0
    page.window_width = 1000
    page.window_height = 800
    page.window_bgcolor = "black" # Seamless look
    
    # Initialize Camera Engine (Headless for now until integrated)
    camera_engine = CameraEngine()
    
    # Define Layout Components
    
    # Control Callbacks
    def on_camera_change(e):
        val = int(e.control.value)
        camera_engine.set_camera(val) # Switch camera with revert logic

    def on_brightness_change(e):
        camera_engine.brightness = e.control.value
    
    def on_contrast_change(e):
        camera_engine.contrast = e.control.value
        
    def on_blur_change(e):
        camera_engine.blur_strength = 1 if e.control.value else 0
        
    def on_face_change(e):
        camera_engine.face_enhance = 1 if e.control.value else 0
        
    def on_hdr_change(e):
        camera_engine.hdr_enabled = e.control.value
        
    def on_zoom_change(e):
        camera_engine.zoom_level = e.control.value
        
    def on_pan_x_change(e):
        camera_engine.pan_x = e.control.value
        
    def on_pan_y_change(e):
        camera_engine.pan_y = e.control.value
        
    def on_preset_change(e):
        camera_engine.color_preset = e.control.value
        
    def on_sat_change(e):
        camera_engine.saturation = e.control.value
    
    def on_sharp_change(e):
        camera_engine.sharpness = e.control.value
        
    def on_vig_change(e):
        camera_engine.vignette_strength = e.control.value
        
    def on_broadcast_change(e):
        camera_engine.broadcast_enabled = e.control.value
        status_text.value = "BROADCASTING" if e.control.value else "PREVIEW ONLY"
        status_text.color = "red" if e.control.value else "green"
        status_text.update()

    # Populate Cameras
    # Note: Flet UI is built once main runs. Probing might block briefly.
    available_cams = CameraEngine.get_available_cameras()
    cam_options = [ft.dropdown.Option(str(i), f"Camera {i}") for i in available_cams]
    if not cam_options:
        cam_options = [ft.dropdown.Option("0", "Default Camera")]
    
    camera_dropdown = ft.Dropdown(
        options=cam_options,
        value=str(available_cams[0]) if available_cams else "0",
        bgcolor="#33ffffff",
        border_color="transparent",
        text_size=12,
    )
    camera_dropdown.on_change = on_camera_change

    # Sidebar Content Split into Tabs for Organization
    
    # 1. Basic Controls Tab
    tab_basic = ft.Column([
        ft.Text("SOURCE", size=12, weight="bold", color="grey"),
        camera_dropdown,
        ft.Divider(color="white24"),
        
        ft.Text("OUTPUT", size=12, weight="bold", color="grey"),
        ft.Switch(label="Broadcast (Virtual Cam)", on_change=on_broadcast_change, active_color="red"),
        ft.Divider(color="white24"),
        
        ft.Text("ADJUSTMENTS", size=12, weight="bold", color="grey"),
        ft.Text("Brightness"),
        ft.Slider(min=0.0, max=2.0, value=1.0, on_change=on_brightness_change, active_color="purple"),
        ft.Text("Contrast"),
        ft.Slider(min=0.0, max=2.0, value=1.0, on_change=on_contrast_change, active_color="purple"),
        
        ft.Text("Saturation"),
        ft.Slider(min=0.0, max=2.0, value=1.0, on_change=on_sat_change, active_color="pink"),
    ], scroll="auto", expand=True)

    # 2. Pro / Creative Tab
    
    preset_opt = [
        ft.dropdown.Option("none", "None"),
        ft.dropdown.Option("cinematic", "Cinematic (Teal/Orange)"),
        ft.dropdown.Option("warm", "Golden Warm"),
        ft.dropdown.Option("cool", "Cyber Cool"),
        ft.dropdown.Option("bw_noir", "B&W Noir"),
    ]
    
    preset_dropdown = ft.Dropdown(
        options=preset_opt,
        value="none",
        bgcolor="#33ffffff",
        border_color="transparent",
        text_size=12
    )
    preset_dropdown.on_change = on_preset_change

    tab_pro = ft.Column([
        ft.Text("AI ENHANCERS", size=12, weight="bold", color="grey"),
        ft.Switch(label="Super Clarity (HDR)", on_change=on_hdr_change, active_color="yellow"), # Renamed for user
        ft.Switch(label="Face Enhance", on_change=on_face_change, active_color="pink"),
        ft.Switch(label="Background Blur", on_change=on_blur_change, active_color="cyan"),
        ft.Divider(color="white24"),
        
        ft.Text("ZOOM & PAN", size=12, weight="bold", color="grey"),
        ft.Text("Digital Zoom"),
        ft.Slider(min=1.0, max=3.0, value=1.0, on_change=on_zoom_change, active_color="orange"),
        ft.Text("Pan X / Y"),
        ft.Slider(min=-1.0, max=1.0, value=0.0, on_change=on_pan_x_change, active_color="orange"),
        ft.Slider(min=-1.0, max=1.0, value=0.0, on_change=on_pan_y_change, active_color="orange"),
        ft.Divider(color="white24"),
        
        ft.Text("COLOR GRADE", size=12, weight="bold", color="grey"),
        preset_dropdown,
        ft.Text("Vignette"),
        ft.Slider(min=0.0, max=1.0, value=0.0, on_change=on_vig_change, active_color="teal"),
        ft.Text("Sharpness"),
        ft.Slider(min=0.0, max=2.0, value=0.0, on_change=on_sharp_change, active_color="teal"),
        
    ], scroll="auto", expand=True)

    # Sidebar Content - Combined for robustness
    # Tabs proved unstable in this env, reverting to clean scrolling list
    
    sidebar_content = ft.Column([
        ft.Text("CAMFILTER PRO", size=20, weight="bold", color="white"),
        ft.Divider(color="white24"),
        
        # --- BASIC SECTION ---
        ft.Text("SOURCE / OUTPUT", size=12, weight="bold", color="grey"),
        camera_dropdown,
        ft.Switch(label="Broadcast", on_change=on_broadcast_change, active_color="red"),
        ft.Divider(color="white24"),
        
        ft.Text("ADJUSTMENTS", size=12, weight="bold", color="grey"),
        ft.Text("Brightness"),
        ft.Slider(min=0.0, max=2.0, value=1.0, on_change=on_brightness_change, active_color="purple"),
        ft.Text("Contrast"),
        ft.Slider(min=0.0, max=2.0, value=1.0, on_change=on_contrast_change, active_color="purple"),
        ft.Text("Saturation"),
        ft.Slider(min=0.0, max=2.0, value=1.0, on_change=on_sat_change, active_color="pink"),
        ft.Divider(color="white24"),

        # --- PRO SECTION ---
        ft.Text("AI ENHANCERS", size=12, weight="bold", color="grey"),
        ft.Switch(label="Super Clarity (HDR)", on_change=on_hdr_change, active_color="yellow"),
        # Removed Blur and Face Enhance as per request
        ft.Divider(color="white24"),
        
        ft.Text("ZOOM & PAN", size=12, weight="bold", color="grey"),
        ft.Text("Digital Zoom"),
        ft.Slider(min=1.0, max=3.0, value=1.0, on_change=on_zoom_change, active_color="orange"),
        ft.Text("Pan X / Y"),
        ft.Slider(min=-1.0, max=1.0, value=0.0, on_change=on_pan_x_change, active_color="orange"),
        ft.Slider(min=-1.0, max=1.0, value=0.0, on_change=on_pan_y_change, active_color="orange"),
        ft.Divider(color="white24"),
        
        ft.Text("COLOR & FX", size=12, weight="bold", color="grey"),
        preset_dropdown,
        ft.Text("Vignette"),
        ft.Slider(min=0.0, max=1.0, value=0.0, on_change=on_vig_change, active_color="teal"),
        ft.Text("Sharpness"),
        ft.Slider(min=0.0, max=2.0, value=0.0, on_change=on_sharp_change, active_color="teal"),
        
    ], scroll="auto", expand=True)

    # Sidebar Container
    sidebar = ft.Container(
        width=320, 
        gradient=ft.LinearGradient(
            begin=ft.alignment.Alignment(-1, -1),
            end=ft.alignment.Alignment(1, 1),
            colors=["#1e293b", "#312e81"],
        ),
        padding=10,
        content=sidebar_content
    )
    
    # Status Overlay
    status_text = ft.Text("PREVIEW ONLY", color="green", weight="bold", size=12)
    
    # Main Preview Area
    video_control = ft.Image(
        src="",
        width=1280,
        height=720,
        fit="contain", # String literal safer than ft.ImageFit.CONTAIN
        gapless_playback=True,
    )

    preview_area = ft.Container(
        expand=True,
        bgcolor="black",
        alignment=ft.alignment.Alignment(0, 0), # center
        content=ft.Stack([
            video_control,
            ft.Container(content=status_text, padding=10, bgcolor="#88000000", border_radius=5, top=10, right=10) # black54
        ])
    )
    
    # App Layout
    layout = ft.Row(
        [sidebar, preview_area],
        expand=True,
        spacing=0
    )
    
    page.add(layout)
    
    # Start the camera engine
    camera_engine.start()

    import asyncio
    app_running = True
    
    async def update_frame_async():
        """Async task for continuous video updates - works reliably in packaged apps"""
        while app_running:
            try:
                img_b64 = camera_engine.get_frame_base64()
                if img_b64:
                    video_control.src = f"data:image/jpeg;base64,{img_b64}"
                    # Force page update for packaged app
                    page.update()
            except Exception as e:
                logging.error(f"Update Loop Error: {e}")
                if not app_running:
                    break
            await asyncio.sleep(0.033)  # ~30 FPS

    # Start async update task
    page.run_task(update_frame_async)

    def on_window_event(e):
        nonlocal app_running
        if e.data == "close":
            app_running = False
            camera_engine.stop()
            page.window_destroy()

    page.window_prevent_close = True
    page.on_window_event = on_window_event

if __name__ == "__main__":
    ft.app(target=main) # Keep ft.app for now as run() behavior might differ slightly in packaging, deprecation is fine.
