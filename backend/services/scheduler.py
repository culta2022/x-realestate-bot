"""Scheduler service using APScheduler."""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)
_scheduler = BackgroundScheduler(timezone="Asia/Tokyo")


def run_research_and_generate():
    """研究→解析→投稿生成のパイプライン。"""
    from backend.models.database import get_conn
    from backend.services import x_service, ai_service

    logger.info("▶ Research pipeline started")
    conn = get_conn()

    # 1. 設定読み込み
    settings = dict(
        conn.execute("SELECT key, value FROM settings").fetchall()
    )
    keywords = settings.get("research_keywords", "不動産").split(",")
    daily_count = int(settings.get("post_frequency", "3"))

    # 2. リサーチ
    posts = x_service.research_posts(keywords, count=15)
    if not posts:
        logger.warning("No research posts found")
        conn.close()
        return

    # 3. DB保存
    cur = conn.cursor()
    for p in posts:
        cur.execute("""
            INSERT OR IGNORE INTO research_posts
            (post_id, content, author, likes, reposts, views, hashtags, created_at)
            VALUES (?,?,?,?,?,?,?,?)
        """, (p["post_id"], p["content"], p["author"],
              p["likes"], p["reposts"], p["views"],
              p["hashtags"], p["created_at"]))
    conn.commit()

    # 4. AI解析
    analysis = ai_service.analyze_research(posts)

    # 5. 投稿生成
    drafts = ai_service.generate_posts(analysis, settings, count=daily_count)

    # 6. スケジュール付きで保存
    base_time = datetime.now()
    for i, draft in enumerate(drafts):
        scheduled = base_time + timedelta(hours=i * (24 // max(daily_count, 1)))
        cur.execute("""
            INSERT INTO generated_posts (content, source_ids, scheduled_at, status)
            VALUES (?, ?, ?, 'pending')
        """, (draft, ",".join(p["post_id"] for p in posts[:3]),
              scheduled.isoformat()))
    conn.commit()
    conn.close()
    logger.info(f"✅ Generated {len(drafts)} posts")


def run_auto_post():
    """スケジュール済み投稿を自動公開。"""
    from backend.models.database import get_conn
    from backend.services import x_service

    conn = get_conn()
    settings = dict(conn.execute("SELECT key, value FROM settings").fetchall())

    if settings.get("auto_post_enabled", "false") != "true":
        conn.close()
        return

    now = datetime.now().isoformat()
    due = conn.execute("""
        SELECT id, content FROM generated_posts
        WHERE status = 'pending'
          AND scheduled_at <= ?
        ORDER BY scheduled_at LIMIT 1
    """, (now,)).fetchone()

    if not due:
        conn.close()
        return

    post_id, content = due["id"], due["content"]
    result = x_service.post_tweet(content)

    if result.get("ok"):
        conn.execute("""
            UPDATE generated_posts
            SET status='posted', posted_id=?, posted_at=?
            WHERE id=?
        """, (result["post_id"], result["posted_at"], post_id))
        conn.commit()
        logger.info(f"✅ Auto-posted: {result['post_id']}")
    else:
        logger.error(f"Post failed: {result.get('error')}")
    conn.close()


def run_weekly_review():
    """毎週月曜に週次レビューを実行。"""
    from backend.models.database import get_conn
    from backend.services import x_service, ai_service

    conn = get_conn()
    week_start = (datetime.now() - timedelta(days=7)).isoformat()

    # アカウントの投稿取得
    my_posts = x_service.get_my_posts(count=50)

    # この週の投稿に絞る
    week_posts = [
        p for p in my_posts
        if p.get("created_at", "") >= week_start
    ]

    # 前回の戦略メモ取得
    prev = conn.execute("""
        SELECT strategy_notes FROM weekly_reviews
        ORDER BY created_at DESC LIMIT 1
    """).fetchone()
    prev_strategy = prev["strategy_notes"] if prev else ""

    # AI週次レビュー
    review = ai_service.generate_weekly_review(week_posts, prev_strategy)

    conn.execute("""
        INSERT INTO weekly_reviews
        (week_start, week_end, total_posts, avg_likes, avg_reposts,
         strategy_notes, ai_suggestions)
        VALUES (?,?,?,?,?,?,?)
    """, (
        week_start, datetime.now().isoformat(),
        len(week_posts),
        sum(p["likes"] for p in week_posts) / max(len(week_posts), 1),
        sum(p["reposts"] for p in week_posts) / max(len(week_posts), 1),
        review.get("strategy_update", ""),
        str(review)
    ))
    conn.commit()
    conn.close()
    logger.info("✅ Weekly review completed")


def start_scheduler():
    """スケジューラー起動。"""
    if _scheduler.running:
        return

    # 毎朝8時: リサーチ＆投稿生成
    _scheduler.add_job(
        run_research_and_generate,
        CronTrigger(hour=8, minute=0, timezone="Asia/Tokyo"),
        id="research_and_generate",
        replace_existing=True
    )

    # 1時間ごと: 自動投稿チェック
    _scheduler.add_job(
        run_auto_post,
        IntervalTrigger(hours=1),
        id="auto_post",
        replace_existing=True
    )

    # 毎週月曜9時: 週次レビュー
    _scheduler.add_job(
        run_weekly_review,
        CronTrigger(day_of_week="mon", hour=9, minute=0, timezone="Asia/Tokyo"),
        id="weekly_review",
        replace_existing=True
    )

    _scheduler.start()
    logger.info("✅ Scheduler started")


def stop_scheduler():
    if _scheduler.running:
        _scheduler.shutdown()


def get_jobs() -> list[dict]:
    return [
        {
            "id":        job.id,
            "name":      job.name,
            "next_run":  str(job.next_run_time),
            "trigger":   str(job.trigger)
        }
        for job in _scheduler.get_jobs()
    ]
