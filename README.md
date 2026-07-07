# VoiceShield Enterprise

A full-stack, multimodal **deepfake / synthetic-media detection** platform.

- **Backend:** FastAPI (Python) — concurrent multimodal inference, background
  training with live WebSocket telemetry, JWT-protected admin console, SQLite
  audit log.
- **Frontend:** React + TypeScript + Tailwind CSS + Framer Motion, built to the
  UI/UX Playbook (8-pt spacing, soft shadow system, thin light borders,
  glassmorphism, status-colour conventions, full light/dark theme).
- **Modalities:** Audio · Image · Video · Text.

> **Read this first — honest status.** This is a working, well-structured
> codebase, not a turnkey trained product. The text detector works out of the
> box (real GPT-2 perplexity). Audio, image and video give reliable verdicts
> **only after you train them** on your datasets; until then image/video fall
> back to clearly-labelled baselines. The code was authored without a runtime
> here, so it is **syntax-checked but not executed** — you are the first to boot
> it. See `CHANGELOG.md` for exactly what changed from v1.0.

---

## Project layout

```
voiceshield-enterprise/
├── backend/
│   ├── app.py                 # FastAPI app: analysis, auth, admin, WebSocket, CSV export
│   ├── config.py              # Settings (.env-driven)
│   ├── database.py            # SQLAlchemy engine/session
│   ├── models.py              # AuditLog, TrainingJob, ModelCheckpoint  (no reserved names)
│   ├── schemas.py             # Pydantic request/response models
│   ├── auth.py                # JWT admin authentication
│   ├── checkpoints.py         # Versioning + rollback registry
│   ├── training_manager.py    # Background training threads + live state + abort
│   ├── requirements.txt
│   ├── .env.example
│   ├── run_backend.sh
│   ├── data/                  # <- put unzipped datasets here ({modality}/{real,fake})
│   └── ml/
│       ├── audio/{features,model,train}.py   # MFCC + RandomForest
│       ├── image/{model,train}.py            # ResNet-18 (FFT baseline fallback)
│       ├── video/{model,train}.py            # frame sampling + ResNet-18
│       └── text/{model,train}.py             # GPT-2 perplexity + burstiness
└── frontend/
    ├── src/
    │   ├── App.tsx
    │   ├── api/client.ts
    │   ├── context/ThemeContext.tsx
    │   ├── components/  (ConfidenceGauge, UploadZone, AudioWaveform, ResultCard, AuditTable)
    │   └── pages/       (Analyze, AdminConsole, Login)
    ├── package.json, vite.config.ts, tailwind.config.js, tsconfig.json
    └── run_frontend.sh
```

---

## Prerequisites

- Python **3.10+**
- Node.js **18+**
- ~2–3 GB disk for the PyTorch + transformers wheels (first `pip install`
  downloads them; the GPT-2 weights download on first text analysis)

---

## 1. Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                # then edit ADMIN_PASSWORD / SECRET_KEY
```

Run it:

```bash
./run_backend.sh
# or: python -m uvicorn app:app --reload --port 8000
```

- API root: `http://localhost:8000`
- Interactive docs (Swagger): `http://localhost:8000/docs`

## 2. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. If your backend is not on `localhost:8000`, set
`VITE_API_BASE` (e.g. create `frontend/.env` with
`VITE_API_BASE=http://your-host:8000`).

---

## 3. Datasets

Unzip your Kaggle archives into `backend/data/` using this layout:

```
backend/data/
├── audio/
│   ├── real/   # authentic speech  (In The Wild "real", ASVspoof bonafide)  .wav/.mp3/.flac
│   └── fake/   # spoofed/synthetic (ASVspoof PA spoof, In The Wild "fake")
├── image/
│   ├── real/   # real photos        (DeepFake-and-Real-Images "real", DFD real)
│   └── fake/   # generated images   (… "fake")
└── video/
    ├── real/   # real clips          (DeepFake Videos "real")
    └── fake/   # deepfake clips       (… "fake")
```

