# CHANDU AI LAB
### Personal AI Operating System · Intelligence Redefined

[![Chandu AI Lab CI](https://github.com/chanduff444-dot/CHANDU_AI_LAB/actions/workflows/ci.yml/badge.svg)](https://github.com/chanduff444-dot/CHANDU_AI_LAB/actions/workflows/ci.yml)
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/deploy?repository=chanduff444-dot/CHANDU_AI_LAB&branch=main&mainModule=lab_app.py)

> A dual-runtime AI & 3D Studio workspace:
> - **Public Web Showcase (`lab_app.py` on Streamlit Cloud):** 11 live, 100% browser-safe interactive compute labs (3D/2D Game Lab Engine, RL Snake + NN Visualiser, 3D OLAP Warehouse, Turing Machine Lab, Automata Workbench, Physics Engine, NLE Video Studio, Parallel Ops Hub, Experiment Lab & System Dashboard) — zero API keys required.
> - **Native Desktop AI Lab OS (`desktop_app.py` / `start_ck_desktop.bat`):** Full 20-module local FastAPI Desktop App harnessing NVIDIA RTX GPU, 24-core Numba/PyTorch compute, local Ollama LLMs, ChromaDB Vector RAG, Multi-Agent Builder & OS DevTools.

---

## Quick Start

### 1. View Public Web Showcase (Streamlit Community Cloud)
Live Showcase: **[chanduff444-dot-chandu-ai-lab-lab-app-bo4fui.streamlit.app](https://chanduff444-dot-chandu-ai-lab-lab-app-bo4fui.streamlit.app/)** (`main` branch · `lab_app.py`)  
Or run the Web Showcase locally:
```bash
pip install -r requirements.txt
streamlit run lab_app.py
# Pass CK_SHOWCASE_MODE=0 locally to unlock legacy 20-module Streamlit mode
```

### 2. Run Full 20-Module GPU + Local Ollama Desktop AI OS
```bash
pip install -r requirements-desktop.txt
python desktop_app.py   # or double-click start_ck_desktop.bat on Windows
```

---

## What Is This?

Chandu AI Lab is a personal AI operating system built with Streamlit. It's not just a chatbot — it's a system that watches how you think, scores your skills, routes your questions to the right AI engine, tracks every feature & memory access in a Star Schema OLAP Data Warehouse, and lets you train reinforcement learning agents in real time.

Every interaction is logged. Every session makes the system smarter about *you*.

---

## Features

| Module | What It Does |
|--------|-------------|
| 🧠 **Brain** | Hybrid chat engine — auto-routes between code mode, retrieval, and general chat |
| 🤖 **Builder** | Generate full apps with an AI agent loop — preview HTML live in browser |
| 📚 **Knowledge** | Upload PDFs to expand the system's memory via vector embeddings |
| 🧪 **Experiments** | Log, compare and analyze ML model runs with accuracy/loss tracking |
| 📊 **Dashboard** | Live cognitive performance scores — CSI, Depth, Balance, Ownership |
| ⚡ **AI Operations Hub** | Hardware-adaptive parallel DAG task orchestrator, multi-model Ollama fan-out, live Mission Control, SVG Gantt timeline & persistent SQLite history |
| 🧊 **OLAP Warehouse** | Star Schema SQLite Data Warehouse, live process telemetry & animated 3D OLAP Cube (Roll-up, Drill-down, Slice, Dice, Pivot) |
| 🎬 **Video Studio** | Generate real HD MP4 videos locally from text prompts (Ollama storyboard + motion graphics) or images (Ken Burns pan/zoom + audio muxing) |
| ⚙️ **Turing Machine Lab** | Research-grade explorer for DTM, NTM (BFS Computation Tree), and Multi-Tape TMs with 4 synchronized views, cycle detection & O(n²) vs O(n) benchmarks |
| 🔬 **Automata Workbench** | Compiler & Automata suite: Regex → ε-NFA → DFA → Minimized DFA, Pushdown Automata (animated LIFO stack), CFG Parse Trees & FIRST/FOLLOW sets |
| **NC Neocortex** | Offline multimodal concept explainer with text, visual, narration, and HTML export |
| ⚛️ **Physics** | Physics problem solver and explainer module |
| 🎮 **Game Lab (RL)** | Train Q-Learning and DQN agents — watch them learn in real time |
| 🕹️ **Game Lab Engine (3D & 2D)** | Multi-genre 3D & 2D scene editor, 12 3D models + `.OBJ` import, 22 components, physics, AI & standalone HTML5 export |
| 🖥️ **Desktop AI OS** | Native FastAPI Desktop App (`desktop_app.py`) with RTX GPU telemetry, 24-core Numba/PyTorch compute & offline sync |
| 🕸️ **NN Visualiser** | Interactive neural network architecture & layer visualiser |
| 🖥️ **System Dashboard** | Real-time CPU, RAM, and runtime system monitor |
| 🛠️ **Tool System** | AI-powered local tool execution and file generation |
| 🐙 **GitHub** | Repository inspection and GitHub workflow tools |
| 📂 **AI File Assistant** | Summarize, analyze, test, and audit local files |

---

## Architecture

```
CHANDU_CORE/
├── lab_app.py              # Main Streamlit entry point + automatic OLAP access tracker
├── start_chandu_lab.bat    # Windows double-click startup launcher
├── install_chandu.bat      # First-system Windows setup launcher
├── install_chandu.py       # Interactive setup & model cache warmup script
├── splash.py               # Gold hero splash screen
├── style.py                # Global dark theme + components
├── neocortex_page.py       # Offline concept explainer: text + image + narration
├── game_lab_page.py        # RL Game Lab page
├── physics_page.py         # Physics module
│
├── config/
│   ├── models.py           # Ollama model map & floating assistant config
│   └── paths.py            # Shared dataset & runtime paths
│
├── pages/
│   ├── brain.py            # Hybrid AI chat page + Hero Banner + Whisper Voice Input
│   ├── builder.py          # Multi-Agent Debate Mode AI app builder page
│   ├── knowledge.py        # PDF RAG knowledge base page
│   ├── experiments.py      # ML experiment tracker + PDF report export
│   ├── dashboard.py        # Cognitive Intelligence Dashboard
│   ├── olap_warehouse.py   # Animated 3D OLAP Cube, Pivot Matrix & SQL Explorer
│   ├── video_studio.py     # 5-Phase Pro NLE Video Studio & AI Storyboard Editor
│   └── turing_lab.py       # 4-View Synchronized DTM, NTM & Multi-Tape Explorer
│
├── core/
│   ├── orchestrator.py     # Master AI router
│   ├── olap_warehouse.py   # ETL Pipeline, SQLite Star Schema Warehouse & OLAP Cube Engine
│   ├── video_engine.py     # HD MP4 Motion & Ken Burns renderer (PIL + FFmpeg)
│   ├── video_project.py    # NLE Multi-Clip Timeline, Trim/Speed, xfade & Color LUTs
│   ├── video_audio.py      # Offline TTS, Auto-Ducking, SRT & Karaoke ASS Captions
│   ├── video_fx.py         # Code/Chart clips, Overlays, Screen Recorder, PiP, GIF & Projects
│   ├── turing_engine.py    # Formal 7-Tuple DTM, NTM (BFS Tree), Multi-Tape & Trace Validator
│   ├── turing_presets.py   # Verified benchmark Turing Machines (Increment, Palindrome, 0^n1^n, NTM)
│   ├── pdf_report.py       # Zero-dependency PDF 1.4 experiment report generator
│   ├── voice_engine.py     # Local Whisper speech-to-text engine
│   ├── guidance_engine.py  # Proactive learning suggestions
│   ├── project_engine.py   # Active project + milestones
│   ├── analytics.py        # Interaction log analysis
│   ├── skill_map.py        # Skill diagnostics + mastery scoring
│   ├── agent_engine.py     # Multi-step AI agent runner
│   ├── escalation.py       # Response quality escalation
│   └── game_engine/
│       ├── envs/
│       │   ├── gridworld.py        # 5x5 RL environment
│       │   └── snake.py            # Snake environment
│       ├── agents/
│       │   ├── base_agent.py       # Agent interface
│       │   ├── q_learning.py       # Tabular Q-Learning
│       │   └── dqn_agent.py        # Deep Q-Network
│       ├── trainer.py              # Training loop
│       └── renderer.py             # Grid -> HTML renderer
│
├── tests/
│   └── test_chandu_core.py     # Automated unit tests (OLAP, PDF, Voice, Video NLE, Turing Lab)
│
├── chandu_lab/
│   └── experiment_tracker.py   # Log + compare ML experiments
│
├── ingestion/
│   └── pdf_ingest.py           # PDF -> vector store pipeline
│
├── data/
│   ├── logs/                   # Interaction & live feature access logs (JSON/JSONL)
│   ├── warehouse/              # SQLite Star Schema OLAP Data Warehouse (chandu_olap.db)
│   ├── memory_store/           # Chroma persistent memory store
│   ├── vector_store/           # Chroma RAG vector store
│   ├── models/                 # Saved Q-tables & DQN weights
│   └── results/                # Experiment results
│
└── datasets/                   # Uploaded PDFs
```

---

## Intelligence Scoring

The system tracks four cognitive scores updated after every session:

| Score | Measures |
|-------|----------|
| **CSI** (Cognitive Skill Index) | Overall learning momentum |
| **Depth Score** | How deep your questions go |
| **Balance Score** | Spread across code, theory, retrieval |
| **Ownership Score** | Initiative vs guided learning ratio |

Your weakest skill is surfaced in the sidebar automatically.

---

## OLAP Data Warehouse & 3D Multidimensional Cube

Chandu AI Lab includes a full **Online Analytical Processing (OLAP)** pipeline that tracks every feature visit, dwell duration, and memory/data layer footprint in real time:

```
Data Sources (feature_access.jsonl, interactions.json, tool_log.json, ai_file_log.json)
  -> ETL Process (Extract -> Transform -> Idempotent Load)
  -> SQLite Star Schema Data Warehouse (data/warehouse/chandu_olap.db)
       • fact_feature_access (access_count, memory_kb, duration_sec, payload_size, success_flag)
       • dim_time            (year -> quarter -> month -> day -> hour)
       • dim_feature         (feature_category -> feature_name, access_source)
       • dim_memory          (memory_tier -> memory_layer: Vector Store, Chroma Memory, File & Tool Data, etc.)
       • dim_action          (action_type, model_or_engine, status)
  -> Interactive 3D OLAP Cube Engine & Star Schema SQL Explorer
```

**Animated 3D OLAP Operations (60fps HTML5 3D Perspective Canvas):**
- **▲ Roll-up (Zoom Out):** Voxels physically converge and merge into higher-level summaries (`Feature -> Category`, `Month -> Quarter -> Year`, `Memory Layer -> Tier`).
- **▼ Drill-down (Zoom In):** Summary blocks physically split outward into finer child voxels (`Category -> Feature -> Action`, `Year -> Month -> Day`).
- **▭ Slice:** Pulls a single 2D dimension plane forward out of the 3D cube while dimming outer voxels.
- **◫ Dice:** Extracts a focused `2×2×2` multi-dimension sub-cube forward with live metrics.
- **↻ Pivot (Rotate):** Smoothly rotates the 3D cube 90° and swaps the `Feature × Memory × Time` axes with a synchronized 2D Pivot Table.
- **Live Process Telemetry:** Displays real-time `psutil` OS process stats (`PID`, `RAM MB`, `CPU %`, `Threads`) and disk footprint across `vector_store`, `memory_store`, `models`, `logs`, and `warehouse`.

---

## Game Lab — Q-Learning

Train a reinforcement learning agent on a configurable GridWorld:

- **Environment:** NxN grid with random walls, start at (0,0), goal at (N-1, N-1)
- **Agent:** Tabular Q-Learning with epsilon-greedy exploration
- **Rewards:** +10 goal · -0.1 per step · -1.0 timeout
- **Live replay:** Watch every captured episode animate in real time
- **Auto-logging:** Results auto-saved to Experiment Tracker

**Hyperparameters (all tunable from sidebar):**
- Episodes, Grid Size, Number of Walls
- Learning Rate (alpha), Discount Factor (gamma)
- Epsilon Decay, Capture Frequency

---

## Neocortex — Offline Concept Explainer

Neocortex turns one concept into a small learning packet for students in low-connectivity regions.

Phase 1 MVP includes:

- **Text explanation:** Ollama generates a clean 5-sentence explanation.
- **Image:** Built-in offline SVG preview by default, with optional Automatic1111 API image generation.
- **Narration:** Piper-compatible local audio generation when configured.
- **Export:** Offline HTML summary with embedded text, image, and audio.

Pipeline:

```
Concept input
-> Ollama structured JSON
-> explanation + image prompt + narration
-> built-in SVG or local Stable Diffusion image
-> optional Piper audio
-> Streamlit presentation + offline HTML export
```

The built-in SVG mode works immediately without internet or a GPU image server. For AI-generated illustrations, start Automatic1111 locally with API mode enabled and select **Automatic1111 API** inside the Neocortex sidebar.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| UI | Streamlit |
| LLMs | Ollama (local) — Mistral, LLaMA 3, DeepSeek, Qwen |
| Orchestration | LangChain + custom routing |
| OLAP & Data Warehouse | SQLite Star Schema, Pandas, psutil, 60fps HTML5 3D Canvas |
| Multimodal Learning | Neocortex: Ollama JSON, SVG fallback, Automatic1111 API, Piper TTS |
| Embeddings | PDF ingestion -> Chroma vector store |
| RL | Custom Q-Learning & DQN, NumPy |
| Styling | Custom dark theme (DM Sans, DM Mono) |
| Storage | SQLite Data Warehouse, ChromaDB, JSON/JSONL logs |

---

## Models Supported

```python
MODEL_MAP = {
      "deepseek-coder:6.7b":  "Apps & code generation",
      "mistral:latest":       "Fast general responses",
      "llama3:latest":        "Balanced reasoning",
      "qwen3:14b":            "Heavy tasks, long context",
}
```

All models run **100% locally** via Ollama — no API keys, no cloud, no data leaving your machine. Any available Ollama models can be used.

---

## Setup

### Prerequisites
- Python 3.10+
- [Ollama](https://ollama.ai) installed and running
- At least one model pulled: `ollama pull mistral`
- Optional for Neocortex images: Automatic1111 running with `--api`
- Optional for Neocortex audio: Piper installed with a local voice model

### Install

```bash
git clone https://github.com/chanduff444-dot/CHANDU_AI_LAB.git
cd CHANDU_AI_LAB
pip install -r requirements.txt
```

For a new Windows system, run the first-system setup before opening the app:

```bat
install_chandu.bat
```

Or run it directly with Python:

```bash
python install_chandu.py
```

The setup asks for local machine data and prepares Chandu for fast normal use:
- GitHub username and token, saved only to `.env`
- Ollama URL and recommended model pulls
- local runtime folders under `data/`
- Chroma collections for memory and uploaded PDFs
- sentence-transformer and emotion-model cache warmup
- optional ingestion of PDFs already placed in `datasets/`

If `requirements.txt` is missing, install core packages manually:

```bash
pip install streamlit langchain-ollama chromadb numpy pandas psutil
```

### Run

**Windows (Double-click Launcher):**
Double-click `start_chandu_lab.bat` in the project folder — it automatically activates your virtual environment (if present), launches Streamlit on port `8501`, and opens Chandu AI Lab in your browser.

**Or run from terminal:**
```bash
streamlit run lab_app.py
```

Open `http://localhost:8501` — the gold splash screen loads on first visit.

### Pull Models

```bash
ollama pull mistral              # Fast, general purpose
ollama pull llama3               # Balanced
ollama pull deepseek-coder:6.7b  # Code generation
ollama pull qwen3:14b            # Powerful, large context
```

### Optional Neocortex Engines

For AI image generation:

```bash
webui-user.bat --api
```

Then choose **Automatic1111 API** in the Neocortex sidebar and keep the default URL:

```text
http://127.0.0.1:7860
```

For audio narration, install Piper and enter the Piper executable plus voice model path in the Neocortex sidebar. If Piper is not configured, Neocortex still generates the explanation and visual packet.

---

## Key Components

### Brain — Hybrid Routing

The Brain page auto-detects your intent:

```
Code keywords detected?  ->  deepseek-coder (code mode)
Has context in memory?   ->  RAG retrieval
General question?        ->  orchestrator -> mistral/llama3
```

Enable **Creator Mode** for full technical detail in every response.

### Builder — Agent Loop

1. Describe what you want to build
2. Agent generates code -> evaluates it -> improves it (up to N steps)
3. HTML apps render live in an iframe
4. Download the final output

### Neocortex — Concept Learning Packet

1. Enter a concept, such as `how data transfer from cpu to gpu work`
2. Select an Ollama model and language
3. Generate the packet
4. View the explanation, concept visual, narration script, and JSON
5. Export an offline HTML summary

### Experiment Tracker

Log any ML run:
```python
log_experiment(
      name="BERT-base",
      model="bert-base-uncased",
      dataset="IMDB",
      accuracy=0.9234,
      loss=0.1876,
      notes="lr=2e-5, epochs=3"
)
```

Compare accuracy/loss curves, see best performers, run AI analysis on your results.

---

## Roadmap

### Completed
- [x] Modularized `pages/`, `config/`, and `core/` architecture
- [x] OLAP Star Schema Data Warehouse & live ETL pipeline
- [x] Interactive 3D animated OLAP Cube (Roll-up, Drill-down, Slice, Dice, Pivot)
- [x] Windows double-click startup launcher (`start_chandu_lab.bat`)
- [x] Onboarding flow for first-time users (`setup_wizard.py` + `install_chandu.bat`)
- [x] Phase 2 Game Lab: Snake + Deep Q-Network (DQN) (`snake.py`, `dqn_agent.py`, `game_lab_page.py`)
- [x] Neocortex Phase 1: Text explanation
- [x] Neocortex Phase 1: Static concept visual
- [x] Neocortex Phase 1: Offline HTML export
- [x] Neocortex Phase 1: Piper/Kokoro audio presets (`neocortex_page.py`)
- [x] Neocortex Phase 2: Multi-language support (English, Tamil, Hindi, Telugu, Kannada, Malayalam)
- [x] Neocortex Phase 2: Whisper local voice input (`core/voice_engine.py` + `neocortex_page.py`)
- [x] Neocortex Phase 3: Explainer video generation (Animated 16:9 Canvas Studio + `.webm` recorder)
- [x] Hero banner on Brain empty state (`pages/brain.py`)
- [x] Gold progress bar branding consistency (`style.py`)
- [x] Export experiment results as PDF report (`core/pdf_report.py` + `pages/experiments.py`)
- [x] Multi-agent builder debate mode — Architect vs Critic → Judge (`pages/builder.py`)
- [x] Voice input integration across Brain & Neocortex (`st.audio_input` + local Whisper)
- [x] Video Studio Phase 1: Non-Linear Video Editor (NLE) — Multi-Clip Timeline, Trim/Speed/Reverse, FFmpeg `xfade` Transitions, Color Grading LUTs & Music Mix (`core/video_project.py` + `pages/video_studio.py`)
- [x] Video Studio Phase 2: Offline AI Voiceover (Windows SAPI / Piper / Kokoro), Multi-Track Audio Auto-Ducking (`sidechaincompress`) & Auto-Captions / Whisper SRT Burn-in (`core/video_audio.py`)
- [x] Video Studio Phase 3: Procedural Animated Code-Typing & Growing Bar Chart Clips, Local AI B-Roll (A1111), Logo Watermarks & Lower-Thirds (`core/video_fx.py`)
- [x] Video Studio Phase 4: Save/Reload Projects (`.ckvid.json`), NVIDIA `h264_nvenc` Detection & Palette-Optimized Animated GIF Export (`core/video_fx.py`)
- [x] Video Studio Phase 5: Built-in Windows Screen Recorder (`gdigrab`), Word-by-Word Gold Karaoke `.ASS` Captions, Picture-in-Picture / Split-Screen & ComfyUI Connector (`core/video_audio.py` + `core/video_fx.py`)
- [x] Turing Machine Lab: Formal 7-Tuple DTM, NTM (BFS Computation Tree) & Multi-Tape Explorer with 4 Synchronized Views, Cycle Detection, Trace Validator & Complexity Benchmark (`core/turing_engine.py`, `core/turing_presets.py`, `pages/turing_lab.py`)
- [x] Compiler & Automata Workbench: Regex → ε-NFA → DFA → Minimized DFA, Pushdown Automata (Animated Stack), CFG Parse Trees & FIRST/FOLLOW Sets (`core/automata_engine.py`, `pages/automata_workbench.py`)
- [x] AI Operations Hub: Hardware-Adaptive Parallel DAG Orchestrator, Auto-Discovered Multi-Model Ollama Fan-Out, Live Mission Control, SVG Worker Gantt Timeline & Persistent SQLite History (`core/ops_hub.py`, `pages/ops_hub.py`)
- [x] AWSMD-Inspired Atmospheric Dark UI Redesign: Editorial Bento Home Launchpad, Grouped OS Sidebar Dock, Capsule Controls & Glass Cards (`style.py`, `pages/home.py`, `lab_app.py`)
- [x] Automated unit test suite (`tests/test_chandu_core.py`)

---

## Rating

```
Overall:       9.3 / 10  █████████░
Design:        9.3 / 10  █████████░
Features:      9.5 / 10  ██████████
Innovation:    9.6 / 10  ██████████

Verdict: Complete local Personal AI OS — OLAP 3D Cube, Multi-Agent Debate,
         Whisper Voice Input, Explainer Video Studio, RL Game Lab & PDF Reports.
```

---

## Built By

**Chandu** — Personal AI Operating System  
*Intelligence · Redefined*

---

<div align="center">
   <sub>Running fully local · No cloud · No API keys · Your data stays yours</sub>
</div>
