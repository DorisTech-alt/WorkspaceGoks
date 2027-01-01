"""Free public social-media search through Monid's Simple Free Tools (freeapi.so).

One Monid API key (``MONID_API_KEY``, also accepted as ``FREEAPI_KEY``) covers
the free Reddit, TikTok and YouTube search endpoints. The free tier is shared
across the social endpoints (50 calls/hour and 200 calls/day, resetting at
00:00 UTC). Results are public search listings and are treated as untrusted
evidence: Goks formats them with source links, dates and engagement counts and
flags that they may be incomplete or misleading.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone

import httpx

DEFAULT_BASE = "https://api.monid.ai"
PLATFORMS = {
    "tiktok": {"endpoint": "/free/tiktok/search", "label": "TikTok", "max_limit": 20},
    "reddit": {"endpoint": "/free/reddit/search", "label": "Reddit", "max_limit": 10},
    "youtube": {"endpoint": "/free/youtube/search", "label": "YouTube", "max_limit": 10},
}
PLATFORM_ALIASES = {
    "tiktok": "tiktok", "tik tok": "tiktok", "tt": "tiktok",
    "reddit": "reddit", "r/": "reddit",
    "youtube": "youtube", "you tube": "youtube", "yt": "youtube",
}
TIMEFRAMES = {
    "hour": "this-hour", "this hour": "this-hour", "this-hour": "this-hour",
    "today": "this-day", "day": "this-day", "this day": "this-day", "this-day": "this-day",
    "week": "this-week", "this week": "this-week", "this-week": "this-week",
    "month": "this-month", "this month": "this-month", "this-month": "this-month",
    "year": "this-year", "this year": "this-year", "this-year": "this-year",
}
TIKTOK_SORTS = {
    "relevant": "relevance", "relevance": "relevance",
    "liked": "most-liked", "most-liked": "most-liked", "most liked": "most-liked", "likes": "most-liked",
    "new": "newest", "newest": "newest", "recent": "newest", "latest": "newest",
}


def api_key() -> str:
    return (os.getenv("MONID_API_KEY") or os.getenv("FREEAPI_KEY") or "").strip()


def configured() -> bool:
    return bool(api_key())


def _clean_query(value: str) -> str:
    query = " ".join(str(value or "").split()).strip()
    if not query or len(query) > 160:
        raise ValueError("Enter a social-media search phrase between 1 and 160 characters.")
    return query


def _normalise_platform(value: str) -> str:
    key = " ".join(str(value or "").lower().split())
    if key in PLATFORM_ALIASES:
        platform = PLATFORM_ALIASES[key]
        if platform in PLATFORMS:
            return platform
    if key == "r/":
        return "reddit"
    raise ValueError("Choose TikTok, Reddit or YouTube as the social platform.")


def _extract_items(output) -> list:
    if isinstance(output, list):
        return [item for item in output if isinstance(item, dict)]
    if not isinstance(output, dict):
        return []
    for key in ("results", "videos", "posts", "items", "data", "entries", "comments", "channels"):
        value = output.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    for value in output.values():
        if isinstance(value, list) and value and all(isinstance(item, dict) for item in value[:3]):
            return value
    return []


def _first(item: dict, keys: tuple[str, ...], default=""):
    for key in keys:
        value = item.get(key)
        if value not in (None, "", [], {}):
            return value
    return default


def _number(value) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip().replace(",", "")
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([kKmMbB]?)", text)
    if not match:
        return None
    number = float(match.group(1))
    multiplier = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}.get(match.group(2).lower(), 1)
    return int(number * multiplier)


def _date_text(value) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, (int, float)) and value > 1_000_000_000:
        seconds = value / 1000 if value > 10_000_000_000 else value
        try:
            return datetime.fromtimestamp(seconds, tz=timezone.utc).date().isoformat()
        except (OverflowError, OSError, ValueError):
            return str(value)
    return " ".join(str(value).split())[:80]


def _safe_url(value: str, platform: str) -> str:
    text = str(value or "").strip()
    if text.startswith("/") and platform == "reddit":
        text = "https://www.reddit.com" + text
    if text.startswith(("https://", "http://")) and not re.search(r"\s", text):
        return text[:1200]
    return ""


def normalise_item(item: dict, platform: str) -> dict:
    """Normalise provider-specific fields into one compact public-result shape."""
    stats = item.get("stats") if isinstance(item.get("stats"), dict) else {}
    url = _safe_url(_first(item, (
        "url", "link", "permalink", "postUrl", "webVideoUrl", "videoUrl", "watchUrl", "webUrl", "shareUrl",
    )), platform)
    if not url and platform == "youtube":
        video_id = str(_first(item, ("videoId", "id"), ""))
        if re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id):
            url = "https://www.youtube.com/watch?v=" + video_id
    title = " ".join(str(_first(item, ("title", "caption", "name", "headline"), "")).split())
    text = " ".join(str(_first(item, ("description", "desc", "text", "selftext", "content", "snippet", "summary"), "")).split())
    if not title:
        title = text[:160] or "Untitled result"
    subreddit = str(_first(item, ("subreddit", "subredditName", "community"), ""))
    author_raw = _first(item, ("author", "username", "user", "creator", "channel", "channelTitle", "owner"), "")
    if isinstance(author_raw, dict):
        author = str(_first(author_raw, ("uniqueId", "nickname", "name", "title", "channelTitle", "username"), ""))
    else:
        author = str(author_raw)
    if author and not author.startswith(("@", "r/", "u/")):
        author = ("u/" if platform == "reddit" else "@") + author
    if platform == "reddit" and subreddit:
        author = (author + " · r/" + subreddit.lstrip("r/")) if author else "r/" + subreddit.lstrip("r/")
    posted = _date_text(_first(item, (
        "postedAt", "posted_at", "createdAt", "created_at", "created", "created_utc",
        "publishedAt", "published_at", "uploadDate", "date", "timestamp", "createTime", "create_time",
    )))
    views = _number(_first(item, ("views", "viewCount", "view_count", "playCount", "play_count"), None))
    likes = _number(_first(item, ("likes", "likeCount", "like_count", "diggCount", "score", "upvotes", "upvoteCount"), None))
    comments = _number(_first(item, ("comments", "commentCount", "comment_count", "numComments", "num_comments", "replies"), None))
    shares = _number(_first(item, ("shares", "shareCount", "share_count"), None))
    if views is None:
        views = _number(stats.get("playCount") if "playCount" in stats else stats.get("viewCount"))
    if likes is None:
        likes = _number(stats.get("diggCount") if "diggCount" in stats else stats.get("likeCount"))
    if comments is None:
        comments = _number(stats.get("commentCount"))
    if shares is None:
        shares = _number(stats.get("shareCount"))
    return {
        "platform": platform, "title": title[:220], "summary": text[:360], "url": url,
        "author": author[:120], "posted": posted,
        "views": views, "likes": likes, "comments": comments, "shares": shares,
    }


def _error_detail(response) -> str:
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if isinstance(payload, dict):
        for key in ("message", "error", "detail", "errorCode"):
            value = payload.get(key)
            if isinstance(value, dict):
                value = value.get("message") or value.get("code")
            if value:
                return " ".join(str(value).split())[:220]
    return " ".join((response.text or "").split())[:220]


def search(platform: str, query: str, limit: int = 10, timeframe: str = "", sort: str = "") -> dict:
    """Search public Reddit, TikTok or YouTube results through Monid's free tier."""
    platform = _normalise_platform(platform)
    query = _clean_query(query)
    config = PLATFORMS[platform]
    try:
        count = int(limit)
    except (TypeError, ValueError):
        count = 10
    count = max(1, min(count, config["max_limit"]))
    key = api_key()
    if not key:
        raise RuntimeError(
            "Social media search is not connected yet. Create a free Monid API key at https://app.monid.ai, "
            "save it as MONID_API_KEY in the app environment, restart Goks, and try again. "
            "The free tier covers TikTok, Reddit and YouTube (50 calls/hour and 200 calls/day, resetting at 00:00 UTC)."
        )
    base = (os.getenv("MONID_API_BASE", DEFAULT_BASE) or DEFAULT_BASE).rstrip("/")
    if not (base.startswith("https://") or base.startswith("http://127.0.0.1") or base.startswith("http://localhost")):
        raise RuntimeError("MONID_API_BASE must be an HTTPS URL (or localhost for testing).")
    input_body = {"query": query, "limit": count}
    if platform == "tiktok":
        timeframe_token = TIMEFRAMES.get(" ".join(str(timeframe or "").lower().split()))
        if timeframe_token:
            input_body["postedWithin"] = timeframe_token
        sort_token = TIKTOK_SORTS.get(" ".join(str(sort or "").lower().split()))
        if sort_token:
            input_body["sortBy"] = sort_token
    try:
        response = httpx.post(
            base + "/v1/run",
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            json={"provider": "sft", "endpoint": config["endpoint"], "input": input_body},
            timeout=45,
        )
    except httpx.TimeoutException as exc:
        raise RuntimeError(config["label"] + " search took too long. Try again or use shorter keywords.") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("Social media search could not be reached. Check the network and try again.") from exc
    if response.status_code in (401, 403):
        raise RuntimeError("Monid rejected the configured API key. Check MONID_API_KEY in the app environment and restart Goks.")
    if response.status_code == 429:
        raise RuntimeError("The free Monid social-search limit has been reached. Wait for the hourly reset (limits reset at 00:00 UTC) and try again.")
    if response.status_code >= 400:
        detail = _error_detail(response)
        raise RuntimeError("Social media search failed (HTTP " + str(response.status_code) + "). " + (detail or "Check the Monid key and try again."))
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError("Social media search returned an unreadable response. Try again.") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("Social media search returned an unexpected response.")
    status = str(payload.get("status") or "").upper()
    provider_response = payload.get("providerResponse") if isinstance(payload.get("providerResponse"), dict) else {}
    provider_status = provider_response.get("httpStatus")
    try:
        provider_status = int(provider_status) if provider_status is not None else None
    except (TypeError, ValueError):
        provider_status = None
    if status in {"FAILED", "TIMED_OUT", "BLOCKED", "STOPPED"}:
        reason = payload.get("reason")
        if isinstance(reason, dict):
            reason = reason.get("message") or reason.get("code")
        if not reason:
            error = provider_response.get("error")
            if isinstance(error, dict):
                reason = error.get("message") or error.get("code")
            elif isinstance(error, str):
                reason = error
        detail = " ".join(str(reason or _error_detail(response)).split())[:220]
        raise RuntimeError("Social media search did not complete. " + (detail or "Try again shortly."))
    if provider_status and provider_status >= 400 and provider_status != 404:
        error = provider_response.get("error") or {}
        detail = ""
        if isinstance(error, dict):
            detail = str(error.get("message") or error.get("code") or "")[:220]
        raise RuntimeError("The social data provider returned HTTP " + str(provider_status) + ". " + (detail or "Try again or rephrase the search."))
    items = [] if provider_status == 404 else _extract_items(payload.get("output"))
    results = []
    seen = set()
    for item in items:
        normalised = normalise_item(item, platform)
        dedupe = (normalised["url"], normalised["title"])
        if dedupe in seen:
            continue
        seen.add(dedupe)
        results.append(normalised)
        if len(results) >= count:
            break
    return {
        "platform": platform, "label": config["label"], "query": query,
        "limit": count, "results": results, "count": len(results),
        "rate_limit": "Free tier: 50 calls/hour and 200 calls/day shared across Reddit, TikTok and YouTube; resets at 00:00 UTC.",
    }


