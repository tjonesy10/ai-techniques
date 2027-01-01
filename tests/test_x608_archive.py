import gzip
import hashlib
import io
import unittest
import urllib.request
from tools.x608_archive import digest, SameHost


class ArchiveGateTests(unittest.TestCase):
    def test_exact_cap_and_replay(self):
        raw = b"synthetic fixture" * 31
        compressed = gzip.compress(raw, mtime=0)
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as f:
            result = digest(f, len(raw))
        self.assertEqual(result["bytes"], len(raw))
        self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())

    def test_oversize_and_corrupt_gzip(self):
        with self.assertRaisesRegex(ValueError, "cap"):
            digest(io.BytesIO(b"abcdef"), 5)
        with self.assertRaises((EOFError, OSError)):
            with gzip.GzipFile(fileobj=io.BytesIO(gzip.compress(b"abc")[:-2])) as f:
                digest(f, 100)

    def test_reject_redirect_outside_scope(self):
        handler = SameHost()
        req = urllib.request.Request("https://icpmconference.org/a")
        for destination in ("http://icpmconference.org/a", "https://example.com/a",
                            "https://icpmconference.org:8443/a"):
            with self.subTest(destination=destination):
                with self.assertRaises(ValueError):
                    handler.redirect_request(req, None, 302, "redirect", {}, destination)
