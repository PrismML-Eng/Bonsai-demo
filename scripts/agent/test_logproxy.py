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
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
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
            read1=io.BytesIO(stream).read1,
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
            read1=io.BytesIO(stream).read1,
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

    def test_stream_is_relayed_while_the_server_is_generating(self):
        """An event reaches the client when the server sends it, not once 4096 bytes have piled up."""
        release = threading.Event()

        def send(write):
            write(self._event("one"))
            release.wait(10)
            write(self._event("two"))
            write(b"")

        def receive(response):
            try:
                first = response.readline()
            except TimeoutError:
                self.fail("the first event was held back while the server was generating")
            finally:
                release.set()
            return first + response.read()

        body, record = self._relay(send, receive)
        self.assertEqual(body, self._event("one") + self._event("two"))
        self.assertEqual(record["response_message"]["content"], "onetwo")

    def test_cut_stream_keeps_what_the_server_sent(self):
        """The server drops the connection mid-reply: the client and wire.jsonl keep every event sent before the cut,
        and the closing finish_reason=length event is readable."""
        words = ["word%d " % i for i in range(40)]

        def send(write):
            for word in words:
                write(self._event(word))   # no terminating chunk: the connection closes here

        body, record = self._relay(send, lambda response: response.read())
        events = [
            json.loads(line[len("data: "):])["choices"][0]
            for line in body.decode().splitlines()
            if line.startswith("data: {")
        ]
        self.assertEqual([e["delta"].get("content") for e in events], words + [None])
        self.assertEqual(events[-1]["finish_reason"], "length")
        self.assertEqual(record["response_message"]["content"], "".join(words))
        self.assertEqual(record["finish_reason"], "length")

    @staticmethod
    def _event(text):
        return b"data: %s\n\n" % json.dumps({"choices": [{"delta": {"content": text}}]}).encode()

    def _relay(self, send, receive):
        """Proxy one streamed reply from a local server. send(write) sends it, one HTTP chunk per write, and the
        connection then closes. Returns receive(client response) and the wire.jsonl record."""

        class Upstream(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                send(lambda data: self.wfile.write(b"%X\r\n%s\r\n" % (len(data), data)))
                self.close_connection = True

        with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Upstream) as upstream:
            script = Path(__file__).with_name("logproxy.py")
            log = Path(tmp) / "log.jsonl"
            args = [str(script), "0", "127.0.0.1", str(upstream.server_port), str(log)]
            with patch.object(sys, "argv", args), patch.dict(os.environ, {}, clear=True):
                handler = runpy.run_path(str(script))["H"]
            with HTTPServer(("127.0.0.1", 0), handler) as server:
                workers = [threading.Thread(target=s.handle_request) for s in (upstream, server)]
                for worker in workers:
                    worker.start()
                client = http.client.HTTPConnection(*server.server_address, timeout=5)
                try:
                    request = {"messages": [{"role": "user", "content": "hi"}], "stream": True}
                    client.request("POST", "/v1/chat/completions", json.dumps(request))
                    received = receive(client.getresponse())
                finally:
                    client.close()
                    for worker in workers:
                        worker.join()
            return received, json.loads(log.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
