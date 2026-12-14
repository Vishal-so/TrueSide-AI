"""Conservative fusion for media-authenticity signals."""
WEIGHTS = {"frequency": 0.35, "forensic": 0.50, "metadata": 0.15}
UNCERTAIN_BAND = (0.35, 0.65)

def _confidence(score: float, agreement: float = 1.0) -> float:
    distance = abs(score - 0.5) * 2.0
    return round(50.0 + 50.0 * min(1.0, distance) * max(0.0, min(1.0, agreement)), 1)

def fuse(frequency_result: dict, forensic_result: dict, metadata_result: dict) -> dict:
    f = float(frequency_result.get("score", 0.5))
    r = float(forensic_result.get("score", 0.5))
    m = float(metadata_result.get("score", 0.5))
    hybrid = max(0.0, min(1.0, WEIGHTS["frequency"]*f + WEIGHTS["forensic"]*r + WEIGHTS["metadata"]*m))
    ai_votes = sum(s > 0.68 for s in (f, r)) + (1 if m > 0.80 else 0)
    natural_capture = float(forensic_result.get("features", {}).get("natural_capture_score", 0.0))
    real_votes = sum(s < 0.32 for s in (f, r)) + (1 if m < 0.25 else 0)
    spread = max(f, r, m) - min(f, r, m)
    agreement = max(0.35, 1.0 - min(spread, 1.0))
    if ai_votes >= 2 and hybrid >= 0.58:
        label = "AI_GENERATED"
    elif r >= 0.74 and f >= 0.45 and hybrid >= 0.55:
        label = "AI_GENERATED"
    elif real_votes >= 1 and hybrid <= 0.42 and natural_capture >= 0.45 and f < 0.60:
        label = "REAL"
    else:
        label = "UNCERTAIN"
    confidence = min(95.0, _confidence(hybrid, agreement))
    evidence = frequency_result.get("flags", []) + forensic_result.get("flags", []) + metadata_result.get("flags", [])
    if label == "UNCERTAIN":
        evidence.append("Independent signals do not agree strongly enough for a definitive verdict")
    return {"label": label, "hybrid_score": round(hybrid, 4), "ai_probability": round(hybrid, 4),
            "real_probability": round(1-hybrid, 4), "confidence_percent": confidence,
            "component_scores": {"frequency": round(f,4), "forensic": round(r,4), "metadata": round(m,4)},
            "weights": WEIGHTS, "evidence": evidence,
            "limitations": "Forensic heuristic estimate; not a universal proof of origin."}

def apply_url_signal(fused_result: dict, url_signal: dict) -> dict:
    if not url_signal.get("flags"):
        return fused_result
    updated = dict(fused_result)
    updated.update({"label":"AI_GENERATED", "hybrid_score":0.95, "ai_probability":0.95,
                    "real_probability":0.05, "confidence_percent":95.0,
                    "evidence":url_signal["flags"] + fused_result.get("evidence", []),
                    "provenance_signal":True})
    return updated
