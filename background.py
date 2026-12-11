
import threading
import tkinter as tk

import pystray
from PIL import Image, ImageDraw


class BackgroundManager:

    def __init__(self, root, on_exit):
        self.root = root
        self.on_exit = on_exit
        self.icon = None
        self.tray_thread = None
        self.exiting = False

    def create_icon_image(self):
        image = Image.new("RGBA", (64, 64), (15, 35, 60, 255))
        draw = ImageDraw.Draw(image)

        # Turkuaz zil simgesi
        draw.ellipse(
            (19, 13, 45, 43),
            fill=(20, 184, 166, 255)
        )

        draw.rectangle(
            (16, 35, 48, 43),
            fill=(20, 184, 166, 255)
        )

        draw.ellipse(
            (27, 43, 37, 51),
            fill=(229, 185, 78, 255)
        )

        return image

    def show_window(self, icon=None, item=None):
        if self.exiting:
            return

        self.root.after(0, self._show_window)

    def _show_window(self):
        if self.exiting:
            return

        self.root.deiconify()
        self.root.lift()

    def hide_window(self):
        if self.exiting:
            return

        self.root.withdraw()

    def on_window_close(self):
        """Pencere kapatma tuşuna basılınca gizle."""
        self.hide_window()

    def start(self):
        if self.icon is not None:
            return

        menu = pystray.Menu(
            pystray.MenuItem(
                "EROĞLU ZİL'i Aç",
                self.show_window,
                default=True
            ),
            pystray.MenuItem(
                "Programdan Çık",
                self.exit_program
            )
        )

        self.icon = pystray.Icon(
            "ErogluZil",
            self.create_icon_image(),
            "EROĞLU ZİL",
            menu
        )

        self.tray_thread = threading.Thread(
            target=self.icon.run,
            daemon=True
        )

        self.tray_thread.start()

    def exit_program(self, icon=None, item=None):
        if self.exiting:
            return

        self.exiting = True

        if self.icon is not None:
            self.icon.stop()
            self.icon = None

        self.root.after(0, self._finish_exit)

    def _finish_exit(self):
        try:
            self.on_exit()
        finally:
            self.root.destroy()
