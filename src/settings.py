import json
import os
from pathlib import Path
from urllib.parse import urlsplit

def config_path():
    root = os.environ.get("APPDATA") if os.name == "nt" else os.environ.get("XDG_CONFIG_HOME")
    return (Path(root) if root else Path.home() / ".config") / "libreoffice-libretranslate" / "settings.json"

def load_settings():
    path = config_path()
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {
        "url": os.environ.get("LIBRETRANSLATE_URL", data.get("url", "")),
        "api_key": os.environ.get("LIBRETRANSLATE_API_KEY", data.get("api_key", "")),
        "source": data.get("source", "auto"),
        "target": data.get("target", "en"),
        "mode": data.get("mode", "new_sheet"),
    }

def save_settings(url, api_key=""):
    url = url.strip().rstrip("/")
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Invalid server URL")
    path = config_path()
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data.update(url=url, api_key=api_key)
    write_settings(data)

def save_preferences(source, target, mode):
    if not source or not target or target == "auto" or mode not in ("new_sheet", "right", "replace"):
        raise ValueError("Invalid translation preferences")
    path = config_path()
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data.update(source=source, target=target, mode=mode)
    write_settings(data)

def write_settings(data):
    path = config_path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f)
