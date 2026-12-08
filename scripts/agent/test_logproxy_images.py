"""Inline images are logged by reference; the forwarded request is unchanged."""

import base64
import http.client
import json
import os
import runpy
import sys
import tempfile
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import Mock, patch


class LogProxyImageTests(unittest.TestCase):
    def test_inline_image_logged_by_reference(self):
        png = base64.b64encode(b"\x89PNG\r\n\x1a\nfake-image-bytes").decode()
        url = "data:image/png;base64," + png
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "What is on the screen?"},
                    {"type": "image_url", "image_url": {"url": url}},
                ],
            }
        ]
        reply = Mock(status=200, headers={}, read=Mock(return_value=b"{}"))

        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "wire.jsonl"
            script = Path(__file__).with_name("logproxy.py")
            with (
                patch.object(sys, "argv", [str(script), "0", "127.0.0.1", "1", str(log)]),
                patch.dict(os.environ, {}, clear=True),
            ):
                handler = runpy.run_path(str(script))["H"]
            with (
                HTTPServer(("127.0.0.1", 0), handler) as server,
                patch("urllib.request.urlopen", return_value=reply) as urlopen,
            ):
                worker = threading.Thread(target=server.handle_request)
                worker.start()
                client = http.client.HTTPConnection(*server.server_address, timeout=5)
                try:
                    client.request("POST", "/v1/chat/completions", json.dumps({"messages": messages}))
                    self.assertEqual(client.getresponse().status, 200)
                finally:
                    client.close()
                    worker.join()

            forwarded = json.loads(urlopen.call_args.args[0].data)
            self.assertEqual(forwarded["messages"][0]["content"][1]["image_url"]["url"], url)

            rec = json.loads(log.read_text().splitlines()[0])
            ref = rec["messages"][0]["content"][1]["image_url"]["url"]
            self.assertTrue(ref.startswith("wireimg:") and ref.endswith(".png"), ref)
            self.assertEqual(rec["n_images"], 1)
            saved = Path(tmp) / "wire_images" / ref[len("wireimg:"):]
            self.assertEqual(saved.read_bytes(), base64.b64decode(png))


if __name__ == "__main__":
    unittest.main()
