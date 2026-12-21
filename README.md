# HETGPT

### **Your AI. Your Intelligence.**

HETGPT is an extensible, self-hosted AI workspace featuring multi-model comparison, interactive study tools, document intelligence, smart memory controls, prompt organization, voice assistance, usage analytics, and Gujarati, Hindi, and English localization.

---

## Key Features

### 1. Visual Identity & Personalization Center

- Original **HETGPT** SVG emblem, favicons, PWA manifests (`site.webmanifest`), OpenSearch descriptor, splash screens, and electric indigo (`#4f46e5` / `#6366f1`) & cyan (`#06b6d4` / `#22d3ee`) light/dark themes.
- **HETGPT Theme Presets** (`Midnight Indigo`, `Obsidian Dark`, `Daylight Crisp`, `Warm Study`, `System Adaptive`), **Chat Density** (`Compact`, `Comfortable`, `Spacious`), **Default AI Model**, and **Default Response Language** in **Settings → General**.

### 2. Multi-Model AI Comparison

- Quick **Compare** toggle next to the composer model selector when 2+ models are available.
- Responsive side-by-side layout displaying model responses with **Select Preferred** controls (`POST /api/v1/hetgpt/comparison/preference`) and rating feedback.

### 3. HETGPT Study Mode (`/study`)

- Interactive student workspace persisted in SQLite/PostgreSQL (`hetgpt_study_session` table via Alembic revision `b9f4e2a1c3d8`):
  - **MCQ Quizzes** with automatic scoring, explanations, and missed-question retry.
  - **3D Flip Flashcards** with **Mark Mastered** and **Needs Revision** tracking.
  - **Topic Explanations** & **Study Notes** tailored for **Beginner** and **Advanced** learners.
  - **Practice Examinations** with marks, hints, and expandable marking rubrics.
  - **Revision Mode** filter + progress analytics in **Gujarati**, **Hindi**, and **English**.

### 4. AI Document Intelligence (`/documents`)

- Upload and index **PDF**, **DOCX**, and **TXT** files via `/api/v1/files/?process=true`.
- Generate **Summaries**, **Key Points**, **Study Notes**, **Terminology**, and **Document Q&A** with source excerpt references and one-click transfer into **Study Mode**.

### 5. Gujarati & Indian Language Support (`gu-IN`, `hi-IN`, `en-US`)

- Complete `gu-IN` (**Gujarati / ગુજરાતી**) interface catalog alongside `hi-IN` and `en-US`, self-hosted variable Noto Sans Gujarati & Noto Sans Devanagari fonts, and a composer/settings **Response Language** selector (`Auto`, `EN`, `ગુજ`, `हिन्दी`).

### 6. HETGPT Smart Memory & Conversation Privacy

- In-chat **Smart Memory Drawer** and Settings controls to add, search, edit, and delete saved preferences.
- **Pause Memory** and per-session **Private Conversation Mode** controls enforced across context recall, built-in memory tools, and post-turn review.

### 7. Smart Prompt Library & Conversation Intelligence

- Workspace & in-chat **Prompt Library** with ★ **Favorites**, category organization (`Study`, `Gujarati`, `Writing`, `Coding`, `Analysis`, `General`), curated templates, search, and quick insertion.
- **Conversation Intelligence Modal** (`Summarize Conversation`, `Extract Action Items`) plus **Markdown (`.md`)** chat export.

### 8. Voice AI & AI Usage Dashboard (`/usage`)

- Explicit microphone capability detection, permission status/request controls, Gujarati/Hindi/English speech recognition configuration, and script-aware browser TTS fallback.
- Lifetime and per-period token analytics (**Input Tokens**, **Output Tokens**, per-model statistics, heatmaps) with **Provider-Reported Cost** shown strictly when returned by connected providers (`Unavailable` / `Not reported` otherwise).

---

## Local Setup & Installation

### Prerequisites

- **Node.js** 20+ and **npm**
- **Python 3.12** (`>= 3.11, < 3.13`)
- [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`
- Optional: Local [Ollama](https://ollama.com/) server or an OpenAI-compatible API key configured in **Admin Settings → Connections**.

### 1. Build Frontend

```bash
npm install --force
npm run build
```

### 2. Install Backend Environment

Option A — Slim environment:

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r backend/requirements-slim.txt
uv pip install --python .venv/bin/python pypdf pytest pytest-asyncio ruff
```

Option B — Full local vector/RAG environment:

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r backend/requirements.txt
```

### 3. Run Migrations & Start HETGPT

```bash
export WEBUI_SECRET_KEY="$(openssl rand -hex 32)"
export DATA_DIR="./backend/data"
export USE_SLIM_DOCKER=true  # omit if using full requirements.txt + Chroma

(cd backend/open_webui && PYTHONPATH=.. ../../.venv/bin/alembic upgrade head)
PYTHONPATH=backend .venv/bin/uvicorn open_webui.main:app --host 127.0.0.1 --port 8080
```

Open **`http://localhost:8080`** to launch HETGPT.

---

## Verification Commands

```bash
# Backend tests & static checks
.venv/bin/pytest backend/tests/test_hetgpt.py -v
.venv/bin/ruff check --select=F --ignore=F401,F403,F405,F541,F811,F841 backend/
.venv/bin/ruff format --check backend/open_webui/routers/hetgpt.py backend/open_webui/models/hetgpt_study.py

# Frontend tests, i18n, checksums & production build
npm run test:frontend -- --run
npm run i18n:check
npm run crypto:verify
npm run build
```

---

## Security

See [SECURITY.md](./SECURITY.md).

## License

Built upon Open WebUI source code (`Copyright (c) 2023- Open WebUI Inc. [Created by Timothy Jaeryang Baek]`). All required license files and third-party notices remain preserved in [LICENSE](./LICENSE), [LICENSE_NOTICE](./LICENSE_NOTICE), [LICENSE_HISTORY](./LICENSE_HISTORY), and [CONTRIBUTOR_LICENSE_AGREEMENT](./CONTRIBUTOR_LICENSE_AGREEMENT) in accordance with license redistribution terms (including Section 4 user-count restrictions for custom branding).
