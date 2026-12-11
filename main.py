
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from pathlib import Path
import json
import shutil
import os

try:
    import pygame
    pygame.mixer.init()
    AUDIO_AVAILABLE = True
except Exception:
    pygame = None
    AUDIO_AVAILABLE = False

SCHOOL = "EROĞLU NURİ İMAM HATİP LİSESİ"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MUSIC_DIR = BASE_DIR / "music"
SETTINGS_FILE = DATA_DIR / "settings.json"

BG = "#102D48"
PANEL = "#173B59"
TURQUOISE = "#087E91"
LIGHT = "#50C7CF"
WHITE = "#FFFFFF"
MUTED = "#AFC5D5"


def default_settings():
    bells = []

    for lesson in range(1, 11):
        for bell_type, label in [
            ("student", "Öğrenci Giriş"),
            ("teacher", "Öğretmen Giriş"),
            ("end", "Ders Bitiş")
        ]:
            bells.append({
                "id": f"{lesson}_{bell_type}",
                "lesson": lesson,
                "type": bell_type,
                "name": f"{lesson}. Ders - {label}",
                "time": "08:30",
                "enabled": False,
                "music": ""
            })

    return {
        "school_name": SCHOOL,
        "system_enabled": False,
        "volume": 80,
        "autostart": False,
        "bells": bells,
        "special_events": {
            "istiklal_marsi": {
                "enabled": False,
                "time": "08:30",
                "music": ""
            }
        }
    }


def load_settings():
    DATA_DIR.mkdir(exist_ok=True)
    MUSIC_DIR.mkdir(exist_ok=True)

    if not SETTINGS_FILE.exists():
        settings = default_settings()
        save_settings(settings)
        return settings

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            saved = json.load(file)

        defaults = default_settings()
        saved_bells = {
            item.get("id"): item
            for item in saved.get("bells", [])
        }

        for bell in defaults["bells"]:
            old = saved_bells.get(bell["id"], {})
            bell.update(old)

        defaults.update({
            key: value
            for key, value in saved.items()
            if key != "bells"
        })

        return defaults

    except Exception:
        messagebox.showwarning(
            "Ayarlar",
            "Ayar dosyası okunamadı. Varsayılan ayarlar yüklendi."
        )
        return default_settings()


def save_settings(settings):
    DATA_DIR.mkdir(exist_ok=True)
    temp_file = SETTINGS_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(settings, file, ensure_ascii=False, indent=4)

    os.replace(temp_file, SETTINGS_FILE)


