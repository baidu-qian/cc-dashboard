# CC-Dashboard

**[中文](README.zh-CN.md)** | **[English](README.md)** | **[日本語](README.ja.md)** | **[한국어](README.ko.md)**

픽셀 아트 오피스 인터페이스를 갖춘 멀티 모델 AI 에이전트 스케줄링 및 관찰 플랫폼.

## 스크린샷

### 픽셀 오피스

![오피스](screenshots/office.png)

### 작업 칸반

![칸반](screenshots/kanban.png)

## 기능

- **픽셀 오피스** - Phaser 3 픽셀 아트 게임. AI 에이전트가 애니메이션 캐릭터로 오피스에 등장
- **작업 칸반** - 드래그 앤 드롭 칸반 보드. 에이전트 상태 자동 감지 (백로그 / 진행 중 / 입력 대기 / 완료)
- **멀티 툴 감지** - 실행 중인 Claude Code, Gemini CLI, Codex, OpenCode, Qwen, Trae 등 자동 발견
- **라이브 터미널** - xterm.js WebSocket 브리지로 에이전트 tmux 세션에 연결. 스크롤 지원
- **에이전트 대화** - tmux send-keys로 오피스 페이지에서 에이전트와 직접 채팅
- **토큰 추적** - `tokscale`로 토큰 사용량 및 비용 집계 표시
- **서버 측 영속화** - 칸반 작업 위치와 설정이 서버 저장으로 브라우저 간 동기화

## 필수 조건

| 의존성 | 버전 | 설치 |
|---|---|---|
| Python | >= 3.11 | `brew install python` 또는 [python.org](https://python.org) |
| Node.js | >= 18 | `brew install node` |
| tmux | 모든 버전 | `brew install tmux` |
| tokscale | 최신 | `npm install -g tokscale` |

## 빠른 시작

```bash
# 1. 저장소 클론
git clone https://github.com/baidu-qian/cc-dashboard.git
cd cc-dashboard

# 2. 백엔드 의존성 설치
cd backend
pip install -e .
cd ..

# 3. 프론트엔드 의존성 설치
cd frontend
npm install
cd ..

# 4. 서비스 시작
./service.sh start
```

브라우저에서 http://localhost:8000 열기

## 서비스 관리

```bash
./service.sh start     # 백엔드 + 프론트엔드 시작
./service.sh stop      # 모든 서비스 중지
./service.sh restart   # 모든 서비스 재시작
./service.sh status    # 실행 상태 확인
./service.sh logs      # 백엔드 로그 확인
```

## 아키텍처

```
cc-dashboard/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── office.py      # 메인 API
│   │   ├── main.py            # FastAPI + WebSocket 터미널 브릿지
│   │   └── ...
│   ├── pyproject.toml
│   └── run.sh
├── frontend/
│   └── static/
│       ├── index.html          # 픽셀 오피스 (Phaser 3)
│       ├── game.js             # 게임 로직
│       ├── kanban.html         # 작업 칸반
│       └── ...
├── service.sh
├── state.json                  # 자동 생성
└── .env.example
```

## API 엔드포인트

| 엔드포인트 | 메서드 | 설명 |
|---|---|---|
| `/status` | GET | 오피스 상태 및 에이전트 목록 |
| `/agents` | GET | 감지된 AI 도구 프로세스 |
| `/agents/{id}/context` | GET | 에이전트 상세 + tmux 세션 |
| `/agents/{id}/history` | GET | tmux 스크롤 버퍼 |
| `/agents/{id}/send-input` | POST | tmux 세션에 텍스트 전송 |
| `/processes/claude` | POST | Claude Code 에이전트 생성 |
| `/processes/{id}/stop` | POST | 에이전트 중지/파괴 |
| `/tokscale-stats` | GET | 토큰 사용량 및 비용 |
| `/user-data` | GET/POST | 사용자 설정 영속화 |
| `/ws/terminal/{session}` | WS | WebSocket 터미널 브릿지 |

## 키보드 단축키

### 칸반 터미널

| 키 | 동작 |
|---|---|
| `Shift + 위/아래` | 3줄 스크롤 |
| `PageUp / PageDown` | 1페이지 스크롤 |
| `Home / End` | 처음/끝으로 |
| `Esc` | 터미널 닫기 |

### 컨텍스트 패널

| 키 | 동작 |
|---|---|
| `위 / 아래` | 히스토리 스크롤 |
| `PageUp / PageDown` | 1페이지 스크롤 |

## 환경 변수

`.env.example`을 `.env`로 복사 후 설정:

```bash
ANTHROPIC_API_KEY=sk-ant-...
```

## 기술 스택

- **백엔드**: Python 3.11+, FastAPI, uvicorn
- **프론트엔드**: Phaser 3.80, 바닐라 HTML/JS
- **터미널**: xterm.js + WebSocket PTY + tmux
- **토큰 통계**: [tokscale](https://github.com/nicepkg/tokscale)

## 라이선스

MIT
