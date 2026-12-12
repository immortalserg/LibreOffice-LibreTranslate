import json
import sys
import unittest
from unittest.mock import patch, MagicMock
sys.path.insert(0, "src")
from translate_client import translate

class ClientTest(unittest.TestCase):
    def setUp(self):
        translate.cache_clear()

    def test_empty(self):
        self.assertEqual(translate("http://localhost", "", "auto", "fr"), "")

    def test_same_language(self):
        self.assertEqual(translate("http://localhost", "hello", "en", "en"), "hello")

    @patch("translate_client.urlopen")
    def test_request_and_cache(self, open_url):
        response = MagicMock()
        response.read.return_value = b'{"translatedText":"bonjour"}'
        open_url.return_value.__enter__.return_value = response
        for _ in range(2):
            self.assertEqual(translate("http://localhost:5000", "hello", "auto", "fr", "key"), "bonjour")
        open_url.assert_called_once()
        request = open_url.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:5000/translate")
        self.assertEqual(json.loads(request.data)["api_key"], "key")

    def test_invalid_url(self):
        with self.assertRaises(ValueError):
            translate("file:///tmp", "hello", "en", "fr")
