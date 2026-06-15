# 🏠 X 不動産Bot — 自動運用ツール

不動産分野のX(Twitter)アカウントを完全自動運用するツールです。

## 機能

| 機能 | 説明 |
|------|------|
| 🔍 **リサーチ** | 不動産関連のバズ投稿を自動収集・分析 |
| 🤖 **AI投稿生成** | GPT-4o-miniがバズ分析から最適な投稿を生成 |
| 📤 **自動投稿** | スケジュールに従ってXへ自動投稿 |
| 📈 **週次レビュー** | 毎週月曜にパフォーマンス分析と戦略修正 |
| 🖥️ **Web UI** | ダッシュボードで全機能を直感的に操作 |

## スケジュール

- **毎朝 8:00**: バズ投稿リサーチ＆AI投稿生成
- **毎時**: スケジュール済み投稿の自動公開
- **毎週月曜 9:00**: 週次パフォーマンスレビュー＆戦略修正

---

## セットアップ

### 1. リポジトリをクローン

```bash
git clone https://github.com/YOUR_USERNAME/x-realestate-bot.git
cd x-realestate-bot
```

### 2. Python仮想環境

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. 環境変数を設定

```bash
cp .env.example .env
# .env を編集して OPENAI_API_KEY を設定
```

### 4. X (Twitter) API 認証

xurl CLIをインストール:

```bash
# macOS
brew install --cask xdevplatform/tap/xurl

# Linux / その他
curl -fsSL https://raw.githubusercontent.com/xdevplatform/xurl/main/install.sh | bash
```

[X Developer Portal](https://developer.x.com/en/portal/dashboard) でアプリを作成後:

```bash
xurl auth apps add my-app --client-id YOUR_CLIENT_ID --client-secret YOUR_CLIENT_SECRET
xurl auth oauth2 --app my-app
xurl auth default my-app
xurl auth status  # 確認
```

### 5. サーバー起動

```bash
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

ブラウザで http://localhost:8000 を開きます。

---

## Docker で起動

```bash
# .env ファイルを設定後
docker-compose up -d
```

> **注意**: xurl の認証情報 (`~/.xurl`) をコンテナにマウントするか、
> コンテナ内で `xurl auth` を実行してください。

---

## Web UI の使い方

### ダッシュボード (`/`)
- 統計サマリー（リサーチ数・生成数・投稿済み・予定）
- 投稿待ち一覧（即時公開ボタン付き）
- トレンド投稿プレビュー
- 最新週次レビュー

### リサーチ (`/research`)
- バズ投稿の一覧（いいね/RT/表示数でソート）
- エンゲージメントスコア表示

### 投稿管理 (`/posts`)
- 全投稿の確認・編集・即時公開・削除
- ステータスフィルター（待機中/投稿済み）

### 週次レビュー (`/reviews`)
- 週ごとのパフォーマンス分析
- AI戦略提案・来週のフォーカステーマ

### 設定 (`/settings`)
- 自動投稿ON/OFF
- 1日の投稿数
- リサーチキーワード
- 投稿トーン・ターゲット設定

---

## 必要なAPI

| API | 用途 | 取得先 |
|-----|------|--------|
| **X API** (xurl) | 投稿・リサーチ | [developer.x.com](https://developer.x.com) |
| **OpenAI API** | 投稿生成・分析 | [platform.openai.com](https://platform.openai.com) |

> X APIは無料プランでも動作しますが、リクエスト制限があります。

---

## プロジェクト構成

```
x-realestate-bot/
├── main.py                    # FastAPI エントリポイント
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── backend/
│   ├── models/
│   │   └── database.py        # SQLite スキーマ
│   ├── services/
│   │   ├── x_service.py       # X API (xurl CLI)
│   │   ├── ai_service.py      # OpenAI 投稿生成
│   │   └── scheduler.py       # APScheduler
│   └── routers/
│       └── api.py             # REST API エンドポイント
├── frontend/
│   └── templates/             # Jinja2 + Tailwind CSS
│       ├── base.html
│       ├── index.html         # ダッシュボード
│       ├── posts.html         # 投稿管理
│       ├── research.html      # リサーチ
│       ├── reviews.html       # 週次レビュー
│       └── settings.html      # 設定
└── data/
    └── app.db                 # SQLite DB (自動生成)
```

---

## ライセンス

MIT
