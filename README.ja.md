# CC-Dashboard

**[中文](README.zh-CN.md)** | **[English](README.md)** | **[日本語](README.ja.md)** | **[한국어](README.ko.md)**

ピクセルアートオフィスインターフェースを備えたマルチモデル AI エージェントスケジューリング・監視プラットフォーム。

## スクリーンショット

### ピクセルオフィス

![オフィス](screenshots/office.png)

### タスクカンバン

![カンバン](screenshots/kanban.png)

## 機能

- **ピクセルオフィス** - Phaser 3 ピクセルアートゲーム。AIエージェントがオフィスシーンにアニメーションキャラクターとして表示
- **タスクカンバン** - ドラッグ＆ドロップのカンバンボード。エージェントの状態を自動検出（バックログ / 進行中 / 入力待ち / 完了）
- **マルチツール検出** - 実行中の Claude Code、Gemini CLI、Codex、OpenCode、Qwen、Trae などを自動検出
- **ライブターミナル** - xterm.js WebSocket ブリッジでエージェントの tmux セッションに接続。スクロール対応
- **エージェントダイアログ** - tmux send-keys でオフィスページから直接エージェントとチャット
- **トークン追跡** - `tokscale` でトークン使用量とコストを集計表示
- **サーバー側永続化** - カンバンのタスク位置と設定がサーバー保存でブラウザ間同期

## 前提条件

| 依存関係 | バージョン | インストール |
|---|---|---|
| Python | >= 3.11 | `brew install python` または [python.org](https://python.org) |
| Node.js | >= 18 | `brew install node` |
| tmux | 任意 | `brew install tmux` |
| tokscale | 最新 | `npm install -g tokscale` |

## クイックスタート

```bash
# 1. リポジトリをクローン
git clone https://github.com/baidu-qian/cc-dashboard.git
cd cc-dashboard

# 2. バックエンド依存関係をインストール
cd backend
pip install -e .
cd ..

# 3. フロントエンド依存関係をインストール
cd frontend
npm install
cd ..

# 4. サービス起動
./service.sh start
```

ブラウザで http://localhost:8000 を開く

## サービス管理

```bash
./service.sh start     # バックエンド + フロントエンド起動
./service.sh stop      # 全サービス停止
./service.sh restart   # 全サービス再起動
./service.sh status    # 実行状態確認
./service.sh logs      # バックエンドログ確認
```

## アーキテクチャ

```
cc-dashboard/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── office.py      # メインAPI
│   │   ├── main.py            # FastAPI + WebSocketターミナルブリッジ
│   │   └── ...
│   ├── pyproject.toml
│   └── run.sh
├── frontend/
│   └── static/
│       ├── index.html          # ピクセルオフィス（Phaser 3）
│       ├── game.js             # ゲームロジック
│       ├── kanban.html         # タスクカンバン
│       └── ...
├── service.sh
├── state.json                  # 自動生成
└── .env.example
```

## API エンドポイント

| エンドポイント | メソッド | 説明 |
|---|---|---|
| `/status` | GET | オフィス状態とエージェントリスト |
| `/agents` | GET | 検出されたAIツールプロセス |
| `/agents/{id}/context` | GET | エージェント詳細 + tmuxセッション |
| `/agents/{id}/history` | GET | tmuxスクロールバッファ |
| `/agents/{id}/send-input` | POST | tmuxセッションにテキスト送信 |
| `/processes/claude` | POST | Claude Codeエージェント作成 |
| `/processes/{id}/stop` | POST | エージェント停止/破棄 |
| `/tokscale-stats` | GET | トークン使用量とコスト |
| `/user-data` | GET/POST | ユーザー設定の永続化 |
| `/ws/terminal/{session}` | WS | WebSocketターミナルブリッジ |

## キーボードショートカット

### カンバンターミナル

| キー | アクション |
|---|---|
| `Shift + 上/下` | 3行スクロール |
| `PageUp / PageDown` | 1ページスクロール |
| `Home / End` | 先頭/末尾へ |
| `Esc` | ターミナルを閉じる |

### コンテキストパネル

| キー | アクション |
|---|---|
| `上 / 下` | 履歴をスクロール |
| `PageUp / PageDown` | 1ページスクロール |

## 環境変数

`.env.example` を `.env` にコピーして設定：

```bash
ANTHROPIC_API_KEY=sk-ant-...
```

## 技術スタック

- **バックエンド**: Python 3.11+, FastAPI, uvicorn
- **フロントエンド**: Phaser 3.80, バニラHTML/JS
- **ターミナル**: xterm.js + WebSocket PTY + tmux
- **トークン統計**: [tokscale](https://github.com/nicepkg/tokscale)

## ライセンス

MIT
