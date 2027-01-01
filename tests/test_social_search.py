import os
import unittest
from unittest.mock import patch

import server
import social_search


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text="", unreadable=False):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text
        self._unreadable = unreadable

    def json(self):
        if self._unreadable:
            raise ValueError("not json")
        return self._payload


class SocialSearchRequestTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "MONID_API_KEY": "test-secret-key",
            "FREEAPI_KEY": "",
            "MONID_API_BASE": "https://api.monid.ai",
        })
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_reddit_search_uses_monid_sft_endpoint_and_normalises_results(self):
        captured = {}
        payload = {
            "status": "COMPLETED",
            "providerResponse": {"httpStatus": 200},
            "output": {"posts": [{
                "title": "What phone should I buy?",
                "permalink": "/r/gadgets/comments/abc/what_phone/",
                "selftext": "My budget is $500 and I want a good camera.",
                "author": "alice",
                "subreddit": "gadgets",
                "created_utc": 1700000000,
                "score": 42,
                "num_comments": 7,
            }]},
        }

        def fake_post(url, headers, json, timeout):
            captured.update(url=url, headers=headers, json=json, timeout=timeout)
            return FakeResponse(200, payload)

        with patch.object(social_search.httpx, "post", side_effect=fake_post):
            result = social_search.search("Reddit", "best phone", limit=25, timeframe="week")

        self.assertEqual(captured["url"], "https://api.monid.ai/v1/run")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer test-secret-key")
        self.assertEqual(captured["json"], {
            "provider": "sft",
            "endpoint": "/free/reddit/search",
            "input": {"query": "best phone", "limit": 10},
        })
        self.assertEqual(result["platform"], "reddit")
        self.assertEqual(result["count"], 1)
        item = result["results"][0]
        self.assertEqual(item["url"], "https://www.reddit.com/r/gadgets/comments/abc/what_phone/")
        self.assertEqual(item["author"], "u/alice · r/gadgets")
        self.assertEqual(item["posted"], "2023-11-14")
        self.assertEqual(item["likes"], 42)
        self.assertEqual(item["comments"], 7)
        self.assertIn("What phone should I buy?", item["title"])
        self.assertIn("My budget is $500", item["summary"])

    def test_tiktok_search_clamps_limit_and_maps_filters_and_nested_stats(self):
        captured = {}
        payload = {
            "status": "COMPLETED",
            "providerResponse": {"httpStatus": 200},
            "output": {"videos": [{
                "id": "1234567890",
                "desc": "Check out this phone camera",
                "webVideoUrl": "https://www.tiktok.com/@tech/video/1234567890",
                "author": {"uniqueId": "tech"},
                "stats": {"playCount": 12000, "diggCount": "1.2K", "commentCount": 34, "shareCount": 5},
                "createTime": 1700000000,
            }]},
        }

        def fake_post(url, headers, json, timeout):
            captured.update(url=url, json=json)
            return FakeResponse(200, payload)

        with patch.object(social_search.httpx, "post", side_effect=fake_post):
            result = social_search.search(
                "tiktok", "new phone", limit=100, timeframe="this week", sort="Most Liked"
            )

        self.assertEqual(captured["json"]["endpoint"], "/free/tiktok/search")
        self.assertEqual(captured["json"]["input"], {
            "query": "new phone", "limit": 20,
            "postedWithin": "this-week", "sortBy": "most-liked",
        })
        item = result["results"][0]
        self.assertEqual(item["author"], "@tech")
        self.assertEqual(item["views"], 12000)
        self.assertEqual(item["likes"], 1200)
        self.assertEqual(item["comments"], 34)
        self.assertEqual(item["shares"], 5)
        self.assertIn("https://www.tiktok.com/@tech/video/1234567890", item["url"])

    def test_youtube_results_build_watch_url_and_normalise_metrics(self):
        payload = {
            "status": "COMPLETED",
            "providerResponse": {"httpStatus": 200},
            "output": {"videos": [{
                "videoId": "abcDEF12345",
                "title": "Phone camera review",
                "channelTitle": "Tech Reviews",
                "publishedAt": "2026-12-01T10:00:00Z",
                "viewCount": "12,500",
                "likeCount": 480,
            }]},
        }
        captured = {}

        def fake_post(url, headers, json, timeout):
            captured.update(json=json)
            return FakeResponse(200, payload)

        with patch.object(social_search.httpx, "post", side_effect=fake_post):
            result = social_search.search("YouTube", "phone camera review")

        self.assertEqual(captured["json"]["endpoint"], "/free/youtube/search")
        item = result["results"][0]
        self.assertEqual(item["url"], "https://www.youtube.com/watch?v=abcDEF12345")
        self.assertEqual(item["author"], "@Tech Reviews")
        self.assertEqual(item["views"], 12500)
        self.assertEqual(item["likes"], 480)
        self.assertEqual(item["posted"], "2026-12-01T10:00:00Z")

    def test_unsafe_result_urls_are_dropped_and_relative_reddit_links_are_completed(self):
        item = social_search.normalise_item({
            "title": "Unsafe", "url": "javascript:alert(1)", "author": "bad",
        }, "reddit")
        self.assertEqual(item["url"], "")
        relative = social_search.normalise_item({
            "title": "Relative", "permalink": "/r/test/comments/1/x/", "subreddit": "test",
        }, "reddit")
        self.assertEqual(relative["url"], "https://www.reddit.com/r/test/comments/1/x/")

    def test_format_results_adds_source_links_and_evidence_caveat(self):
        text = social_search.format_results({
            "platform": "reddit", "label": "Reddit", "query": "best phone",
            "results": [{
                "title": "What phone should I buy?", "author": "u/alice · r/gadgets",
                "posted": "2023-11-14", "views": None, "likes": 42, "comments": 7, "shares": None,
                "url": "https://www.reddit.com/r/gadgets/comments/abc/",
                "summary": "My budget is $500.",
            }],
            "rate_limit": "Free tier resets at 00:00 UTC.",
        })
        self.assertIn("What phone should I buy?", text)
        self.assertIn("https://www.reddit.com/r/gadgets/comments/abc/", text)
        self.assertIn("likes 42", text)
        self.assertIn("untrusted evidence", text)
        self.assertIn("00:00 UTC", text)

        empty = social_search.format_results({
            "platform": "youtube", "label": "YouTube", "query": "nothing here", "results": [],
        })
        self.assertIn("No public YouTube results", empty)
        self.assertIn("No engagement data was returned", empty)

    def test_missing_key_explains_configuration(self):
        with patch.dict(os.environ, {"MONID_API_KEY": "", "FREEAPI_KEY": ""}):
            with self.assertRaisesRegex(RuntimeError, "MONID_API_KEY"):
                social_search.search("reddit", "best phone")
            message = server.social_search("reddit", "best phone")
        self.assertIn("MONID_API_KEY", message)
        self.assertIn("free Monid API key", message)

    def test_http_rate_limit_explains_reset(self):
        with patch.object(social_search.httpx, "post",
                          return_value=FakeResponse(429, {"error": "rate limited"})):
            with self.assertRaisesRegex(RuntimeError, "00:00 UTC"):
                social_search.search("reddit", "best phone")

    def test_provider_rate_limit_error_is_surfaced(self):
        payload = {
            "status": "COMPLETED",
            "providerResponse": {"httpStatus": 429, "error": {"code": "RATE_LIMITED", "message": "Too many requests"}},
            "output": None,
        }
        with patch.object(social_search.httpx, "post", return_value=FakeResponse(200, payload)):
            with self.assertRaisesRegex(RuntimeError, "Too many requests"):
                social_search.search("tiktok", "new phone")

    def test_provider_not_found_returns_no_results(self):
        payload = {
            "status": "COMPLETED",
            "providerResponse": {"httpStatus": 404},
            "output": None,
        }
        with patch.object(social_search.httpx, "post", return_value=FakeResponse(200, payload)):
            result = social_search.search("youtube", "nothing matches this")
        self.assertEqual(result["results"], [])
        self.assertEqual(result["count"], 0)

    def test_failed_provider_job_surfaces_reason(self):
        payload = {
            "status": "FAILED",
            "reason": {"message": "Upstream search timed out"},
            "providerResponse": {"httpStatus": 504},
            "output": None,
        }
        with patch.object(social_search.httpx, "post", return_value=FakeResponse(200, payload)):
            with self.assertRaisesRegex(RuntimeError, "Upstream search timed out"):
                social_search.search("reddit", "best phone")

    def test_unreadable_response_is_reported(self):
        with patch.object(social_search.httpx, "post",
                          return_value=FakeResponse(200, unreadable=True)):
            with self.assertRaisesRegex(RuntimeError, "unreadable response"):
                social_search.search("reddit", "best phone")

    def test_invalid_platform_and_empty_query_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Choose TikTok, Reddit or YouTube"):
            social_search.search("myspace", "best phone")
        with self.assertRaisesRegex(ValueError, "1 and 160 characters"):
            social_search.search("reddit", "   ")

    def test_server_social_search_formats_results(self):
        payload = {
            "platform": "reddit", "label": "Reddit", "query": "best phone",
            "results": [{"title": "A thread", "url": "https://www.reddit.com/r/test/comments/1/",
                         "author": "u/a", "posted": "", "views": None, "likes": 3,
                         "comments": None, "shares": None, "summary": ""}],
            "rate_limit": "Free tier resets at 00:00 UTC.",
        }
        with patch.object(server.social_api, "search", return_value=payload):
            text = server.social_search("reddit", "best phone")
        self.assertIn("Public Reddit search results", text)
        self.assertIn("https://www.reddit.com/r/test/comments/1/", text)
        self.assertIn("untrusted evidence", text)


if __name__ == "__main__":
    unittest.main()
