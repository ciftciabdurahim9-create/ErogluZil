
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


def default_settings():
    bells = []

    for lesson in range(1, 11):
        bells.append({
            "id": str(uuid.uuid4()),
            "name": f"{lesson}. Ders",
            "time": "08:00",
            "enabled": True,
            "music": ""
        })

    return {
        "school": SCHOOL,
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


def merge_settings(saved):
    defaults = default_settings()

    if not isinstance(saved, dict):
        return defaults

    for key in ("school", "volume", "autostart"):
        if key in saved:
            defaults[key] = saved[key]

    saved_bells = saved.get("bells")

    if isinstance(saved_bells, list):
        valid_bells = []

        for bell in saved_bells:
            if not isinstance(bell, dict):
                continue

            valid_bells.append({
                "id": str(bell.get("id") or uuid.uuid4()),
                "name": str(bell.get("name", "Zil")),
                "time": str(bell.get("time", "08:00")),
                "enabled": bool(bell.get("enabled", True)),
                "music": str(bell.get("music", ""))
            })

        if valid_bells:
            defaults["bells"] = valid_bells

    events = saved.get("special_events")

    if isinstance(events, dict):
        event = events.get("istiklal_marsi")

        if isinstance(event, dict):
            defaults["special_events"]["istiklal_marsi"].update(event)

    try:
        defaults["volume"] = max(0, min(100, int(defaults["volume"])))
    except (ValueError, TypeError):
        defaults["volume"] = 80

    return defaults


def load_settings():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)

    if not SETTINGS_FILE.exists():
        settings = default_settings()
        save_settings(settings)
        return settings

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            saved = json.load(file)

        settings = merge_settings(saved)
        save_settings(settings)
        return settings

    except (json.JSONDecodeError, OSError):
        settings = default_settings()
        save_settings(settings)
        return settings


def save_settings(settings):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    temporary_file = SETTINGS_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(settings, file, ensure_ascii=False, indent=4)

    temporary_file.replace(SETTINGS_FILE)


def copy_music(source_path):
    source = Path(source_path)

    if not source.is_file():
        raise FileNotFoundError("Seçilen müzik dosyası bulunamadı.")

    if source.suffix.lower() not in SUPPORTED_AUDIO:
        raise ValueError("Desteklenmeyen ses formatı.")

    MUSIC_DIR.mkdir(parents=True, exist_ok=True)

    destination = MUSIC_DIR / source.name

    if destination.exists():
        destination = MUSIC_DIR / f"{source.stem}_{uuid.uuid4().hex[:8]}{source.suffix}"

    shutil.copy2(source, destination)

    return str(destination)


def delete_music(path):
    if not path:
        return False

    music_path = Path(path)

    try:
        if music_path.exists() and MUSIC_DIR.resolve() in music_path.resolve().parents:
            music_path.unlink()
            return True
    except OSError:
        pass

    return False


def set_autostart(enabled):
    if sys.platform != "win32":
        return False

    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            key_path,
            0,
            winreg.KEY_SET_VALUE
        ) as key:

            if enabled:
                executable = sys.executable

                if getattr(sys, "frozen", False):
                    executable = sys.executable
                else:
                    executable = f'"{sys.executable}" "{Path(__file__).parent / "main.py"}"'

                winreg.SetValueEx(
                    key,
                    "ErogluZil",
                    0,
                    winreg.REG_SZ,
                    executable
                )
            else:
                try:
                    winreg.DeleteValue(key, "ErogluZil")
                except FileNotFoundError:
                    pass

        return True

    except OSError:
        return False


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

        volume = max(0, min(100, int(volume))) / 100
        extension = audio_path.suffix.lower()

        if extension not in SUPPORTED_AUDIO:
            raise ValueError("Desteklenmeyen ses formatı.")

        if extension == ".mp3":
            pygame.mixer.music.load(str(audio_path))
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play()
            return None

        key = str(audio_path.resolve())

        if key not in self.sound_cache:
            self.sound_cache[key] = pygame.mixer.Sound(key)

        sound = self.sound_cache[key]
        sound.set_volume(volume)

        channel = pygame.mixer.find_channel()

        if channel is None:
            raise RuntimeError("Boş ses kanalı bulunmuyor.")

        channel.play(sound)
        channel.set_volume(volume)

        return channel

    def stop_all(self):
        if self.available:
            pygame.mixer.stop()
            pygame.mixer.music.stop()

    def set_volume(self, volume):
        if not self.available:
            return

        volume = max(0, min(100, int(volume))) / 100

        pygame.mixer.music.set_volume(volume)

        for index in range(pygame.mixer.get_num_channels()):
            pygame.mixer.Channel(index).set_volume(volume)

    def shutdown(self):
        if self.available:
            try:
                self.stop_all()
                pygame.mixer.quit()
            except Exception:
                pass

        self.available = False
        self.sound_cache.clear()
            