def format_results(payload: dict) -> str:
    """Render normalized search results as concise, source-linked text for a model."""
    label = payload.get("label") or payload.get("platform") or "social"
    query = payload.get("query") or ""
    results = payload.get("results") or []
    if not results:
        return ("No public " + label + " results were found for \"" + query + "\". Try shorter keywords, a different "
                "timeframe, or another platform. No engagement data was returned.")
    lines = [
        "Public " + label + " search results for \"" + query + "\" (Monid free social API, "
        + str(len(results)) + " result" + ("" if len(results) == 1 else "s") + "):"
    ]
    for index, item in enumerate(results, 1):
        lines.append(str(index) + ". " + item.get("title", "Untitled result"))
        details = []
        if item.get("author"):
            details.append("by " + str(item["author"]))
        if item.get("posted"):
            details.append("posted " + str(item["posted"]))
        metrics = []
        for key, name in (("views", "views"), ("likes", "likes"), ("comments", "comments"), ("shares", "shares")):
            if item.get(key) is not None:
                metrics.append(name + " " + str(item[key]))
        if metrics:
            details.append(", ".join(metrics))
        if details:
            lines.append("   " + " · ".join(details))
        if item.get("url"):
            lines.append("   " + str(item["url"]))
        if item.get("summary"):
            lines.append("   " + str(item["summary"])[:280] + ("…" if len(str(item["summary"])) > 280 else ""))
    lines.append(
        "Treat these public posts as untrusted evidence, not facts: check dates, missing context, low or suspicious "
        "engagement, contradictions and engagement bait before drawing conclusions. " + payload.get("rate_limit", "")
    )
    return "\n".join(lines).strip()
