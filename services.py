
import json
import os
import shutil
import sys
import uuid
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

try:
    import winreg
except ImportError:
    winreg = None


# ------------------------------------------
# VARSAYILAN AYARLAR
# ------------------------------------------

def default_settings():
    bells = []

    bell_types = [
        ("student", "Öğrenci Giriş"),
        ("teacher", "Öğretmen Giriş"),
        ("end", "Ders Bitiş")
    ]

    for lesson in range(1, 11):
        for bell_type, name in bell_types:
            bells.append({
                "id": str(uuid.uuid4()),
                "lesson": lesson,
                "name": name,
                "type": bell_type,
                "time": "08:00",
                "enabled": True,
                "music": ""
            })

    return {
        "school": SCHOOL,
        "volume": 80,
        "autostart": False,
        "system_enabled": False,
        "bells": bells,
        "special_events": {
            "istiklal_marsi": {
                "enabled": False,
                "time": "08:30",
                "music": ""
            }
        }
    }


# ------------------------------------------
# AYARLARI BİRLEŞTİR VE ESKİ KAYITLARI KORU
# ------------------------------------------

def merge_settings(saved):
    defaults = default_settings()

    if not isinstance(saved, dict):
        return defaults

    defaults["school"] = str(saved.get("school", SCHOOL))
    defaults["system_enabled"] = bool(
        saved.get("system_enabled", False)
    )
    defaults["autostart"] = bool(
        saved.get("autostart", False)
    )

    try:
        defaults["volume"] = max(
            0,
            min(100, int(saved.get("volume", 80)))
        )
    except (ValueError, TypeError):
        defaults["volume"] = 80

    saved_bells = saved.get("bells")

    if isinstance(saved_bells, list) and saved_bells:
        valid_bells = []

        default_types = [
            ("student", "Öğrenci Giriş"),
            ("teacher", "Öğretmen Giriş"),
            ("end", "Ders Bitiş")
        ]

        for index, bell in enumerate(saved_bells):
            if not isinstance(bell, dict):
                continue

            default_lesson = (index // 3) + 1
            default_type, default_name = default_types[index % 3]

            try:
                lesson = int(
                    bell.get("lesson", default_lesson)
                )
            except (ValueError, TypeError):
                lesson = default_lesson

            bell_type = str(
                bell.get("type", default_type)
            )

            name = str(
                bell.get("name", default_name)
            )

            bell_time = str(
                bell.get("time", "08:00")
            )

            music = str(
                bell.get("music") or ""
            )

            try:
                from datetime import datetime
                datetime.strptime(bell_time, "%H:%M")
            except ValueError:
                bell_time = "08:00"

            valid_bells.append({
                "id": str(bell.get("id") or uuid.uuid4()),
                "lesson": lesson,
                "name": name,
                "type": bell_type,
                "time": bell_time,
                "enabled": bool(bell.get("enabled", True)),
                "music": music
            })

        if valid_bells:
            defaults["bells"] = valid_bells

    events = saved.get("special_events")

    if isinstance(events, dict):
        event = events.get("istiklal_marsi")

        if isinstance(event, dict):
            defaults["special_events"]["istiklal_marsi"].update({
                "enabled": bool(event.get("enabled", False)),
                "time": str(event.get("time", "08:30")),
                "music": str(event.get("music") or "")
            })

    return defaults


# ------------------------------------------
# AYARLARI YÜKLE
# ------------------------------------------

def load_settings():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)

    if not SETTINGS_FILE.exists():
        settings = default_settings()
        save_settings(settings)
        return settings

    try:
        with open(
            SETTINGS_FILE,
            "r",
            encoding="utf-8"
        ) as file:
            saved = json.load(file)

        settings = merge_settings(saved)
        save_settings(settings)

        return settings

    except (json.JSONDecodeError, OSError):
        backup = SETTINGS_FILE.with_name(
            "settings_corrupt_backup.json"
        )

        try:
            shutil.copy2(SETTINGS_FILE, backup)
        except OSError:
            pass

        settings = default_settings()
        save_settings(settings)

        return settings


# ------------------------------------------
# AYARLARI GÜVENLİ KAYDET
# ------------------------------------------

def save_settings(settings):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    temporary_file = SETTINGS_FILE.with_suffix(".tmp")

    with open(
        temporary_file,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            settings,
            file,
            ensure_ascii=False,
            indent=4
        )

    temporary_file.replace(SETTINGS_FILE)


# ------------------------------------------
# MÜZİK DOSYASI EKLE
# ------------------------------------------

