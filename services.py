
import json
import os
import shutil
import uuid
import sys
import subprocess
import winreg
from pathlib import Path

SCHOOL = "EROĞLU NURİ İMAM HATİP LİSESİ"

APPDATA = Path(os.environ.get("APPDATA", str(Path.home())))
APP_DIR = APPDATA / "ErogluZil"
DATA_DIR = APP_DIR / "data"
MUSIC_DIR = APP_DIR / "music"
SETTINGS_FILE = DATA_DIR / "settings.json"

SUPPORTED_AUDIO = {".mp3", ".wav", ".ogg"}

try:
    import pygame
except ImportError:
    pygame = None


def prepare_directories():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)


def default_settings():
    bells = []

    for lesson in range(1, 11):
        types = [
            ("student", "Öğrenci Giriş"),
            ("teacher", "Öğretmen Giriş"),
            ("end", "Ders Bitiş")
        ]

        for bell_type, label in types:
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


def save_settings(settings):
    prepare_directories()
    temp_file = SETTINGS_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(settings, file, ensure_ascii=False, indent=4)

    os.replace(temp_file, SETTINGS_FILE)


def merge_settings(saved):
    settings = default_settings()

    if not isinstance(saved, dict):
        return settings

    for key in ["school_name", "system_enabled", "volume", "autostart"]:
        if key in saved:
            settings[key] = saved[key]

    saved_bells = {
        bell.get("id"): bell
        for bell in saved.get("bells", [])
        if isinstance(bell, dict)
    }

    for bell in settings["bells"]:
        old = saved_bells.get(bell["id"])
        if old:
            bell.update(old)

    old_events = saved.get("special_events", {})

    if isinstance(old_events, dict):
        old_istiklal = old_events.get("istiklal_marsi", {})
        if isinstance(old_istiklal, dict):
            settings["special_events"]["istiklal_marsi"].update(old_istiklal)

    return settings


def migrate_old_music(settings):
    old_music_dir = Path(__file__).resolve().parent / "music"

    if not old_music_dir.exists():
        return

    for source in old_music_dir.iterdir():
        if not source.is_file():
            continue

        if source.suffix.lower() not in SUPPORTED_AUDIO:
            continue

        destination = MUSIC_DIR / source.name

        if not destination.exists():
            shutil.copy2(source, destination)

    all_items = list(settings["bells"])
    all_items.append(settings["special_events"]["istiklal_marsi"])

    for item in all_items:
        old_path = str(item.get("music", "")).strip()

        if not old_path:
            continue

        new_path = MUSIC_DIR / Path(old_path).name

        if new_path.exists():
            item["music"] = str(new_path)


def load_settings():
    prepare_directories()

    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                saved = json.load(file)
            settings = merge_settings(saved)
        except Exception:
            settings = default_settings()
    else:
        settings = default_settings()

    migrate_old_music(settings)
    save_settings(settings)

    return settings
              
def copy_music(source):
    prepare_directories()
    source_path = Path(source)

    if not source_path.is_file():
        raise FileNotFoundError("Müzik dosyası bulunamadı.")

    if source_path.suffix.lower() not in SUPPORTED_AUDIO:
        raise ValueError("Desteklenmeyen ses dosyası.")

    try:
        if source_path.resolve().parent == MUSIC_DIR.resolve():
            return str(source_path.resolve())
    except OSError:
        pass

    destination = MUSIC_DIR / source_path.name

    if destination.exists():
        unique_name = uuid.uuid4().hex[:8]
        destination = MUSIC_DIR / (
            source_path.stem + "_" + unique_name + source_path.suffix.lower()
        )

    shutil.copy2(source_path, destination)
    return str(destination)


def delete_music(filename, settings):
    path = MUSIC_DIR / Path(filename).name

    if not path.exists():
        return False

    try:
        path.resolve().relative_to(MUSIC_DIR.resolve())
    except ValueError:
        raise ValueError("Geçersiz müzik dosyası.")

    path.unlink()

    for bell in settings["bells"]:
        if Path(bell.get("music", "")).name == path.name:
            bell["music"] = ""

    event = settings["special_events"]["istiklal_marsi"]

    if Path(event.get("music", "")).name == path.name:
        event["music"] = ""

    save_settings(settings)
    return True


class AudioEngine:

    def __init__(self):
        self.available = False
        self.sound_cache = {}

        if pygame is None:
            return

        try:
            pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
            self.available = True
        except Exception:
            self.available = False

    def play(self, path, volume=80):
        if not self.available:
            raise RuntimeError("Ses sistemi başlatılamadı.")

        audio_path = Path(path)

        if not audio_path.is_file():
            raise FileNotFoundError("Ses dosyası bulunamadı.")

        key = str(audio_path.resolve())

        if key not in self.sound_cache:
            self.sound_cache[key] = pygame.mixer.Sound(key)

        sound = self.sound_cache[key]
        volume = max(0, min(100, int(volume)))

        sound.set_volume(volume / 100)

        channel = pygame.mixer.find_channel()

        if channel is None:
            raise RuntimeError("Boş ses kanalı bulunmuyor.")

        channel.play(sound)
        channel.set_volume(volume / 100)

        return channel

    def stop_all(self):
        if self.available:
            pygame.mixer.stop()

    def set_volume(self, volume):
        if not self.available:
            return

        volume = max(0, min(100, int(volume))) / 100

        for index in range(pygame.mixer.get_num_channels()):
            channel = pygame.mixer.Channel(index)
            channel.set_volume(volume)

    def shutdown(self):
        if self.available:
            try:
                pygame.mixer.stop()
                pygame.mixer.quit()
            except Exception:
                pass

        self.available = False
        self.sound_cache.clear()
  

def set_autostart(enabled):
    """
    Windows açılışında programı başlatır veya
    otomatik başlatma kaydını kaldırır.
    """

    if sys.platform != "win32":
        raise OSError(
            "Otomatik başlatma yalnızca Windows'ta kullanılabilir."
        )

    registry_path = (
        r"Software\Microsoft\Windows\CurrentVersion\Run"
    )

    app_name = "ErogluZil"

    if getattr(sys, "frozen", False):
        command = subprocess.list2cmdline([
            sys.executable
        ])
    else:
        main_file = Path(__file__).resolve().parent / "main.py"

        command = subprocess.list2cmdline([
            sys.executable,
            str(main_file)
        ])

    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        registry_path,
        0,
        winreg.KEY_SET_VALUE
    ) as key:

        if enabled:
            winreg.SetValueEx(
                key,
                app_name,
                0,
                winreg.REG_SZ,
                command
            )
        else:
            try:
                winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass

    return True
    
