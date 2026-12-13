import os
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, "src")
from settings import load_settings, save_settings, save_preferences

class SettingsTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": root, "APPDATA": root}, clear=True):
                self.assertEqual(load_settings()["url"], "")
                save_settings("http://localhost:5000/", "test-key")
                self.assertEqual(load_settings(), {"url": "http://localhost:5000", "api_key": "test-key", "source": "auto", "target": "en", "mode": "new_sheet"})
                with patch.dict(os.environ, {"LIBRETRANSLATE_URL": "https://example.org"}):
                    self.assertEqual(load_settings()["url"], "https://example.org")

    def test_preferences(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": root, "APPDATA": root}, clear=True):
                save_settings("http://localhost:5000", "key")
                save_preferences("ru", "fr", "right")
                self.assertEqual(load_settings()["api_key"], "key")
                save_settings("https://example.org", "new-key")
                cfg = load_settings()
                self.assertEqual((cfg["source"], cfg["target"], cfg["mode"]), ("ru", "fr", "right"))
                self.assertEqual(cfg["api_key"], "new-key")
                with self.assertRaises(ValueError):
                    save_preferences("ru", "auto", "right")

    def test_invalid(self):
        for url in ("file:///tmp", "http://", "https://user:pass@example.org", "https://example.org?q=1"):
            with self.assertRaises(ValueError):
                save_settings(url)
