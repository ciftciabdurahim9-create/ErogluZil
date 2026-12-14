
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime, timedelta
from pathlib import Path

from services import (
    load_settings,
    save_settings,
    copy_music,
    delete_music,
    AudioEngine,
    MUSIC_DIR,
    set_autostart
)

from background import BackgroundManager


SCHOOL = "EROĞLU NURİ İMAM HATİP LİSESİ"

BG = "#102D48"
PANEL = "#173B59"
TURQUOISE = "#087E91"
LIGHT = "#50C7CF"
WHITE = "#FFFFFF"
MUTED = "#AFC5D5"


class ErogluZil:

    def __init__(self, root):
        self.root = root
        self.root.title("EROĞLU ZİL | Yönetim Sistemi")
        self.root.geometry("1250x800")
        self.root.minsize(1000, 650)
        self.root.configure(bg=BG)

        self.settings = load_settings()
        self.audio = AudioEngine()
        self.last_played = set()
        self.current_channel = None
        self.exiting = False

        self.background = BackgroundManager(
            self.root,
            self.shutdown
        )

        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.style.configure(
            "Treeview",
            background=WHITE,
            foreground=BG,
            rowheight=35,
            fieldbackground=WHITE,
            font=("Segoe UI", 9)
        )

        self.style.configure(
            "Treeview.Heading",
            background=TURQUOISE,
            foreground=WHITE,
            font=("Segoe UI", 9, "bold")
        )

        self.build_header()
        self.build_dashboard()
        self.build_table()
        self.build_bottom()

        self.update_status()
        self.update_clock()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.background.on_window_close
        )

        self.background.start()
        self.root.after(500, self.scheduler)

    # ------------------------------------------
    # ÜST ALAN
    # ------------------------------------------

    def build_header(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=25, pady=(20, 10))

        tk.Label(
            header,
            text="EROĞLU ZİL",
            bg=BG,
            fg=WHITE,
            font=("Segoe UI", 27, "bold")
        ).pack(anchor="w")

        tk.Label(
            header,
            text=SCHOOL + " | OKUL ZİL YÖNETİM SİSTEMİ",
            bg=BG,
            fg=LIGHT,
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

    # ------------------------------------------
    # GÖSTERGE PANELİ
    # ------------------------------------------

    def build_dashboard(self):
        panel = tk.Frame(self.root, bg=PANEL)
        panel.pack(fill="x", padx=25, pady=10)

        left = tk.Frame(panel, bg=PANEL)
        left.pack(side="left", padx=20, pady=15)

        tk.Label(
            left,
            text="SİSTEM SAATİ",
            bg=PANEL,
            fg=MUTED,
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        self.clock = tk.Label(
            left,
            text="--:--:--",
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 26, "bold")
        )
        self.clock.pack(anchor="w")

        self.next_bell_label = tk.Label(
            left,
            text="Sonraki zil: Hesaplanıyor...",
            bg=PANEL,
            fg=LIGHT,
            font=("Segoe UI", 10, "bold")
        )
        self.next_bell_label.pack(anchor="w", pady=(5, 0))

        right = tk.Frame(panel, bg=PANEL)
        right.pack(side="right", padx=20, pady=15)

        self.status = tk.Label(
            right,
            text="SİSTEM KAPALI",
            bg=PANEL,
            fg="#FF7777",
            font=("Segoe UI", 11, "bold")
        )
        self.status.pack(pady=5)

        self.system_button = tk.Button(
            right,
            text="SİSTEMİ BAŞLAT",
            command=self.toggle_system,
            bg=TURQUOISE,
            fg=WHITE,
            activebackground=LIGHT,
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=20,
            pady=8
        )
        self.system_button.pack()

        volume_frame = tk.Frame(right, bg=PANEL)
        volume_frame.pack(pady=(10, 0))

        tk.Label(
            volume_frame,
            text="SES",
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=5)

        self.volume_var = tk.IntVar(
            value=int(self.settings.get("volume", 80))
        )

        self.volume_scale = tk.Scale(
            volume_frame,
            from_=0,
            to=100,
            orient="horizontal",
            variable=self.volume_var,
            command=self.change_volume,
            bg=PANEL,
            fg=WHITE,
            troughcolor=BG,
            highlightthickness=0,
            length=130
        )
        self.volume_scale.pack(side="left")

        self.autostart_var = tk.BooleanVar(
            value=bool(self.settings.get("autostart", False))
        )

        tk.Checkbutton(
            right,
            text="Windows açılışında başlat",
            variable=self.autostart_var,
            command=self.toggle_autostart,
            bg=PANEL,
            fg=WHITE,
            selectcolor=BG,
            activebackground=PANEL,
            activeforeground=WHITE,
            font=("Segoe UI", 9)
        ).pack(pady=5)

    # ------------------------------------------
    # ZİL TABLOSU
    # ------------------------------------------

    def build_table(self):
        container = tk.Frame(self.root, bg=BG)

        container.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=10
        )

        title_row = tk.Frame(container, bg=BG)
        title_row.pack(fill="x", pady=(0, 10))

        tk.Label(
            title_row,
            text="GÜNLÜK DERS VE ZİL PROGRAMI",
            bg=BG,
            fg=WHITE,
            font=("Segoe UI", 14, "bold")
        ).pack(side="left")

        tk.Label(
            title_row,
            text="30 BAĞIMSIZ ZİL",
            bg=BG,
            fg=LIGHT,
            font=("Segoe UI", 9, "bold")
        ).pack(side="right")

        columns = (
            "lesson",
            "name",
            "type",
            "time",
            "enabled",
            "music"
        )

        self.table = ttk.Treeview(
            container,
            columns=columns,
            show="headings"
        )

        headings = {
            "lesson": "DERS",
            "name": "ZİL ADI",
            "type": "ZİL TÜRÜ",
            "time": "SAAT",
            "enabled": "DURUM",
            "music": "MÜZİK"
        }

        widths = {
            "lesson": 65,
            "name": 260,
            "type": 150,
            "time": 100,
            "enabled": 100,
            "music": 300
        }

        for col in columns:
            self.table.heading(
                col,
                text=headings[col]
            )

            self.table.column(
                col,
                anchor="center",
                width=widths[col]
            )

        scrollbar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=self.table.yview
        )

        self.table.configure(
            yscrollcommand=scrollbar.set
        )

        self.table.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.refresh_table()

        self.table.bind(
            "<Double-1>",
            lambda event: self.edit_selected()
        )

    def type_name(self, bell_type):
        return {
            "student": "Öğrenci Giriş",
            "teacher": "Öğretmen Giriş",
            "end": "Ders Bitiş"
        }.get(bell_type, bell_type)

    def refresh_table(self):
        for item in self.table.get_children():
            self.table.delete(item)

        for bell in self.settings["bells"]:
            music_name = (
                Path(bell["music"]).name
                if bell.get("music")
                else "Seçilmedi"
            )

            self.table.insert(
                "",
                "end",
                iid=bell["id"],
                values=(
                    f'{bell["lesson"]}. Ders',
                    bell["name"],
                    self.type_name(bell["type"]),
                    bell["time"],
                    "AKTİF" if bell["enabled"] else "PASİF",
                    music_name
                )
            )

    # ------------------------------------------
    # ALT BUTONLAR
    # ------------------------------------------

    def build_bottom(self):
        bottom = tk.Frame(self.root, bg=BG)

        bottom.pack(
            fill="x",
            padx=25,
            pady=(5, 20)
        )

        buttons = [
            ("ZİLİ DÜZENLE", self.edit_selected),
            ("MANUEL ZİL ÇAL", self.manual_play),
            ("TÜM SESLERİ DURDUR", self.stop_audio),
            ("MÜZİK KÜTÜPHANESİ", self.music_library),
            ("İSTİKLAL MARŞI", self.special_event),
            ("AYARLARI KAYDET", self.save_all)
        ]

        for label, command in buttons:
            tk.Button(
                bottom,
                text=label,
                command=command,
                bg=TURQUOISE,
                fg=WHITE,
                activebackground=LIGHT,
                relief="flat",
                font=("Segoe UI", 8, "bold"),
                padx=9,
                pady=11
            ).pack(side="left", padx=3)
        
    # ------------------------------------------
    # SAAT VE DURUM
    # ------------------------------------------

    def update_clock(self):
        if self.exiting:
            return

        now = datetime.now()
        self.clock.config(text=now.strftime("%H:%M:%S"))
        self.update_next_bell()

        self.root.after(1000, self.update_clock)

    def update_status(self):
        if self.settings["system_enabled"]:
            self.status.config(
                text="SİSTEM AKTİF",
                fg=LIGHT
            )
            self.system_button.config(
                text="SİSTEMİ DURDUR"
            )
        else:
            self.status.config(
                text="SİSTEM KAPALI",
                fg="#FF7777"
            )
            self.system_button.config(
                text="SİSTEMİ BAŞLAT"
            )

    def toggle_system(self):
        self.settings["system_enabled"] = not self.settings["system_enabled"]
        self.save_all()

    def toggle_autostart(self):
        enabled = self.autostart_var.get()

        try:
            success = set_autostart(enabled)

            if not success:
                raise RuntimeError(
                    "Windows otomatik başlatma ayarı uygulanamadı."
                )

            self.settings["autostart"] = enabled
            save_settings(self.settings)

            messagebox.showinfo(
                "Otomatik Başlatma",
                "Otomatik başlatma ayarı güncellendi."
            )

        except Exception as error:
            self.autostart_var.set(not enabled)

            messagebox.showerror(
                "Ayar hatası",
                str(error)
            )

    def change_volume(self, value):
        volume = int(float(value))
        self.settings["volume"] = volume
        self.audio.set_volume(volume)
        save_settings(self.settings)

    # ------------------------------------------
    # SONRAKİ ZİL GERİ SAYIMI
    # ------------------------------------------

    def update_next_bell(self):
        now = datetime.now()
        upcoming = []

        if self.settings["system_enabled"]:
            for bell in self.settings["bells"]:
                if not bell.get("enabled"):
                    continue

                try:
                    hour, minute = map(
                        int,
                        bell["time"].split(":")
                    )

                    target = now.replace(
                        hour=hour,
                        minute=minute,
                        second=0,
                        microsecond=0
                    )

                    if target <= now:
                        target += timedelta(days=1)

                    upcoming.append(
                        (target, bell["name"])
                    )

                except (ValueError, TypeError):
                    continue

            event = self.settings["special_events"]["istiklal_marsi"]

            if event.get("enabled"):
                try:
                    hour, minute = map(
                        int,
                        event["time"].split(":")
                    )

                    target = now.replace(
                        hour=hour,
                        minute=minute,
                        second=0,
                        microsecond=0
                    )

                    if target <= now:
                        target += timedelta(days=1)

                    upcoming.append(
                        (target, "İstiklal Marşı")
                    )

                except (ValueError, TypeError):
                    pass

        if not upcoming:
            self.next_bell_label.config(
                text="Sonraki zil: Planlanmadı"
            )
            return

        target, name = min(
            upcoming,
            key=lambda item: item[0]
        )

        remaining = target - now
        seconds = max(0, int(remaining.total_seconds()))

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        self.next_bell_label.config(
            text=(
                f"Sonraki: {name} | "
                f"{target.strftime('%H:%M')} | "
                f"{hours:02}:{minutes:02}:{secs:02}"
            )
        )

    # ------------------------------------------
    # ZİL SEÇİMİ VE DÜZENLEME
    # ------------------------------------------

    def selected_bell(self):
        selection = self.table.selection()

        if not selection:
            messagebox.showwarning(
                "Seçim",
                "Önce düzenlemek istediğin zili seç."
            )
            return None

        bell_id = selection[0]

        for bell in self.settings["bells"]:
            if bell["id"] == bell_id:
                return bell

        return None

    def edit_selected(self):
        bell = self.selected_bell()

        if bell is None:
            return

        window = tk.Toplevel(self.root)
        window.title("Zil Düzenle")
        window.geometry("460x470")
        window.configure(bg=BG)
        window.resizable(False, False)
        window.transient(self.root)
        window.grab_set()

        name_var = tk.StringVar(value=bell["name"])
        time_var = tk.StringVar(value=bell["time"])
        enabled_var = tk.BooleanVar(value=bell["enabled"])
        music_var = tk.StringVar(value=bell.get("music", ""))

        def field(label, variable):
            tk.Label(
                window,
                text=label,
                bg=BG,
                fg=LIGHT,
                font=("Segoe UI", 10, "bold")
            ).pack(anchor="w", padx=30, pady=(8, 3))

            tk.Entry(
                window,
                textvariable=variable,
                font=("Segoe UI", 11),
                width=42
            ).pack(padx=30)

        tk.Label(
            window,
            text="ZİL AYARLARI",
            bg=BG,
            fg=WHITE,
            font=("Segoe UI", 17, "bold")
        ).pack(pady=15)

        field("Zil adı", name_var)
        field("Saat (SS:DD)", time_var)

        tk.Checkbutton(
            window,
            text="Bu zil aktif olsun",
            variable=enabled_var,
            bg=BG,
            fg=WHITE,
            selectcolor=PANEL,
            activebackground=BG,
            activeforeground=WHITE
        ).pack(anchor="w", padx=30, pady=15)

        tk.Label(
            window,
            text="Müzik dosyası",
            bg=BG,
            fg=LIGHT,
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", padx=30)

        music_frame = tk.Frame(window, bg=BG)
        music_frame.pack(fill="x", padx=30, pady=5)

        tk.Entry(
            music_frame,
            textvariable=music_var,
            width=30
        ).pack(side="left")

        def choose_music():
            path = filedialog.askopenfilename(
                title="Zil müziği seç",
                filetypes=[
                    ("Ses dosyaları", "*.mp3 *.wav *.ogg")
                ]
            )

            if path:
                try:
                    music_var.set(copy_music(path))
                except Exception as error:
                    messagebox.showerror(
                        "Müzik hatası",
                        str(error)
                    )

        tk.Button(
            music_frame,
            text="SEÇ",
            command=choose_music,
            bg=TURQUOISE,
            fg=WHITE,
            relief="flat"
        ).pack(side="left", padx=5)

        def save_edit():
            name = name_var.get().strip()
            bell_time = time_var.get().strip()

            try:
                datetime.strptime(bell_time, "%H:%M")
            except ValueError:
                messagebox.showerror(
                    "Hatalı saat",
                    "Saati 08:30 biçiminde gir."
                )
                return

            if not name:
                messagebox.showerror(
                    "Hatalı isim",
                    "Zil adı boş olamaz."
                )
                return

            music = music_var.get().strip()

            if music and not Path(music).is_file():
                messagebox.showerror(
                    "Müzik bulunamadı",
                    "Seçilen müzik dosyası bulunamadı."
                )
                return

            bell["name"] = name
            bell["time"] = bell_time
            bell["enabled"] = enabled_var.get()
            bell["music"] = music
            if self.save_all():
                window.destroy()

        tk.Button(
            window,
            text="KAYDET",
            command=save_edit,
            bg=TURQUOISE,
            fg=WHITE,
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=30,
            pady=10
        ).pack(pady=20)

    # ------------------------------------------
    # MÜZİK ÇALMA SİSTEMİ
    # ------------------------------------------

    def play_file(self, path):
        if not self.audio.available:
            messagebox.showerror(
                "Ses sistemi",
                "Ses sistemi başlatılamadı."
            )
            return

        try:
            self.current_channel = self.audio.play(
                path,
                self.settings.get("volume", 80)
            )

        except Exception as error:
            messagebox.showerror(
                "Ses hatası",
                str(error)
            )

    def manual_play(self):
        bell = self.selected_bell()

        if bell is None:
            return

        if not bell.get("music"):
            messagebox.showwarning(
                "Müzik yok",
                "Önce bu zile müzik seç."
            )
            return

        self.play_file(bell["music"])

    def stop_audio(self):
        self.audio.stop_all()
        self.current_channel = None

    # ------------------------------------------
    # MÜZİK KÜTÜPHANESİ
    # ------------------------------------------

    def music_library(self):
        window = tk.Toplevel(self.root)
        window.title("Müzik Kütüphanesi")
        window.geometry("550x450")
        window.configure(bg=BG)
        window.transient(self.root)

        tk.Label(
            window,
            text="MÜZİK KÜTÜPHANESİ",
            bg=BG,
            fg=WHITE,
            font=("Segoe UI", 16, "bold")
        ).pack(pady=15)

        listing = tk.Listbox(
            window,
            font=("Segoe UI", 10),
            height=13
        )
        listing.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        def refresh():
            listing.delete(0, tk.END)
            MUSIC_DIR.mkdir(parents=True, exist_ok=True)

            for file in sorted(MUSIC_DIR.iterdir()):
                if file.is_file():
                    listing.insert(tk.END, file.name)

        def add_music():
            path = filedialog.askopenfilename(
                title="Müzik ekle",
                filetypes=[
                    ("Ses dosyaları", "*.mp3 *.wav *.ogg")
                ]
            )

            if path:
                try:
                    copy_music(path)
                    refresh()
                except Exception as error:
                    messagebox.showerror(
                        "Müzik hatası",
                        str(error)
                    )

        def play_selected():
            selection = listing.curselection()

            if not selection:
                return

            name = listing.get(selection[0])
            self.play_file(str(MUSIC_DIR / name))

        def remove_selected():
            selection = listing.curselection()

            if not selection:
                return

            name = listing.get(selection[0])

            confirm = messagebox.askyesno(
                "Müziği sil",
                f"{name} dosyasını silmek istiyor musun?"
            )

            if not confirm:
                return

            if delete_music(name, self.settings):
                refresh()
                self.refresh_table()
            else:
                messagebox.showerror(
                    "Silme hatası",
                    "Müzik dosyası silinemedi."
                )

        buttons = tk.Frame(window, bg=BG)
        buttons.pack(pady=10)

        tk.Button(
            buttons,
            text="MÜZİK EKLE",
            command=add_music,
            bg=TURQUOISE,
            fg=WHITE
        ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="SEÇİLİYİ ÇAL",
            command=play_selected,
            bg=TURQUOISE,
            fg=WHITE
        ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="SEÇİLİYİ SİL",
            command=remove_selected,
            bg="#A83232",
            fg=WHITE
        ).pack(side="left", padx=5)

        refresh()
        
    # ------------------------------------------
    # ÖZEL ETKİNLİK: İSTİKLAL MARŞI
    # ------------------------------------------

    def special_event(self):
        event = self.settings["special_events"]["istiklal_marsi"]

        window = tk.Toplevel(self.root)
        window.title("İstiklal Marşı Ayarları")
        window.geometry("460x350")
        window.configure(bg=BG)
        window.resizable(False, False)
        window.transient(self.root)
        window.grab_set()

        enabled = tk.BooleanVar(
            value=event.get("enabled", False)
        )

        time_var = tk.StringVar(
            value=event.get("time", "08:30")
        )

        music_var = tk.StringVar(
            value=event.get("music", "")
        )

        tk.Label(
            window,
            text="İSTİKLAL MARŞI AYARLARI",
            bg=BG,
            fg=WHITE,
            font=("Segoe UI", 16, "bold")
        ).pack(pady=15)

        tk.Checkbutton(
            window,
            text="Etkinliği aktif et",
            variable=enabled,
            bg=BG,
            fg=WHITE,
            selectcolor=PANEL
        ).pack(pady=8)

        tk.Label(
            window,
            text="Çalma saati (SS:DD)",
            bg=BG,
            fg=LIGHT
        ).pack()

        tk.Entry(
            window,
            textvariable=time_var,
            font=("Segoe UI", 12),
            justify="center"
        ).pack(pady=5)

        tk.Label(
            window,
            text="Müzik dosyası",
            bg=BG,
            fg=LIGHT
        ).pack(pady=(10, 3))

        music_frame = tk.Frame(window, bg=BG)
        music_frame.pack()

        tk.Entry(
            music_frame,
            textvariable=music_var,
            width=35
        ).pack(side="left")

        def choose():
            path = filedialog.askopenfilename(
                title="İstiklal Marşı dosyasını seç",
                filetypes=[
                    ("Ses dosyaları", "*.mp3 *.wav *.ogg")
                ]
            )

            if path:
                try:
                    music_var.set(copy_music(path))
                except Exception as error:
                    messagebox.showerror(
                        "Müzik hatası",
                        str(error)
                    )

        tk.Button(
            music_frame,
            text="SEÇ",
            command=choose,
            bg=TURQUOISE,
            fg=WHITE
        ).pack(side="left", padx=5)

        def save_event():
            try:
                datetime.strptime(
                    time_var.get().strip(),
                    "%H:%M"
                )
            except ValueError:
                messagebox.showerror(
                    "Hatalı saat",
                    "Saati 08:30 biçiminde gir."
                )
                return

            music = music_var.get().strip()

            if music and not Path(music).is_file():
                messagebox.showerror(
                    "Müzik bulunamadı",
                    "Seçilen ses dosyası bulunamadı."
                )
                return

            event["enabled"] = enabled.get()
            event["time"] = time_var.get().strip()
            event["music"] = music

            if self.save_all():
                window.destroy()

        tk.Button(
            window,
            text="KAYDET",
            command=save_event,
            bg=TURQUOISE,
            fg=WHITE,
            padx=30,
            pady=8
        ).pack(pady=20)

    # ------------------------------------------
    # OTOMATİK ZİL ZAMANLAYICISI
    # ------------------------------------------

    def scheduler(self):
        if self.exiting:
            return

        now = datetime.now()
        date_key = now.strftime("%Y-%m-%d")
        time_key = now.strftime("%H:%M")

        if self.settings["system_enabled"]:

            for bell in self.settings["bells"]:

                key = date_key + "_" + bell["id"]

                if (
                    bell.get("enabled")
                    and bell.get("time") == time_key
                    and key not in self.last_played
                ):
                    self.last_played.add(key)

                    if bell.get("music"):
                        self.play_file(bell["music"])

            event = self.settings["special_events"]["istiklal_marsi"]

            event_key = date_key + "_istiklal_marsi"

            if (
                event.get("enabled")
                and event.get("time") == time_key
                and event_key not in self.last_played
            ):
                self.last_played.add(event_key)

                if event.get("music"):
                    self.play_file(event["music"])

        self.root.after(500, self.scheduler)

    # ------------------------------------------
    # AYARLARI KAYDET
    # ------------------------------------------

    def save_all(self):
        try:
            save_settings(self.settings)
            self.refresh_table()
            self.update_status()
            self.update_next_bell()
            return True

        except Exception as error:
            messagebox.showerror(
                "Kaydetme hatası",
                str(error)
            )
            return False

    # ------------------------------------------
    # PROGRAMDAN TAMAMEN ÇIKIŞ
    # ------------------------------------------

    def shutdown(self):
        if self.exiting:
            return

        self.exiting = True

        try:
            save_settings(self.settings)
        except Exception:
            pass

        self.audio.shutdown()


# ----------------------------------------------
# PROGRAMI BAŞLAT
# ----------------------------------------------

if __name__ == "__main__":
    root = tk.Tk()
    app = ErogluZil(root)
    root.mainloop()
        