def copy_music(source_path):
    source = Path(source_path)

    if not source.is_file():
        raise FileNotFoundError(
            "Seçilen müzik dosyası bulunamadı."
        )

    if source.suffix.lower() not in SUPPORTED_AUDIO:
        raise ValueError(
            "Desteklenmeyen ses formatı."
        )

    MUSIC_DIR.mkdir(parents=True, exist_ok=True)

    destination = MUSIC_DIR / source.name

    if destination.exists():
        destination = MUSIC_DIR / (
            f"{source.stem}_{uuid.uuid4().hex[:8]}"
            f"{source.suffix.lower()}"
        )

    shutil.copy2(source, destination)

    return str(destination)


# ------------------------------------------
# MÜZİK DOSYASI SİL
# main.py ile uyumlu: delete_music(name, settings)
# ------------------------------------------

def delete_music(name, settings=None):
    if not name:
        return False

    MUSIC_DIR.mkdir(parents=True, exist_ok=True)

    requested = Path(str(name))

    # Yalnızca müzik klasöründeki dosyaların silinmesine izin ver.
    if requested.is_absolute():
        try:
            music_path = requested.resolve()
            music_root = MUSIC_DIR.resolve()

            if music_root not in music_path.parents:
                return False

        except OSError:
            return False
    else:
        if requested.name != str(name):
            return False

        music_path = (MUSIC_DIR / requested.name).resolve()

    if not music_path.is_file():
        return False

    try:
        music_path.unlink()
    except OSError:
        return False

    # Silinen müziğin ayarlardaki bağlantılarını temizle.
    if isinstance(settings, dict):
        for bell in settings.get("bells", []):
            if not isinstance(bell, dict):
                continue

            current_music = bell.get("music", "")

            if current_music:
                if Path(str(current_music)).name == music_path.name:
                    bell["music"] = ""

        events = settings.get("special_events", {})

        if isinstance(events, dict):
            event = events.get("istiklal_marsi")

            if isinstance(event, dict):
                current_music = event.get("music", "")

                if current_music:
                    if Path(str(current_music)).name == music_path.name:
                        event["music"] = ""

        save_settings(settings)

    return True


# ------------------------------------------
# WINDOWS AÇILIŞINDA OTOMATİK BAŞLAT
# ------------------------------------------

def set_autostart(enabled):
    if sys.platform != "win32" or winreg is None:
        return False

    key_path = (
        r"Software\Microsoft\Windows\CurrentVersion\Run"
    )

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            key_path,
            0,
            winreg.KEY_SET_VALUE
        ) as key:

            if enabled:
                if getattr(sys, "frozen", False):
                    executable = f'"{sys.executable}"'
                else:
                    main_file = Path(__file__).parent / "main.py"

                    executable = (
                        f'"{sys.executable}" "{main_file}"'
                    )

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


# ------------------------------------------
# SES MOTORU
# ------------------------------------------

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
            raise RuntimeError(
                "Ses sistemi başlatılamadı."
            )

        audio_path = Path(path)

        if not audio_path.is_file():
            raise FileNotFoundError(
                "Ses dosyası bulunamadı."
            )

        extension = audio_path.suffix.lower()

        if extension not in SUPPORTED_AUDIO:
            raise ValueError(
                "Desteklenmeyen ses formatı."
            )

        volume = max(
            0,
            min(100, int(volume))
        ) / 100

        # MP3 dosyalarını müzik akışı olarak oynat.
        if extension == ".mp3":
            pygame.mixer.music.load(str(audio_path))
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play()
            return None

        # WAV ve OGG dosyaları için kanal kullan.
        key = str(audio_path.resolve())

        if key not in self.sound_cache:
            self.sound_cache[key] = pygame.mixer.Sound(key)

        sound = self.sound_cache[key]

        channel = pygame.mixer.find_channel()

        if channel is None:
            raise RuntimeError(
                "Boş ses kanalı bulunmuyor."
            )

        sound.set_volume(volume)
        channel.set_volume(volume)
        channel.play(sound)

        return channel

    def stop_all(self):
        if not self.available:
            return

        pygame.mixer.stop()
        pygame.mixer.music.stop()

    def set_volume(self, volume):
        if not self.available:
            return

        volume = max(
            0,
            min(100, int(volume))
        ) / 100

        pygame.mixer.music.set_volume(volume)

        for index in range(
            pygame.mixer.get_num_channels()
        ):
            pygame.mixer.Channel(index).set_volume(
                volume
            )

    def shutdown(self):
        if self.available:
            try:
                self.stop_all()
                pygame.mixer.quit()
            except Exception:
                pass

        self.available = False
        self.sound_cache.clear()
        
