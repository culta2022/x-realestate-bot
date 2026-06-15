"""AI content generation service using OpenAI API."""
import os
import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


def get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set in environment")
    return OpenAI(api_key=api_key)


def analyze_research(posts: list[dict]) -> dict:
    """Analyze trending posts and extract insights."""
    if not posts:
        return {"themes": [], "hashtags": [], "tone": "", "insights": ""}

    client = get_client()
    summary = "\n\n".join([
        f"[エンゲージメント: いいね{p['likes']} RT{p['reposts']} 表示{p['views']}]\n{p['content']}"
        for p in posts[:10]
    ])

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "不動産SNSマーケティングの専門家として、"
                    "バズっているX投稿を分析してください。"
                    "出力はJSON形式のみで返してください。"
                )
            },
            {
                "role": "user",
                "content": (
                    f"以下の不動産バズ投稿を分析し、次のJSONを返してください:\n"
                    f"{{\n"
                    f'  "themes": ["テーマ1", "テーマ2"],\n'
                    f'  "hashtags": ["#tag1", "#tag2"],\n'
                    f'  "tone": "投稿のトーン説明",\n'
                    f'  "insights": "マーケティングインサイト",\n'
                    f'  "winning_patterns": ["パターン1", "パターン2"]\n'
                    f"}}\n\n投稿:\n{summary}"
                )
            }
        ],
        response_format={"type": "json_object"},
        max_tokens=800
    )

    try:
        return json.loads(response.choices[0].message.content)
    except json.JSONDecodeError:
        return {"error": "Failed to parse AI response"}


def generate_posts(
    analysis: dict,
    settings: dict,
    count: int = 5
) -> list[str]:
    """Generate tweet drafts based on analysis."""
    client = get_client()
    tone = settings.get("tone", "professional")
    audience = settings.get("target_audience", "不動産投資家")
    themes = analysis.get("themes", [])
    patterns = analysis.get("winning_patterns", [])
    hashtags = " ".join(analysis.get("hashtags", [])[:5])

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "あなたは不動産X(Twitter)アカウントの投稿ライターです。"
                    "実用的で価値のある情報を提供し、エンゲージメントを高める投稿を書きます。"
                )
            },
            {
                "role": "user",
                "content": (
                    f"以下の条件でX投稿を{count}件生成してください。\n\n"
                    f"ターゲット: {audience}\n"
                    f"トーン: {tone}\n"
                    f"テーマ: {', '.join(themes[:3])}\n"
                    f"バズパターン: {', '.join(patterns[:2])}\n"
                    f"推奨ハッシュタグ: {hashtags}\n\n"
                    f"条件:\n"
                    f"- 140文字以内（日本語）\n"
                    f"- 具体的な数字や事例を含める\n"
                    f"- 読者の行動を促す\n"
                    f"- 各投稿はJSON配列で返す: [\"投稿1\", \"投稿2\", ...]"
                )
            }
        ],
        response_format={"type": "json_object"},
        max_tokens=1500
    )

    try:
        data = json.loads(response.choices[0].message.content)
        # Handle different response shapes
        if isinstance(data, list):
            return data
        for key in ("posts", "tweets", "contents", "items"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return list(data.values())[0] if data else []
    except (json.JSONDecodeError, IndexError):
        return []


def generate_weekly_review(
    posts: list[dict],
    prev_strategy: str = ""
) -> dict:
    """Generate weekly performance review and strategy recommendations."""
    client = get_client()

    if not posts:
        return {
            "summary": "投稿データがありません。",
            "top_performers": [],
            "strategy_update": "投稿を開始してデータを収集してください。",
            "next_week_focus": []
        }

    post_summary = "\n".join([
        f"- いいね{p['likes']} RT{p['reposts']}: {p['content'][:80]}..."
        for p in sorted(posts, key=lambda x: x["likes"], reverse=True)[:10]
    ])
    avg_likes = sum(p["likes"] for p in posts) / len(posts)
    avg_reposts = sum(p["reposts"] for p in posts) / len(posts)

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": "不動産SNSマーケティングのアナリストとして週次レポートを作成します。"
            },
            {
                "role": "user",
                "content": (
                    f"今週の投稿パフォーマンスを分析し、次週の戦略を提案してください。\n\n"
                    f"統計: 投稿{len(posts)}件 / 平均いいね{avg_likes:.1f} / 平均RT{avg_reposts:.1f}\n\n"
                    f"トップ投稿:\n{post_summary}\n\n"
                    f"前回の戦略: {prev_strategy or 'なし'}\n\n"
                    f"JSONで返してください:\n"
                    f"{{\n"
                    f'  "summary": "今週の総評",\n'
                    f'  "top_performers": ["成功要因1", "成功要因2"],\n'
                    f'  "strategy_update": "方向性修正の提案",\n'
                    f'  "next_week_focus": ["フォーカステーマ1", "フォーカステーマ2"],\n'
                    f'  "content_ideas": ["コンテンツアイデア1", "コンテンツアイデア2"]\n'
                    f"}}"
                )
            }
        ],
        response_format={"type": "json_object"},
        max_tokens=1000
    )

    try:
        return json.loads(response.choices[0].message.content)
    except json.JSONDecodeError:
        return {"error": "Failed to parse review"}
