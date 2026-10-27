import json
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch

from emberestimate.discovery import fetch_metadata


class Response:
    url = "https://example.org/metadata"

    def __init__(self, payload, content_type="application/json", length=None):
        self.payload = payload
        self.headers = Message()
        self.headers["Content-Type"] = content_type
        if length is not None:
            self.headers["Content-Length"] = str(length)

    def read(self, size):
        return self.payload[:size]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dest = Path(self.temp.name) / "metadata.json"

    def test_records_hash_and_preserves_evidence(self):
        with patch("emberestimate.discovery.urlopen", return_value=Response(b'{"ok":true}')):
            report = fetch_metadata("https://example.org/metadata", self.dest)
        self.assertEqual(report["bytes"], 11)
        sidecar = self.dest.with_name("metadata.json.provenance.json")
        self.assertEqual(json.loads(sidecar.read_text())["sha256"], report["sha256"])
        with self.assertRaises(FileExistsError):
            fetch_metadata("https://example.org/metadata", self.dest)

    def test_rejects_oversized_chunked_payload(self):
        with patch("emberestimate.discovery.urlopen", return_value=Response(b"123456")):
            with self.assertRaisesRegex(ValueError, "exceeds"):
                fetch_metadata("https://example.org/metadata", self.dest, limit=5)
        self.assertFalse(self.dest.exists())

    def test_rejects_declared_size_and_binary(self):
        for response in [Response(b"x", length=3_000_000), Response(b"x", "image/tiff")]:
            with self.subTest(response=response):
                with patch("emberestimate.discovery.urlopen", return_value=response):
                    with self.assertRaises(ValueError):
                        fetch_metadata("https://example.org/metadata", self.dest)

    def test_rejects_service_error(self):
        with patch("emberestimate.discovery.urlopen", return_value=Response(b'{"error":{}}')):
            with self.assertRaisesRegex(ValueError, "service error"):
                fetch_metadata("https://example.org/metadata", self.dest)

    def test_octet_stream_requires_valid_json_object(self):
        for payload in [b"not JSON", b"[]"]:
            with patch("emberestimate.discovery.urlopen", return_value=Response(
                payload, "binary/octet-stream"
            )):
                with self.assertRaises(ValueError):
                    fetch_metadata("https://example.org/metadata", self.dest)
        with patch("emberestimate.discovery.urlopen", return_value=Response(
            b'{"type":"Collection"}', "binary/octet-stream"
        )):
            fetch_metadata("https://example.org/metadata", self.dest)
        self.assertTrue(self.dest.exists())

    def test_rejects_http_and_excessive_limit(self):
        with self.assertRaises(ValueError):
            fetch_metadata("http://example.org", self.dest)
        with self.assertRaises(ValueError):
            fetch_metadata("https://example.org", self.dest, limit=10_000_000_000)
