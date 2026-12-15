import asyncio
import logging

import flet as ft

from camera_engine import CameraEngine

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

PRESETS = {
    "none": "None",
    "cinematic": "Cinematic (Teal/Orange)",
    "warm": "Golden Warm",
    "cool": "Cyber Cool",
    "bw_noir": "B&W Noir",
}


def main(page: ft.Page):
    page.title = "CamFilter Pro"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.window.width = 1000
    page.window.height = 800
    page.window.bgcolor = "black"

    cameras = CameraEngine.get_available_cameras() or [0]
    engine = CameraEngine(cameras[0])

    def heading(text):
        return ft.Text(text, size=12, weight=ft.FontWeight.BOLD, color="grey")

    def slider(label, attr, low, high, color):
        """Labelled slider bound to an engine attribute."""
        return ft.Column([
            ft.Text(label),
            ft.Slider(
                min=low, max=high, value=getattr(engine, attr), active_color=color,
                on_change=lambda e: setattr(engine, attr, e.control.value),
            ),
        ], spacing=0)

    def dropdown(options, value, on_select):
        return ft.Dropdown(
            options=[ft.DropdownOption(key, text) for key, text in options.items()],
            value=value, on_select=on_select,
            bgcolor="#334155", border_color="transparent", text_size=12, width=300,
        )

    def set_status(text, color):
        status_text.value = text
        status_text.color = color

    def on_broadcast_change(e):
        engine.set_broadcast(e.control.value)
        if e.control.value:
            set_status("BROADCASTING", "red")
        else:
            set_status("PREVIEW ONLY", "green")

    broadcast_switch = ft.Switch(label="Broadcast", on_change=on_broadcast_change, active_color="red")
    status_text = ft.Text("PREVIEW ONLY", color="green", weight=ft.FontWeight.BOLD, size=12)

    sidebar = ft.Container(
        width=320,
        padding=10,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=["#1e293b", "#312e81"],
        ),
        content=ft.Column([
            ft.Text("CAMFILTER PRO", size=20, weight=ft.FontWeight.BOLD, color="white"),
            ft.Divider(color="white24"),

            heading("SOURCE / OUTPUT"),
            dropdown(
                {str(i): f"Camera {i}" for i in cameras}, str(cameras[0]),
                lambda e: engine.set_camera(int(e.control.value)),
            ),
            broadcast_switch,
            ft.Divider(color="white24"),

            heading("ADJUSTMENTS"),
            slider("Brightness", "brightness", 0.0, 2.0, "purple"),
            slider("Contrast", "contrast", 0.0, 2.0, "purple"),
            slider("Saturation", "saturation", 0.0, 2.0, "pink"),
            ft.Switch(
                label="Super Clarity (HDR)", active_color="yellow",
                on_change=lambda e: setattr(engine, "hdr_enabled", e.control.value),
            ),
            ft.Divider(color="white24"),

            heading("ZOOM & PAN"),
            slider("Digital Zoom", "zoom_level", 1.0, 3.0, "orange"),
            slider("Pan X", "pan_x", -1.0, 1.0, "orange"),
            slider("Pan Y", "pan_y", -1.0, 1.0, "orange"),
            ft.Divider(color="white24"),

            heading("COLOR & FX"),
            dropdown(PRESETS, "none", lambda e: setattr(engine, "color_preset", e.control.value)),
            slider("Vignette", "vignette_strength", 0.0, 1.0, "teal"),
            slider("Sharpness", "sharpness", 0.0, 2.0, "teal"),
        ], scroll=ft.ScrollMode.AUTO),
    )

    video = ft.Image(src=b"", fit=ft.BoxFit.CONTAIN, gapless_playback=True, visible=False)
    no_signal = ft.Text("Waiting for camera...", color="grey")
    preview = ft.Container(
        expand=True,
        bgcolor="black",
        content=ft.Stack([
            ft.Container(no_signal, alignment=ft.Alignment.CENTER, left=0, top=0, right=0, bottom=0),
            ft.Container(video, left=0, top=0, right=0, bottom=0),
            ft.Container(status_text, padding=10, bgcolor="#88000000", border_radius=5, top=10, right=10),
        ], expand=True),
    )

    page.add(ft.Row(
        [sidebar, preview], expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH,
    ))
    engine.start()

    async def update_preview():
        while engine.running:
            try:
                if engine.broadcast_failed:
                    engine.broadcast_failed = False
                    broadcast_switch.value = False
                    set_status("VIRTUAL CAMERA UNAVAILABLE - IS OBS INSTALLED?", "orange")
                jpeg = engine.get_preview_jpeg()
                video.visible = jpeg is not None
                if jpeg:
                    video.src = jpeg
                page.update()
            except Exception:
                logging.exception("Preview update failed")
            await asyncio.sleep(1 / 30)

    async def on_window_event(e):
        if e.type == ft.WindowEventType.CLOSE:
            await asyncio.to_thread(engine.stop)  # release the camera before exiting
            await page.window.destroy()

    page.window.prevent_close = True
    page.window.on_event = on_window_event
    page.run_task(update_preview)


if __name__ == "__main__":
    ft.run(main)
