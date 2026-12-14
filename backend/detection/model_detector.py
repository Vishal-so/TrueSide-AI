"""Mirage-Photo-Classifier integration (SigLIP2)."""
import os, threading
from typing import Dict, Any
BASE_MODEL_NAME = os.getenv("TRUESIGHT_MODEL", "prithivMLmods/Mirage-Photo-Classifier")
MODEL_NAME = os.getenv("TRUESIDE_MODEL_PATH", BASE_MODEL_NAME)
_model = None
_processor = None
_load_error = None
_lock = threading.Lock()

def _load():
    global _model, _processor, _load_error
    if _model is not None or _load_error is not None: return
    with _lock:
        if _model is not None or _load_error is not None: return
        try:
            import torch
            from transformers import AutoImageProcessor, AutoModelForImageClassification
            _processor = AutoImageProcessor.from_pretrained(MODEL_NAME)
            _model = AutoModelForImageClassification.from_pretrained(MODEL_NAME)
            device = "cuda" if torch.cuda.is_available() else "cpu"
            _model.to(device); _model.eval(); _model._truesight_device = device
        except Exception as exc:
            _load_error = str(exc)

def available() -> bool:
    _load()
    return _model is not None

def status() -> Dict[str, Any]:
    _load()
    if _model is None:
        return {"loaded":False, "model":MODEL_NAME, "error":_load_error,
                "fine_tuned_checkpoint":bool(os.getenv("TRUESIDE_MODEL_PATH"))}
    return {"loaded":True, "model":MODEL_NAME, "device":getattr(_model,"_truesight_device","cpu"),
            "fine_tuned_checkpoint":bool(os.getenv("TRUESIDE_MODEL_PATH"))}

def predict(image) -> Dict[str, Any]:
    _load()
    if _model is None: raise RuntimeError(f"Mirage model unavailable: {_load_error}")
    import torch
    image = image.convert("RGB")
    inputs = _processor(images=image, return_tensors="pt")
    device = getattr(_model, "_truesight_device", "cpu")
    inputs = {k:v.to(device) for k,v in inputs.items()}
    with torch.no_grad():
        logits = _model(**inputs).logits
        probs = torch.softmax(logits, dim=-1)[0].detach().cpu().tolist()
    id2label = getattr(_model.config, "id2label", {}) or {}
    real_idx, fake_idx = 0, 1
    labels = {int(k):str(v) for k,v in id2label.items()} if id2label else {}
    for idx,label in labels.items():
        low = label.lower()
        if "real" in low: real_idx = idx
        if any(x in low for x in ("fake","ai","generated")): fake_idx = idx
    real, fake = float(probs[real_idx]), float(probs[fake_idx])
    label = "AI_GENERATED" if fake >= real else "REAL"
    confidence = fake if fake >= real else real
    return {"label":label, "ai_probability":round(fake,4), "real_probability":round(real,4),
            "confidence_percent":round(confidence*100,1), "model":MODEL_NAME,
            "model_prediction":labels.get(fake_idx if fake>=real else real_idx, "Fake" if fake>=real else "Real"),
            "raw_scores":{labels.get(i,str(i)):round(float(p),4) for i,p in enumerate(probs)}}
