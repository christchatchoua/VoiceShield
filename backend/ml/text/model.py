"""Text AI-detection using REAL GPT-2 perplexity + burstiness + linguistics.

Perplexity is a genuine signal (machine text tends to be more predictable under
GPT-2 -> lower perplexity), but it is unreliable on modern LLMs. Treat the
output as ADVISORY, not a verdict.
"""
import time
import re
import math
import numpy as np

_tokenizer = None
_model = None
_torch = None


def _lazy_load():
    global _tokenizer, _model, _torch
    if _model is not None:
        return True
    try:
        import torch
        from transformers import GPT2LMHeadModel, GPT2TokenizerFast
        _torch = torch
        _tokenizer = GPT2TokenizerFast.from_pretrained("gpt2")
        _model = GPT2LMHeadModel.from_pretrained("gpt2")
        _model.eval()
        return True
    except Exception as e:
        print(f"[text.model] GPT-2 unavailable, using linguistics only: {e}")
        return False


def _perplexity(text: str):
    if not _lazy_load():
        return None
    try:
        enc = _tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        input_ids = enc["input_ids"]
        if input_ids.shape[1] < 2:
            return None
        with _torch.no_grad():
            out = _model(input_ids, labels=input_ids)
        return float(_torch.exp(out.loss))
    except Exception as e:
        print(f"[text.model] perplexity failed: {e}")
        return None


def _linguistics(text: str) -> dict:
    sents = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    words = text.split()
    if not words:
        return {}
    s_lens = [len(s.split()) for s in sents] or [len(words)]
    uniq_ratio = len(set(w.lower() for w in words)) / len(words)
    return {
        "word_count": len(words),
        "sentence_count": len(sents),
        "avg_sentence_length": round(float(np.mean(s_lens)), 2),
        "sentence_length_std": round(float(np.std(s_lens)), 2),
        "type_token_ratio": round(uniq_ratio, 3),
        "punctuation_rate": round(len(re.findall(r"[,;:\-—]", text)) / len(words), 3),
    }


def get_detector():
    return TextDetector()


class TextDetector:
    model_version = "text-gpt2-perplexity-1.1"

    def predict(self, text: str) -> dict:
        start = time.time()
        ling = _linguistics(text)
        ppl = _perplexity(text)

        # Burstiness: coefficient of variation of sentence length.
        mean_s = ling.get("avg_sentence_length", 0) or 1
        burstiness = round(ling.get("sentence_length_std", 0) / mean_s, 3)

        # Map perplexity to an "AI likelihood". Human text typically has higher
        # perplexity under GPT-2. These bounds are heuristic and configurable.
        if ppl is not None:
            # ppl ~< 25 -> very predictable (AI-like); ppl ~> 90 -> human-like
            ai_from_ppl = float(np.clip((90.0 - ppl) / 65.0, 0.0, 1.0))
        else:
            ai_from_ppl = None

        # Low burstiness also reads as machine-like.
        ai_from_burst = float(np.clip((0.6 - burstiness) / 0.6, 0.0, 1.0))

        if ai_from_ppl is not None:
            ai_likelihood = 0.7 * ai_from_ppl + 0.3 * ai_from_burst
        else:
            ai_likelihood = ai_from_burst  # degraded mode

        ai_likelihood = float(np.clip(ai_likelihood, 0.0, 1.0))
        margin = abs(ai_likelihood - 0.5) * 2
        if margin < 0.15:
            result = "UNCERTAIN"
        else:
            result = "DEEPFAKE" if ai_likelihood >= 0.5 else "AUTHENTIC"
        confidence = ai_likelihood if result == "DEEPFAKE" else 1 - ai_likelihood

        return {
            "result": result,
            "confidence": round(float(confidence), 4),
            "perplexity": round(ppl, 2) if ppl is not None else -1.0,
            "burstiness": burstiness,
            "linguistic_features": ling,
            "model_version": self.model_version,
            "processing_time_ms": round((time.time() - start) * 1000, 2),
        }
