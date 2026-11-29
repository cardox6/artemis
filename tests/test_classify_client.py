"""The real classify() client, against a fake model server on a free local port (stdlib only)."""
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from artemis import labels
from artemis.classify import classify


class Client(unittest.TestCase):
    def setUp(self):
        test = self
        self.reply, self.status, self.seen = "", 200, []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                test.seen.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                out = test.reply if isinstance(test.reply, bytes) else json.dumps(
                    {"choices": [{"message": {"content": test.reply}}]}).encode()
                self.send_response(test.status)
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        env = {k: v for k, v in os.environ.items() if k != "ARTEMIS_STUB"}
        env["ARTEMIS_MODEL_URL"] = f"http://127.0.0.1:{self.server.server_port}"
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)

    def test_returns_the_label_and_sends_the_frozen_prompt_with_thinking_off(self):
        self.reply = " Meetup.\n"
        self.assertEqual(classify("hello"), labels.TACTICS[0])
        path, body = self.seen[0]
        self.assertEqual(path, "/v1/chat/completions")
        self.assertEqual(body["messages"], [{"role": "system", "content": labels.system_prompt()}, {"role": "user", "content": "hello"}])
        self.assertIs(body["chat_template_kwargs"]["enable_thinking"], False)
        self.assertEqual(body["temperature"], 0)

    def test_anything_that_is_not_a_label_is_unscored(self):
        for reply in ("", "i think this is fine", "<think>\nhmm", "unscored", "unknown", b"not json", b"{}", b"[]",
                      b'{"choices": []}', b'{"choices": [{"message": {"content": null}}]}', b'{"choices": [{"message": {"content": 5}}]}'):
            with self.subTest(reply=reply):
                self.reply = reply
                self.assertEqual(classify("hello"), labels.UNSCORED)

    def test_http_error_is_an_oserror_for_the_scheduler(self):
        self.status = 404  # for example another web server on the port
        with self.assertRaises(OSError):
            classify("hello")

    def test_a_model_server_off_this_machine_is_refused(self):
        # Aikido SSRF finding: the model runs on the device, so e.g. a cloud metadata address is never asked
        for url in ("http://169.254.169.254", "http://example.com:8080", "https://127.0.0.1:8080"):
            with self.subTest(url=url), mock.patch.dict(os.environ, {"ARTEMIS_MODEL_URL": url}), \
                    mock.patch("socket.create_connection", side_effect=AssertionError("tried to connect")), \
                    self.assertRaises(OSError):
                classify("hello")

    def test_unreachable_server_is_an_oserror(self):
        with mock.patch.dict(os.environ, {"ARTEMIS_MODEL_URL": "http://127.0.0.1:9"}), self.assertRaises(OSError):
            classify("hello")


if __name__ == "__main__":
    unittest.main()
