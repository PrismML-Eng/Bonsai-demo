"""Regression tests for the agent transcript proxy."""

import http.client
import io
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


class LogProxyTests(unittest.TestCase):
    def test_streamed_tool_call_reasoning_is_restored(self):
        reasoning = "Check the weather."
        call = {
            "id": "call_weather",
            "type": "function",
            "function": {"name": "weather", "arguments": "{}"},
        }
        deltas = [
            {"reasoning_content": reasoning},
            {
                "tool_calls": [
                    {
                        "index": 0,
                        "id": call["id"],
                        "type": "function",
                        "function": {"name": "weather", "arguments": "{"},
                    }
                ]
            },
            {"tool_calls": [{"index": 0, "function": {"arguments": "}"}}]},
        ]
        stream = (
            "".join(
                "data: " + json.dumps({"choices": [{"delta": delta}]}) + "\n\n"
                for delta in deltas
            )
            + "data: [DONE]\n\n"
        ).encode()
        first = Mock(
            status=200,
            headers={"Content-Type": "text/event-stream"},
            read=io.BytesIO(stream).read,
        )
        second = Mock(status=200, headers={}, read=Mock(return_value=b"{}"))
        messages = [{"role": "user", "content": "What is the weather?"}]
        tools = [{"type": "function", "function": {"name": "weather"}}]

        with tempfile.TemporaryDirectory() as tmp:
            script = Path(__file__).with_name("logproxy.py")
            args = [str(script), "0", "127.0.0.1", "1", str(Path(tmp) / "log.jsonl")]
            with (
                patch.object(sys, "argv", args),
                patch.dict(os.environ, {"PRESERVE_REASONING": "1"}, clear=True),
            ):
                handler = runpy.run_path(str(script))["H"]

            with (
                HTTPServer(("127.0.0.1", 0), handler) as server,
                patch("urllib.request.urlopen", side_effect=[first, second]) as urlopen,
            ):
                for history, streaming in (
                    (messages, True),
                    (
                        messages
                        + [
                            {"role": "assistant", "tool_calls": [call]},
                            {
                                "role": "tool",
                                "tool_call_id": call["id"],
                                "content": "Sunny",
                            },
                        ],
                        False,
                    ),
                ):
                    worker = threading.Thread(target=server.handle_request)
                    server.timeout = 5
                    worker.start()
                    client = http.client.HTTPConnection(
                        *server.server_address, timeout=5
                    )
                    try:
                        client.request(
                            "POST",
                            "/v1/chat/completions",
                            json.dumps(
                                {
                                    "messages": history,
                                    "tools": tools,
                                    "stream": streaming,
                                }
                            ),
                        )
                        response = client.getresponse()
                        self.assertEqual(response.status, 200)
                        response.read()
                    finally:
                        client.close()
                        worker.join()

                forwarded = json.loads(urlopen.call_args.args[0].data)
                self.assertEqual(
                    forwarded["messages"][1].get("reasoning_content"), reasoning
                )


if __name__ == "__main__":
    unittest.main()
