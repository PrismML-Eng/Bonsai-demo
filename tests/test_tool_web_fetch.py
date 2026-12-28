import gzip
import importlib.util
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = ROOT / "scripts" / "openwebui" / "tool_web_fetch.py"
SPEC = importlib.util.spec_from_file_location("tool_web_fetch", TOOL_PATH)
web_fetch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(web_fetch)


class _Headers(dict):
    def get_content_charset(self):
        return self["Content-Type"].partition("charset=")[2] or None


class _Response:
    def __init__(self, body, content_type="text/html; charset=utf-8"):
        self.body = body.encode("utf-8") if isinstance(body, str) else body
        self.headers = _Headers({"Content-Type": content_type})

    def read(self, limit):
        return self.body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _Opener:
    def __init__(self, response):
        self.response = response

    def open(self, request, timeout):
        return self.response


class WebFetchTests(unittest.TestCase):
    def setUp(self):
        web_fetch._fetch_counts.clear()
        web_fetch._fetch_inflight.clear()

    def _fetch_with_response(self, response, chat_id="chat-1"):
        with (
            mock.patch.object(web_fetch, "_check_url_public", return_value=None),
            mock.patch.object(
                web_fetch.urllib.request,
                "build_opener",
                return_value=_Opener(response),
            ),
        ):
            return web_fetch.Tools().fetch_url(
                "https://example.com/article", __chat_id__=chat_id
            )

    def test_prefers_article_and_returns_source_metadata(self):
        body = " ".join(
            [
                "The company reported higher revenue and stronger demand during the quarter."
                for _ in range(12)
            ]
        )
        source = f"""
            <html>
              <head>
                <title>Quarterly Results &amp; Outlook</title>
                <meta property="article:published_time" content="2026-07-09T12:30:00Z">
              </head>
              <body>
                <nav><a href="/one">Products</a><a href="/two">Markets</a></nav>
                <main><article><h1>Results</h1><p>{body}</p></article></main>
                <svg><title>Decorative Arrow Icon</title></svg>
                <footer>Copyright and privacy links</footer>
              </body>
            </html>
        """

        result = self._fetch_with_response(_Response(source))

        self.assertIn("Title: Quarterly Results & Outlook", result)
        self.assertNotIn("Decorative Arrow Icon", result)
        self.assertIn("Published: 2026-07-09T12:30:00Z", result)
        self.assertIn("Final URL: https://example.com/article", result)
        self.assertIn("stronger demand", result)
        self.assertNotIn("Products", result)
        self.assertNotIn("Copyright", result)
        self.assertEqual(web_fetch._fetch_counts["chat-1"], 1)
        self.assertNotIn("chat-1", web_fetch._fetch_inflight)

    def test_charset_declared_only_in_the_page_is_used(self):
        cases = [
            ("shift_jis", '<meta charset="Shift_JIS">', "親譲りの無鉄砲で小供の時から損ばかりしている。"),
            (
                "windows-1251",
                '<meta http-equiv="Content-Type" content="text/html; charset=windows-1251">',
                "Все счастливые семьи похожи друг на друга.",
            ),
        ]
        for charset, meta, sentence in cases:
            page = f"<html><head>{meta}</head><body><p>{sentence * 20}</p></body></html>"
            body = page.encode(charset)
            for encoding, data in (("identity", body), ("gzip", gzip.compress(body))):
                with self.subTest(charset=charset, encoding=encoding):
                    response = _Response(data, "text/html")
                    response.headers["Content-Encoding"] = encoding

                    result = self._fetch_with_response(response, f"{charset}-{encoding}")

                    self.assertIn(sentence, result)
                    self.assertNotIn("\ufffd", result)

    def test_utf8_page_is_kept_whatever_it_declares(self):
        sentence = "La niña comió piñones en la montaña. "

        def page(head):
            return f"<html><head>{head}</head><body><p>{sentence * 20}</p></body></html>"

        mislabeled = page('<meta charset="windows-1252">').encode("utf-8")
        cases = {
            "utf-8 header": ("text/html; charset=utf-8", mislabeled),
            "nothing declared": ("text/html", page("")),
            "utf-16 and a stray byte": (
                "text/html",
                page('<meta charset="utf-16">').encode("utf-8") + b"\xff",
            ),
            "unknown charset": ("text/html", page('<meta charset="not-a-charset">')),
            "byte order mark": ("text/html", b"\xef\xbb\xbf" + mislabeled),
            "cut inside a character": (
                "text/html",
                mislabeled[: mislabeled.rindex("ñ".encode("utf-8")) + 1],
            ),
            "commented out": (
                "text/html",
                page('<!-- <meta charset="iso-8859-1"> --><meta charset="utf-8">'),
            ),
            "quoted in plain text": (
                "text/plain",
                'Replace <meta charset="iso-8859-1"> in old pages. ' + sentence * 20,
            ),
        }
        for name, (content_type, body) in cases.items():
            with self.subTest(name):
                result = self._fetch_with_response(_Response(body, content_type), name)

                self.assertIn(sentence, result)

    def test_unusable_declared_charset_falls_back_to_utf8(self):
        sentence = "Readable fallback text for pages with unusable codec names. "
        for codec in ("idna", "undefined"):
            with self.subTest(codec=codec):
                body = (
                    f'<html><head><meta charset="{codec}"></head>'
                    f"<body><p>{sentence * 10}</p></body></html>"
                ).encode("utf-8") + b"\xff"

                result = self._fetch_with_response(_Response(body, "text/html"), f"bad-{codec}")

                self.assertIn(sentence, result)

    def test_iso_8859_1_uses_cp1252_for_windows_punctuation(self):
        sentence = "“Smart quotes” — and older Windows-1252 punctuation. "
        page = (
            '<html><head><meta charset="iso-8859-1"></head>'
            f"<body><p>{sentence * 10}</p></body></html>"
        )
        body = page.encode("cp1252")

        result = self._fetch_with_response(_Response(body, "text/html"), "iso-8859-1")

        self.assertIn("“Smart quotes” —", result)

    def test_navigation_only_page_is_rejected_and_does_not_consume_quota(self):
        links = "".join(
            f'<a href="/{i}">Navigation destination number {i}</a>' for i in range(30)
        )
        source = f"<html><body><div>{links}</div></body></html>"

        result = self._fetch_with_response(_Response(source))

        self.assertIn("mostly navigation or links", result)
        self.assertNotIn("chat-1", web_fetch._fetch_counts)
        self.assertNotIn("chat-1", web_fetch._fetch_inflight)

    def test_unreadable_page_releases_slot_for_a_retry(self):
        first = self._fetch_with_response(_Response("<html><body>Sign in</body></html>"))
        self.assertIn("no readable article content", first)

        article = "<article><p>" + ("Verified reporting with useful detail. " * 20) + "</p></article>"
        second = self._fetch_with_response(_Response(article))

        self.assertIn("Readable content", second)
        self.assertEqual(web_fetch._fetch_counts["chat-1"], 1)

    def test_quota_reservations_include_parallel_inflight_calls(self):
        self.assertTrue(web_fetch._reserve_fetch("parallel"))
        self.assertTrue(web_fetch._reserve_fetch("parallel"))
        self.assertTrue(web_fetch._reserve_fetch("parallel"))
        self.assertFalse(web_fetch._reserve_fetch("parallel"))

        web_fetch._finish_fetch("parallel", success=False)
        self.assertTrue(web_fetch._reserve_fetch("parallel"))

    def test_binary_content_is_rejected_without_consuming_quota(self):
        result = self._fetch_with_response(
            _Response(b"%PDF-1.7 fake pdf bytes" * 20, "application/pdf")
        )

        self.assertIn("unsupported content type application/pdf", result)
        self.assertNotIn("chat-1", web_fetch._fetch_counts)


if __name__ == "__main__":
    unittest.main()
