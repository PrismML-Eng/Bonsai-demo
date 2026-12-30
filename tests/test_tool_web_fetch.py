import gzip
import importlib.util
import json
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

    def test_non_ascii_url_is_percent_encoded(self):
        opened = []

        class _Recorder(_Opener):
            def open(self, request, timeout):
                opened.append(request.full_url)
                return self.response

        opener = _Recorder(_Response("<p>" + "Readable text. " * 30 + "</p>"))
        with (
            mock.patch.object(web_fetch, "_check_url_public", return_value=None),
            mock.patch.object(web_fetch.urllib.request, "build_opener", return_value=opener),
        ):
            for url in (
                "https://ja.wikipedia.org/wiki/\u6771\u4eac",
                "https://ja.wikipedia.org/wiki/%E6%9D%B1%E4%BA%AC",
                "https://example.com/a b?q=stra\u00dfe&x=%20",
                "https://m\u00fcnchen.de/",
                "https://example.\u0440\u0444:8443/path",
                "https://user:pass@m\u00fcnchen.de/path",
            ):
                result = web_fetch.Tools().fetch_url(url, __chat_id__=url)
                self.assertNotIn("Redirected from", result)
        self.assertEqual(opened, [
            "https://ja.wikipedia.org/wiki/%E6%9D%B1%E4%BA%AC",
            "https://ja.wikipedia.org/wiki/%E6%9D%B1%E4%BA%AC",
            "https://example.com/a%20b?q=stra%C3%9Fe&x=%20",
            "https://xn--mnchen-3ya.de/",
            "https://example.xn--p1ai:8443/path",
            "https://user:pass@xn--mnchen-3ya.de/path",
        ])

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

    def test_plain_text_starting_with_a_tag_keeps_lines_and_placeholders(self):
        source = (
            '<p align="center"><img src="logo.png"></p>\n\n# Demo\n\n```sh\n'
            "cd demo\nexport KEY=<your-key>\n```\n" + "More about the demo. " * 12
        )

        result = self._fetch_with_response(_Response(source, "text/plain; charset=utf-8"))

        self.assertIn("cd demo\nexport KEY=<your-key>\n", result)

    def test_xml_source_served_as_plain_text_keeps_its_tags(self):
        permissions = "".join(
            f'    <uses-permission android:name="android.permission.P{i}" />\n'
            for i in range(6)
        )
        source = f'<?xml version="1.0"?>\n<manifest>\n{permissions}</manifest>\n'

        result = self._fetch_with_response(_Response(source, "text/plain; charset=utf-8"))

        self.assertIn('<uses-permission android:name="android.permission.P3" />', result)

    def test_html_document_served_as_plain_text_is_still_parsed(self):
        body = "Readable words. " * 20
        source = f"<!DOCTYPE html><html><body><p>{body}</p></body></html>"

        result = self._fetch_with_response(_Response(source, "text/plain"))

        self.assertIn("Readable content:\nReadable words.", result)

    def test_feeds_with_a_text_xml_type_are_still_condensed(self):
        items = "".join(
            f"<item><title>Entry number {i} of the feed</title></item>" for i in range(20)
        )
        source = f'<?xml version="1.0"?><rss><channel>{items}</channel></rss>'

        for content_type in ("text/xml", "text/rss+xml"):
            with self.subTest(content_type=content_type):
                result = self._fetch_with_response(
                    _Response(source, content_type), chat_id=content_type
                )

                self.assertIn("Entry number 19 of the feed", result)
                self.assertNotIn("<item>", result)

    def test_pre_block_keeps_line_breaks_and_indentation(self):
        source = (
            "<article><p>How to add\n   up numbers.</p>"
            '<pre><code><span class="k">def</span> <span class="n">total</span>(items):\n'
            "&nbsp; &nbsp; acc = 0\n"
            "    for i in items:\n"
            '<span class="w">        </span>acc += i\n'
            '    return "&amp;lt;b&amp;gt;"\n'
            "</code></pre><p>Then call\n   it.</p><p>"
            + "Readable words. " * 20
            + "</p></article>"
        )

        result = self._fetch_with_response(_Response(source))

        self.assertIn(
            "How to add up numbers.\n\n"
            "def total(items):\n"
            "    acc = 0\n"
            "    for i in items:\n"
            "        acc += i\n"
            '    return "&lt;b&gt;"\n\n'
            "Then call it.\n",
            result,
        )

    def test_space_between_inline_elements_is_kept(self):
        source = (
            "<p>Avoid <code><span>from</span> <span>&lt;module&gt;</span> "
            "<span>import</span> <span>*</span></code>\n  <b>in</b>\n  <i>modules</i>.</p>"
            "<p>" + "Readable words. " * 20 + "</p>"
        )

        result = self._fetch_with_response(_Response(source))

        self.assertIn("Avoid from <module> import * in modules.\n", result)

    def test_plain_text_keeps_indentation_and_entities(self):
        lines = [
            "services:",
            "  web:",
            "    image: nginx",
            "    labels:",
            '      title: "a &lt; b"',
            "# " + "More about the service. " * 12,
        ]

        for newline in ("\n", "\r\n"):
            with self.subTest(newline=newline):
                result = self._fetch_with_response(
                    _Response(newline.join(lines), "text/plain; charset=utf-8"),
                    chat_id=repr(newline),
                )

                self.assertIn("Readable content:\n" + "\n".join(lines[:5]) + "\n", result)

    def test_json_is_still_sent_without_indentation(self):
        source = json.dumps({"items": [{"name": f"Item {i}"} for i in range(20)]}, indent=4)

        result = self._fetch_with_response(_Response(source, "application/json"))

        self.assertIn('{\n"items": [\n{\n"name": "Item 0"\n},\n', result)


if __name__ == "__main__":
    unittest.main()
