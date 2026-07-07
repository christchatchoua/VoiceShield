"""Optional calibration for the text detector.

Perplexity-based detection has no weights to learn, but we can calibrate the
human/AI perplexity bounds from labelled .txt samples and persist them.
"""
import os
import json
from config import settings


def calibrate(human_dir="./data/text/human", ai_dir="./data/text/ai"):
    from ml.text.model import _perplexity
    bounds = {}
    for label, d in (("human", human_dir), ("ai", ai_dir)):
        vals = []
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.lower().endswith(".txt"):
                    txt = open(os.path.join(d, f), encoding="utf-8", errors="ignore").read()
                    p = _perplexity(txt)
                    if p is not None:
                        vals.append(p)
        bounds[label] = {"n": len(vals),
                         "mean": sum(vals) / len(vals) if vals else None}
    out = os.path.join(settings.models_dir, "text_calibration.json")
    json.dump(bounds, open(out, "w"), indent=2)
    return {"status": "completed", "bounds": bounds, "saved_to": out}


if __name__ == "__main__":
    print(calibrate())
