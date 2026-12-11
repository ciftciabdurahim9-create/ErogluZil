
import threading
import queue
import tkinter as tk

import pystray
from PIL import Image, ImageDraw


class BackgroundManager:

    def __init__(self, root, on_exit):
        self.root = root
        self.on_exit = on_exit

        self.icon = None
        self.tray_thread = None

        self.commands = queue.Queue()
        self.exiting = False
        self.started = False

    # --------------------------------------
    # TEPSİ SİMGESİ
    # --------------------------------------

    def create_icon_image(self):
        image = Image.new(
            "RGBA",
            (64, 64),
            (15, 35, 60, 255)
        )

        draw = ImageDraw.Draw(image)

        draw.ellipse(
            (19, 10, 45, 43),
            fill=(20, 184, 166, 255)
        )

        draw.rectangle(
            (16, 34, 48, 43),
            fill=(20, 184, 166, 255)
        )

        draw.ellipse(
            (27, 43, 37, 51),
            fill=(229, 185, 78, 255)
        )

        return image

    # --------------------------------------
    # TEPSİ MENÜ KOMUTLARI
    # --------------------------------------

    def show_window(self, icon=None, item=None):
        if not self.exiting:
            self.commands.put("show")

    def hide_window(self):
        if not self.exiting:
            self.commands.put("hide")

    def exit_program(self, icon=None, item=None):
        if not self.exiting:
            self.commands.put("exit")

    # --------------------------------------
    # PENCERE KONTROLLERİ
    # --------------------------------------

    def on_window_close(self):
        """X tuşuna basıldığında pencereyi gizle."""
        self.hide_window()

    def _show_window(self):
        if self.exiting:
            return

        self.root.deiconify()
        self.root.lift()

    def _hide_window(self):
        if self.exiting:
            return

        self.root.withdraw()

    # --------------------------------------
    # KOMUT KUYRUĞU
    # --------------------------------------

    def process_commands(self):
        if self.exiting:
            return

        try:
            while True:
                command = self.commands.get_nowait()

                if command == "show":
                    self._show_window()

                elif command == "hide":
                    self._hide_window()

                elif command == "exit":
                    self._finish_exit()
                    return

        except queue.Empty:
            pass

        self.root.after(100, self.process_commands)

    # --------------------------------------
    # SİSTEM TEPSİSİNİ BAŞLAT
    # --------------------------------------

    def start(self):
        if self.started:
            return

        self.started = True

        menu = pystray.Menu(
            pystray.MenuItem(
                "EROĞLU ZİL'i Aç",
                self.show_window,
                default=True
            ),
            pystray.MenuItem(
                "Pencereyi Gizle",
                self.hide_window
            ),
            pystray.Menu.SEPARATOR,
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

        self.root.after(100, self.process_commands)

    # --------------------------------------
    # TAMAMEN KAPAT
    # --------------------------------------

    def _finish_exit(self):
        if self.exiting:
            return

        self.exiting = True

        try:
            if self.icon is not None:
                self.icon.stop()
                self.icon = None

            self.on_exit()

        finally:
            self.root.destroy()
            
