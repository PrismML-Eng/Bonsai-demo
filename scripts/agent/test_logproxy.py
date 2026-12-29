"""Regression tests for the agent transcript proxy."""

import http.client
import io
import json
import os
import runpy
import sys
import tempfile
import threading
import time
import unittest
from http.server import HTTPServer, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import Mock, patch


class LogProxyTests(unittest.TestCase):
    def test_unicode_separators_in_streamed_content(self):
        script = Path(__file__).with_name("logproxy.py")
        args = [str(script), "0", "127.0.0.1", "1", "unused.jsonl"]
        with patch.object(sys, "argv", args), patch.dict(os.environ, {}, clear=True):
            parse = runpy.run_path(str(script))["parse_response"]

        text = "first\u2028second\u2029third\u0085last"
        chunk = {"choices": [{"delta": {"content": text}}]}
        for newline in ("\n", "\r\n", "\r"):
            with self.subTest(newline=newline):
                stream = (newline * 2).join([
                    "data: " + json.dumps(chunk, ensure_ascii=False),
                    'data: {"choices":[{"delta":{"content":"!"},"finish_reason":"stop"}]}',
                    "data: [DONE]",
                ])
                _, finish, message, streamed = parse(stream.encode())
                self.assertTrue(streamed)
                self.assertEqual(finish, "stop")
                self.assertEqual(message["content"], text + "!")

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

    def test_long_turn_reasoning_restored_on_immediate_next_request(self):
        """The proxy stores a reply's reasoning after relaying the stream. A long turn (tens of
        thousands of tokens) takes seconds to parse, and the client can send its next request
        before the store lands; the lookup must wait for it instead of reporting the turn as
        missing. The slow parse is simulated with a 1 s delay."""
        call = {
            "id": "call_write",
            "type": "function",
            "function": {"name": "write_file", "arguments": "{}"},
        }
        self._assert_restored_on_immediate_next_request(
            {"tool_calls": [dict(call, index=0)]},
            {"role": "assistant", "tool_calls": [call]},
            {"role": "tool", "tool_call_id": call["id"], "content": "written"},
        )

    def test_text_reply_reasoning_restored_on_immediate_next_request(self):
        """Same race for a reply without tool calls (it ended in text, or was cut off): it is
        stored under its text, and the client's next request follows at once."""
        self._assert_restored_on_immediate_next_request(
            {"content": "The game is done."},
            {"role": "assistant", "content": "The game is done."},
            {"role": "user", "content": "Keep improving it."},
        )

    def _assert_restored_on_immediate_next_request(self, last_delta, assistant, follow_up):
        """Relay one reply whose last chunk is last_delta, with the store delayed 1 s, then send
        [assistant, follow_up] at once and check the reply's reasoning is re-inserted."""
        deltas = [{"reasoning_content": "step %d. " % i} for i in range(100)]
        deltas.append(last_delta)
        reasoning = "".join(d["reasoning_content"] for d in deltas[:-1])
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
        messages = [{"role": "user", "content": "Write the game."}]
        tools = [{"type": "function", "function": {"name": "write_file"}}]

        with tempfile.TemporaryDirectory() as tmp:
            script = Path(__file__).with_name("logproxy.py")
            args = [str(script), "0", "127.0.0.1", "1", str(Path(tmp) / "log.jsonl")]
            with (
                patch.object(sys, "argv", args),
                patch.dict(os.environ, {"PRESERVE_REASONING": "1"}, clear=True),
            ):
                handler = runpy.run_path(str(script))["H"]
            proxy_globals = handler._proxy.__globals__
            parse = proxy_globals["parse_response"]

            def slow_parse(raw):
                time.sleep(1.0)
                return parse(raw)

            proxy_globals["parse_response"] = slow_parse

            server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            server.daemon_threads = True
            serving = threading.Thread(target=server.serve_forever)
            serving.start()
            try:
                with patch(
                    "urllib.request.urlopen", side_effect=[first, second]
                ) as urlopen:
                    # The second request goes out as soon as the first stream ends, without
                    # waiting for the proxy to finish recording the first reply.
                    for history, streaming in (
                        (messages, True),
                        (
                            messages
                            + [
                                assistant,
                                follow_up,
                            ],
                            False,
                        ),
                    ):
                        client = http.client.HTTPConnection(
                            *server.server_address, timeout=60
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

                    forwarded = json.loads(urlopen.call_args.args[0].data)
                    self.assertEqual(
                        forwarded["messages"][1].get("reasoning_content"), reasoning
                    )
            finally:
                server.shutdown()
                server.server_close()
                serving.join()

    def test_missing_reasoning_waits_once_per_request(self):
        """Reasoning that never arrives (e.g. ids from before a proxy restart) is waited for at most REPLAY_WAIT_S per
        request in total, not per message, even while another tool-bearing request is in flight."""
        calls = [
            {"id": "lost_%d" % i, "type": "function", "function": {"name": "f", "arguments": "{}"}}
            for i in range(3)
        ]
        history = [{"role": "user", "content": "go"}]
        for c in calls:
            history += [
                {"role": "assistant", "tool_calls": [c]},
                {"role": "tool", "tool_call_id": c["id"], "content": "ok"},
            ]
        reply = Mock(status=200, headers={}, read=Mock(return_value=b"{}"))
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(__file__).with_name("logproxy.py")
            args = [str(script), "0", "127.0.0.1", "1", str(Path(tmp) / "log.jsonl")]
            with (
                patch.object(sys, "argv", args),
                patch.dict(os.environ, {"PRESERVE_REASONING": "1", "REPLAY_WAIT_S": "1"}, clear=True),
            ):
                handler = runpy.run_path(str(script))["H"]
            handler._proxy.__globals__["_PEND"][0] = 1   # another tool-bearing request is in flight
            with (
                HTTPServer(("127.0.0.1", 0), handler) as server,
                patch("urllib.request.urlopen", return_value=reply),
            ):
                worker = threading.Thread(target=server.handle_request)
                worker.start()
                client = http.client.HTTPConnection(*server.server_address, timeout=30)
                start = time.time()
                try:
                    client.request(
                        "POST",
                        "/v1/chat/completions",
                        json.dumps({"messages": history, "tools": [{"type": "function", "function": {"name": "f"}}]}),
                    )
                    self.assertEqual(client.getresponse().status, 200)
                finally:
                    client.close()
                    worker.join()
                self.assertLess(time.time() - start, 2.0)


if __name__ == "__main__":
    unittest.main()
