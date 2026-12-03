import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from arsubs.providers import ProviderError, transcribe

WHISPER_RESPONSE = {
    "text": " بسم الله الرحمن الرحيم",
    "duration": 6.03,
    "segments": [
        {"start": 0.08, "end": 3.76, "text": " بسم الله الرحمن الرحيم"},
        {"start": 3.9, "end": 6.03, "text": " مالك يوم الدين"},
    ],
}

DEEPGRAM_RESPONSE = {
    "metadata": {"duration": 6.03},
    "results": {
        "channels": [
            {
                "alternatives": [
                    {
                        "transcript": "بسم الله الرحمن الرحيم",
                        "words": [
                            {"word": "بسم", "start": 0.08, "end": 0.56, "punctuated_word": "بسم"},
                            {"word": "الله", "start": 0.56, "end": 1.28, "punctuated_word": "الله"},
                            {"word": "الرحمن", "start": 1.28, "end": 2.48, "punctuated_word": "الرحمن"},
                            {"word": "الرحيم", "start": 2.48, "end": 3.76, "punctuated_word": "الرحيم"},
                        ],
                        "paragraphs": {
                            "paragraphs": [
                                {
                                    "sentences": [
                                        {"text": "بسم الله الرحمن الرحيم", "start": 0.08, "end": 3.76},
                                        {"text": "مالك يوم الدين", "start": 3.9, "end": 6.03},
                                    ]
                                }
                            ]
                        },
                    }
                ]
            }
        ]
    },
}


class FakeService(BaseHTTPRequestHandler):
    responses = {}
    seen = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        FakeService.seen.append({"path": self.path, "size": len(body)})
        path = self.path.split("?")[0]
        payload = FakeService.responses.get(path)
        if payload is None:
            self.send_error(404)
            return
        data = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class ProviderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeService)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.port}"
        FakeService.responses = {
            "/v1/audio/transcriptions": WHISPER_RESPONSE,
            "/v1/listen": DEEPGRAM_RESPONSE,
        }
        cls.tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        cls.tmp.write(b"RIFF" + b"\x00" * 100)
        cls.tmp.close()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        Path(cls.tmp.name).unlink(missing_ok=True)

    def test_groq_style_returns_segments(self):
        result = transcribe(
            self.tmp.name, provider="groq", api_key="test", base_url=self.base + "/v1"
        )
        self.assertEqual(len(result.segments), 2)
        self.assertEqual(result.segments[0].text, "بسم الله الرحمن الرحيم")
        self.assertAlmostEqual(result.segments[1].start, 3.9)

    def test_openai_style_uses_same_parser(self):
        result = transcribe(
            self.tmp.name, provider="openai", api_key="test", base_url=self.base + "/v1"
        )
        self.assertEqual(len(result.segments), 2)

    def test_deepgram_returns_words_and_sentences(self):
        result = transcribe(
            self.tmp.name, provider="deepgram", api_key="test", base_url=self.base + "/v1"
        )
        self.assertEqual(len(result.segments), 2)
        self.assertEqual(result.segments[1].text, "مالك يوم الدين")
        self.assertEqual(len(result.words), 4)
        self.assertEqual(result.words[0].text, "بسم")

    def test_missing_key(self):
        with self.assertRaises(ProviderError):
            transcribe(self.tmp.name, provider="groq", api_key="", base_url=self.base + "/v1")

    def test_http_error_is_reported(self):
        with self.assertRaises(ProviderError):
            transcribe(
                self.tmp.name, provider="groq", api_key="test", base_url=self.base + "/nope"
            )


if __name__ == "__main__":
    unittest.main()