Your archives — **ASVspoof 2021 PA**, **In The Wild** (audio); **DeepFake and
Real Images**, **DFD** (image); **DeepFake Videos** (video) — map directly onto
this real/fake split. Useful additions if you want more coverage later:
FakeAVCeleb (audio+video), Celeb-DF v2 (video), 140k Real vs Fake Faces (image).

---

## 4. Training (creates the model checkpoints)

**Option A — from the Admin console (recommended):** open the app → **Admin** →
sign in (default `admin` / `voiceshield`) → pick a modality → **Start**. Watch
live progress, accuracy/loss curves, flagged-sample count and ETA stream in over
WebSocket. **Abort** stops the run; corrupted/short files are counted as
"flagged" and skipped.

**Option B — from the CLI:**

```bash
cd backend
python -m ml.audio.train      # RandomForest on MFCC features
python -m ml.image.train      # fine-tunes ResNet-18
python -m ml.video.train      # extracts frames, fine-tunes ResNet-18
```

Each successful run saves a **versioned checkpoint** and marks it active. The
text detector needs no training.

---

## 5. Rollback / fail-safe

In **Admin → Checkpoints & rollback** you can:
- **Activate** any previous checkpoint version, or
- **Roll back to last stable** in one click (e.g. after a bad training run).

The active checkpoint is what inference uses; detectors hot-reload when it
changes.

---

## API reference (summary)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/v1/analyze/audio` | – | Analyze an audio file |
| POST | `/api/v1/analyze/image` | – | Analyze an image |
| POST | `/api/v1/analyze/video` | – | Analyze a video |
| POST | `/api/v1/analyze/text`  | – | Analyze text (JSON `{ "text": "…" }`) |
| GET  | `/api/v1/audit/logs`    | – | Query the audit log (filters: modality, result) |
| GET  | `/api/v1/audit/export`  | – | Download the audit log as CSV |
| POST | `/api/v1/auth/login`    | – | Get an admin JWT |
| POST | `/api/v1/admin/training/start` | admin | Start a training job |
| POST | `/api/v1/admin/training/abort/{job_id}` | admin | Abort a running job |
| GET  | `/api/v1/admin/checkpoints` | admin | List model checkpoints |
| POST | `/api/v1/admin/rollback` | admin | Activate a previous checkpoint |
| GET  | `/api/v1/admin/system/stats` | admin | Dashboard counters |
| WS   | `/ws/training/{job_id}` | – | Live training telemetry stream |

---

## How the detectors work

- **Audio** — MFCC + spectral + chroma + ZCR statistics → RandomForest. Upgrade
  path: wav2vec2 embeddings + classifier head.
- **Image** — ResNet-18 fine-tuned on real/fake folders. Untrained fallback: an
  FFT high-frequency-energy heuristic (illustrative only; the UI says so).
- **Video** — samples frames (optionally face regions) and scores each with the
  trained CNN, aggregating across the clip; sharpness/consistency baseline when
  untrained. Upgrade path: MediaPipe face crops + a temporal model.
- **Text** — real GPT-2 perplexity (machine text is typically more predictable →
  lower perplexity) blended with sentence-length burstiness. Treat as
  **advisory** — modern LLM text is genuinely hard to detect this way.

A verdict is returned as **AUTHENTIC / DEEPFAKE / UNCERTAIN**; "UNCERTAIN"
appears when the score sits too near the decision boundary.

---

## Known limitations

1. Image/video are untrained until you run training; baselines are not reliable.
2. Text perplexity detection is inherently weak on state-of-the-art generators.
3. Background-thread training suits a single instance. For scale, move to
   Celery + Redis and persist `TrainingJob` rows.
4. Demo auth uses configured credentials, not a hashed user table — add one
   (passlib is already a dependency) before any real deployment, and serve
   behind TLS.
5. Not executed in the authoring environment; Python is syntax-checked only.

## Production hardening checklist

- [ ] wav2vec2 / AASIST for audio; EfficientNet or a ViT for image; temporal
      model + MediaPipe for video; a fine-tuned classifier for text
- [ ] Celery + Redis for async/distributed training; persist job + metrics
- [ ] Real user table with hashed passwords + role management
- [ ] Postgres instead of SQLite for multi-instance
- [ ] Request validation, rate limiting, structured logging, tests, CI/CD