class ErogluZil:

    def __init__(self, root):
        self.root = root
        self.root.title("EROĞLU ZİL | Yönetim Sistemi")
        self.root.geometry("1250x800")
        self.root.minsize(1000, 650)
        self.root.configure(bg=BG)

        self.settings = load_settings()
        self.last_played = set()

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure(
            "Treeview",
            background="#FFFFFF",
            foreground=BG,
            rowheight=35,
            fieldbackground="#FFFFFF",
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

        self.update_clock()
        self.root.after(500, self.scheduler)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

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
            text=SCHOOL + "  |  OKUL ZİL YÖNETİM SİSTEMİ",
            bg=BG,
            fg=LIGHT,
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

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

        right = tk.Frame(panel, bg=PANEL)
        right.pack(side="right", padx=20, pady=20)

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
            pady=10
        )
        self.system_button.pack()

    def build_table(self):
        container = tk.Frame(self.root, bg=BG)
        container.pack(fill="both", expand=True, padx=25, pady=10)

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
            "lesson", "name", "type",
            "time", "enabled", "music"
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
            self.table.heading(col, text=headings[col])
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
        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.refresh_table()

        self.table.bind(
            "<Double-1>",
            lambda event: self.edit_selected()
        )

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

    def type_name(self, bell_type):
        return {
            "student": "Öğrenci Giriş",
            "teacher": "Öğretmen Giriş",
            "end": "Ders Bitiş"
        }.get(bell_type, bell_type)

    def build_bottom(self):
        bottom = tk.Frame(self.root, bg=BG)
        bottom.pack(fill="x", padx=25, pady=(5, 20))

        buttons = [
            ("ZİLİ DÜZENLE", self.edit_selected),
            ("MANUEL ZİL ÇAL", self.manual_play),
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
                font=("Segoe UI", 9, "bold"),
                padx=12,
                pady=11
            ).pack(side="left", padx=4)

    def update_clock(self):
        now = datetime.now()
        self.clock.config(text=now.strftime("%H:%M:%S"))
        self.root.after(1000, self.update_clock)

    def toggle_system(self):
        self.settings["system_enabled"] = not self.settings["system_enabled"]
        self.update_status()
        self.save_all()

    def update_status(self):
        if self.settings["system_enabled"]:
            self.status.config(text="SİSTEM AKTİF", fg=LIGHT)
            self.system_button.config(text="SİSTEMİ DURDUR")
        else:
            self.status.config(text="SİSTEM KAPALI", fg="#FF7777")
            self.system_button.config(text="SİSTEMİ BAŞLAT")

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
                    ("Ses dosyaları", "*.mp3 *.wav *.ogg"),
                    ("Tüm dosyalar", "*.*")
                ]
            )

            if path:
                music_var.set(self.copy_music(path))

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

            bell["name"] = name
            bell["time"] = bell_time
            bell["enabled"] = enabled_var.get()
            bell["music"] = music_var.get()

            self.save_all()
            self.refresh_table()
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

    def copy_music(self, source):
        MUSIC_DIR.mkdir(exist_ok=True)

        source_path = Path(source)
        destination = MUSIC_DIR / source_path.name

        if destination.exists():
            destination = MUSIC_DIR / (
                source_path.stem + "_" +
                datetime.now().strftime("%H%M%S") +
                source_path.suffix
            )

        shutil.copy2(source_path, destination)
        return str(destination)

    def music_library(self):
        window = tk.Toplevel(self.root)
        window.title("Müzik Kütüphanesi")
        window.geometry("550x450")
        window.configure(bg=BG)

        tk.Label(
            window,
            text="MÜZİK KÜTÜPHANESİ",
            bg=BG,
            fg=WHITE,
            font=("Segoe UI", 16, "bold")
        ).pack(pady=15)

        listing = tk.Listbox(
            window,
            bg=WHITE,
            fg=BG,
            font=("Segoe UI", 10),
            height=12
        )
        listing.pack(fill="both", expand=True, padx=20, pady=10)

        def refresh():
            listing.delete(0, "end")
            for path in sorted(MUSIC_DIR.iterdir()):
                if path.is_file():
                    listing.insert("end", path.name)

        def add_music():
            path = filedialog.askopenfilename(
                filetypes=[
                    ("Ses dosyaları", "*.mp3 *.wav *.ogg"),
                    ("Tüm dosyalar", "*.*")
                ]
            )
            if path:
                self.copy_music(path)
                refresh()

        def play_music():
            selection = listing.curselection()
            if not selection:
                return

            path = MUSIC_DIR / listing.get(selection[0])
            self.play_file(str(path))

        def delete_music():
            selection = listing.curselection()
            if not selection:
                return

            name = listing.get(selection[0])
            path = MUSIC_DIR / name

            if messagebox.askyesno(
                "Sil",
                f"{name} dosyası silinsin mi?"
            ):
                try:
                    path.unlink()
                    refresh()
                except OSError as error:
                    messagebox.showerror("Hata", str(error))

        buttons = tk.Frame(window, bg=BG)
        buttons.pack(pady=10)

        for label, command in [
            ("MÜZİK EKLE", add_music),
            ("DİNLE", play_music),
            ("SİL", delete_music)
        ]:
            tk.Button(
                buttons,
                text=label,
                command=command,
                bg=TURQUOISE,
                fg=WHITE,
                relief="flat",
                padx=15,
                pady=8
            ).pack(side="left", padx=5)

        refresh()

    def play_file(self, path):
        if not AUDIO_AVAILABLE:
            messagebox.showerror(
                "Ses sistemi",
                "Ses kütüphanesi başlatılamadı."
            )
            return

        if not Path(path).exists():
            messagebox.showerror(
                "Müzik bulunamadı",
                "Seçilen ses dosyası bulunamadı."
            )
            return

        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(
                self.settings.get("volume", 80) / 100
            )
            pygame.mixer.music.play()
        except Exception as error:
            messagebox.showerror("Ses hatası", str(error))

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

    def special_event(self):
        event = self.settings["special_events"]["istiklal_marsi"]

        window = tk.Toplevel(self.root)
        window.title("İstiklal Marşı Ayarları")
        window.geometry("430x320")
        window.configure(bg=BG)
        window.transient(self.root)
        window.grab_set()

        enabled = tk.BooleanVar(value=event["enabled"])
        time_var = tk.StringVar(value=event["time"])
        music_var = tk.StringVar(value=event["music"])

        tk.Label(
            window,
            text="İSTİKLAL MARŞI",
            bg=BG,
            fg=WHITE,
            font=("Segoe UI", 17, "bold")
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
            textvariable=time_var
        ).pack(pady=5)

        def choose():
            path = filedialog.askopenfilename(
                filetypes=[
                    ("Ses dosyaları", "*.mp3 *.wav *.ogg"),
                    ("Tüm dosyalar", "*.*")
                ]
            )
            if path:
                music_var.set(self.copy_music(path))

        tk.Button(
            window,
            text="MÜZİK SEÇ",
            command=choose,
            bg=TURQUOISE,
            fg=WHITE
        ).pack(pady=8)

        def save_event():
            try:
                datetime.strptime(time_var.get(), "%H:%M")
            except ValueError:
                messagebox.showerror(
                    "Hatalı saat",
                    "Saati 08:30 biçiminde gir."
                )
                return

            event["enabled"] = enabled.get()
            event["time"] = time_var.get()
            event["music"] = music_var.get()

            self.save_all()
            window.destroy()

        tk.Button(
            window,
            text="KAYDET",
            command=save_event,
            bg=TURQUOISE,
            fg=WHITE
        ).pack(pady=10)

    def scheduler(self):
        now = datetime.now()
        date_key = now.strftime("%Y-%m-%d")
        time_key = now.strftime("%H:%M")

        if self.settings["system_enabled"]:
            for bell in self.settings["bells"]:
                key = date_key + "_" + bell["id"] + "_" + time_key

                if (
                    bell["enabled"]
                    and bell["time"] == time_key
                    and key not in self.last_played
                ):
                    self.last_played.add(key)

                    if bell.get("music"):
                        self.play_file(bell["music"])

            event = self.settings["special_events"]["istiklal_marsi"]
            event_key = date_key + "_istiklal_" + time_key

            if (
                event["enabled"]
                and event["time"] == time_key
                and event_key not in self.last_played
            ):
                self.last_played.add(event_key)

                if event.get("music"):
                    self.play_file(event["music"])

        if len(self.last_played) > 100:
            self.last_played.clear()

        self.root.after(500, self.scheduler)

    def save_all(self):
        try:
            save_settings(self.settings)
            self.refresh_table()
            self.update_status()
        except Exception as error:
            messagebox.showerror(
                "Kaydetme hatası",
                str(error)
            )

    def close(self):
        self.save_all()

        if AUDIO_AVAILABLE:
            try:
                pygame.mixer.music.stop()
                pygame.mixer.quit()
            except Exception:
                pass

        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ErogluZil(root)
    app.update_status()
    root.mainloop()
                
