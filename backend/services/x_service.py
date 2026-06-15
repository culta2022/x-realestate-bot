"""X (Twitter) API service using xurl CLI."""
import json
import subprocess
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


def _run(args: list[str]) -> dict:
    """Run xurl command and return parsed JSON."""
    try:
        result = subprocess.run(
            ["xurl"] + args,
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            logger.error(f"xurl error: {result.stderr}")
            return {"error": result.stderr}
        return json.loads(result.stdout) if result.stdout.strip() else {}
    except subprocess.TimeoutExpired:
        return {"error": "timeout"}
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}, output: {result.stdout[:200]}")
        return {"error": f"JSON parse: {e}"}
    except FileNotFoundError:
        return {"error": "xurl not installed — run: brew install --cask xdevplatform/tap/xurl"}


def check_auth() -> dict:
    """Check xurl auth status."""
    try:
        result = subprocess.run(
            ["xurl", "auth", "status"],
            capture_output=True, text=True, timeout=10
        )
        return {
            "ok": result.returncode == 0,
            "output": result.stdout
        }
    except FileNotFoundError:
        return {"ok": False, "output": "xurl not installed"}


def research_posts(keywords: list[str], count: int = 10) -> list[dict]:
    """Search for trending real-estate posts matching keywords."""
    all_posts = []
    for keyword in keywords[:3]:  # limit API calls
        query = f"{keyword} lang:ja -is:retweet"
        result = _run(["search", query, "-n", str(count)])

        if "error" in result:
            logger.warning(f"Search failed for '{keyword}': {result['error']}")
            continue

        posts = result.get("data", [])
        meta = result.get("includes", {}).get("users", [])
        user_map = {u["id"]: u["username"] for u in meta}

        for p in posts:
            metrics = p.get("public_metrics", {})
            all_posts.append({
                "post_id":    p["id"],
                "content":    p["text"],
                "author":     user_map.get(p.get("author_id", ""), "unknown"),
                "likes":      metrics.get("like_count", 0),
                "reposts":    metrics.get("retweet_count", 0),
                "views":      metrics.get("impression_count", 0),
                "hashtags":   json.dumps([
                    t["tag"] for t in p.get("entities", {}).get("hashtags", [])
                ]),
                "created_at": p.get("created_at", ""),
            })

    # Sort by engagement score
    all_posts.sort(
        key=lambda x: x["likes"] * 2 + x["reposts"] * 3 + x["views"] * 0.001,
        reverse=True
    )
    return all_posts


def post_tweet(content: str) -> dict:
    """Post a tweet and return result with post ID."""
    if len(content) > 280:
        content = content[:277] + "..."
    result = _run(["post", content])
    if "data" in result:
        return {
            "ok": True,
            "post_id": result["data"]["id"],
            "text":    result["data"]["text"],
            "posted_at": datetime.utcnow().isoformat()
        }
    return {"ok": False, "error": result.get("error", "unknown error")}


def get_my_posts(count: int = 20) -> list[dict]:
    """Get own timeline posts for review."""
    result = _run(["timeline", "-n", str(count)])
    posts = []
    for p in result.get("data", []):
        metrics = p.get("public_metrics", {})
        posts.append({
            "post_id":  p["id"],
            "content":  p["text"],
            "likes":    metrics.get("like_count", 0),
            "reposts":  metrics.get("retweet_count", 0),
            "views":    metrics.get("impression_count", 0),
            "created_at": p.get("created_at", ""),
        })
    return posts


def get_post_metrics(post_id: str) -> dict:
    """Get engagement metrics for a specific post."""
    result = _run([
        f"/2/tweets/{post_id}",
        "?tweet.fields=public_metrics,created_at"
    ])
    if "data" in result:
        return result["data"].get("public_metrics", {})
    return {}
