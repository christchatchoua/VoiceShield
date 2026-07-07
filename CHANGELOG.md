# Changelog

## v1.1.0 — Bug-fix + feature pass

### Fixed (defects carried over from v1.0)
- **Broken archive structure.** v1.0 contained junk directories from unexpanded
  shell brace-expansion (`{src/`, duplicate empty `backend/app/...` tree) and
  duplicate config files. The project was rebuilt cleanly with explicit paths.
- **Backend would not start.** A SQLAlchemy model column was named `metadata`,
  which is reserved by the declarative base and raises on import. Renamed to
  `details` across all models.
- **Stubbed "core" features made real:**
  - WebSocket training telemetry (`/ws/training/{job_id}`) now streams live
    progress, accuracy, loss, flagged-sample count, throughput and ETA from an
    actual background training thread.
  - Emergency rollback / abort now function: checkpoints are versioned, an
    active pointer is tracked, abort signals the running job, and rollback
    re-activates a previous stable checkpoint.
  - Interactive scrubbable waveform **and** spectrogram restored (WaveSurfer.js).
  - Video and Text tabs now have working input UIs.

### Added
- **Real GPT-2 perplexity** for text detection (cross-entropy → perplexity),
  combined with burstiness and linguistic features. (Advisory, not a verdict.)
- **JWT-protected admin / MLOps console** with a login screen.
- **Model checkpoint registry** with per-version accuracy and one-click activate.
- **Audit log** viewer with modality filtering and **CSV export**.
- **Per-analysis JSON report** download.
- **UNCERTAIN** verdict band when confidence is too close to the decision boundary.
- Drag-and-drop uploads, ambient hero lighting, full light/dark theme.
- Image (ResNet-18) and Video (frame-level ResNet-18) **training scripts**.

### Honest status
- Audio / Image / Video produce reliable verdicts **only after you train them**
  on your datasets; until then Image/Video fall back to clearly-labelled
  baselines and the UI flags this.
- Async training runs in a background thread (fine for a single-instance
  deployment). For multi-worker/distributed training, move to Celery + Redis.
- None of this was executed in the authoring environment — Python is
  syntax-checked, but you are the first to run it. Expect to `pip install` /
  `npm install` and possibly adjust minor environment specifics.
