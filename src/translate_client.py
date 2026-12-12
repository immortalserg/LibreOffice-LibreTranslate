import json
from functools import lru_cache
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

@lru_cache(maxsize=2048)
def translate(url, text, source, target, api_key=""):
    if not text:
        return ""
    if source == target:
        return text
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Configure a valid LibreTranslate server URL")
    payload = {"q": text, "source": source, "target": target, "format": "text"}
    if api_key:
        payload["api_key"] = api_key
    request = Request(url.rstrip("/") + "/translate",
                      data=json.dumps(payload).encode("utf-8"),
                      headers={"Content-Type": "application/json"},
                      method="POST")
    with urlopen(request, timeout=30) as response:
        return json.load(response)["translatedText"]
