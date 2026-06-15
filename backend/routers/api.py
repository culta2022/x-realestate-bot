"""FastAPI routers: research, posts, reviews, settings."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from backend.models.database import get_conn
from backend.services import x_service, ai_service, scheduler as sched

router = APIRouter()


# ── Research ──────────────────────────────────────────────────────────────

@router.post("/research/run")
def run_research():
    """手動でリサーチを実行。"""
    try:
        sched.run_research_and_generate()
        return {"ok": True, "message": "リサーチと投稿生成が完了しました"}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/research/posts")
def get_research_posts(limit: int = 30):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM research_posts
        ORDER BY likes DESC LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Generated Posts ───────────────────────────────────────────────────────

class PostUpdate(BaseModel):
    content: Optional[str] = None
    status: Optional[str] = None
    scheduled_at: Optional[str] = None


@router.get("/posts")
def get_posts(status: Optional[str] = None):
    conn = get_conn()
    if status:
        rows = conn.execute(
            "SELECT * FROM generated_posts WHERE status=? ORDER BY created_at DESC",
            (status,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM generated_posts ORDER BY created_at DESC LIMIT 50"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.patch("/posts/{post_id}")
def update_post(post_id: int, body: PostUpdate):
    conn = get_conn()
    if body.content:
        conn.execute("UPDATE generated_posts SET content=? WHERE id=?",
                     (body.content, post_id))
    if body.status:
        conn.execute("UPDATE generated_posts SET status=? WHERE id=?",
                     (body.status, post_id))
    if body.scheduled_at:
        conn.execute("UPDATE generated_posts SET scheduled_at=? WHERE id=?",
                     (body.scheduled_at, post_id))
    conn.commit()
    conn.close()
    return {"ok": True}


@router.post("/posts/{post_id}/publish")
def publish_post(post_id: int):
    """指定した投稿を今すぐ公開。"""
    conn = get_conn()
    row = conn.execute(
        "SELECT content FROM generated_posts WHERE id=?", (post_id,)
    ).fetchone()
    if not row:
        raise HTTPException(404, "Post not found")

    result = x_service.post_tweet(row["content"])
    if result.get("ok"):
        conn.execute("""
            UPDATE generated_posts
            SET status='posted', posted_id=?, posted_at=?
            WHERE id=?
        """, (result["post_id"], result["posted_at"], post_id))
        conn.commit()
        conn.close()
        return {"ok": True, "post_id": result["post_id"]}

    conn.close()
    raise HTTPException(500, result.get("error", "Post failed"))


@router.delete("/posts/{post_id}")
def delete_post(post_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM generated_posts WHERE id=?", (post_id,))
    conn.commit()
    conn.close()
    return {"ok": True}


# ── Weekly Reviews ────────────────────────────────────────────────────────

@router.get("/reviews")
def get_reviews(limit: int = 10):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM weekly_reviews ORDER BY created_at DESC LIMIT ?
    """, (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.post("/reviews/run")
def run_review():
    try:
        sched.run_weekly_review()
        return {"ok": True, "message": "週次レビューが完了しました"}
    except Exception as e:
        raise HTTPException(500, str(e))


# ── Settings ──────────────────────────────────────────────────────────────

class SettingsUpdate(BaseModel):
    post_frequency: Optional[str] = None
    research_keywords: Optional[str] = None
    auto_post_enabled: Optional[str] = None
    tone: Optional[str] = None
    target_audience: Optional[str] = None


@router.get("/settings")
def get_settings():
    conn = get_conn()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}


@router.post("/settings")
def update_settings(body: SettingsUpdate):
    conn = get_conn()
    for key, value in body.model_dump(exclude_none=True).items():
        conn.execute("""
            INSERT OR REPLACE INTO settings (key, value, updated_at)
            VALUES (?, ?, datetime('now'))
        """, (key, value))
    conn.commit()
    conn.close()
    return {"ok": True}


# ── Scheduler & Status ────────────────────────────────────────────────────

@router.get("/scheduler/jobs")
def list_jobs():
    return sched.get_jobs()


@router.post("/scheduler/research")
def trigger_research():
    try:
        sched.run_research_and_generate()
        return {"ok": True}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/scheduler/review")
def trigger_review():
    try:
        sched.run_weekly_review()
        return {"ok": True}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/status/auth")
def check_auth():
    return x_service.check_auth()


@router.get("/stats")
def get_stats():
    conn = get_conn()
    total_research = conn.execute("SELECT COUNT(*) FROM research_posts").fetchone()[0]
    total_posts = conn.execute("SELECT COUNT(*) FROM generated_posts").fetchone()[0]
    posted = conn.execute(
        "SELECT COUNT(*) FROM generated_posts WHERE status='posted'"
    ).fetchone()[0]
    pending = conn.execute(
        "SELECT COUNT(*) FROM generated_posts WHERE status='pending'"
    ).fetchone()[0]
    total_reviews = conn.execute("SELECT COUNT(*) FROM weekly_reviews").fetchone()[0]
    conn.close()
    return {
        "research_posts": total_research,
        "generated_posts": total_posts,
        "posted": posted,
        "pending": pending,
        "weekly_reviews": total_reviews,
    }
