"""Primary image detector using Mirage-Photo-Classifier."""
import time, io
import numpy as np
import cv2
from PIL import Image
from . import frequency, forensic, metadata, model_detector

def analyze_image_bytes(image_bytes: bytes) -> dict:
    start = time.time()
    pil_image = Image.open(io.BytesIO(image_bytes))
    pil_image_rgb = pil_image.convert("RGB")
    model_result = model_detector.predict(pil_image_rgb)
    metadata_result = metadata.analyze(pil_image)
    np_image = np.array(pil_image_rgb)
    bgr_image = cv2.cvtColor(np_image, cv2.COLOR_RGB2BGR)
    frequency_result = frequency.analyze(bgr_image)
    forensic_result = forensic.analyze(bgr_image)
    evidence = []
    if model_result["label"] == "AI_GENERATED":
        evidence.append("Mirage model classified the image as Fake/AI-generated")
    else:
        evidence.append("Mirage model classified the image as Real")
    evidence.extend(metadata_result.get("flags", []))
    evidence.extend(frequency_result.get("flags", [])[:2])
    evidence.extend(forensic_result.get("flags", [])[:2])
    result = {**model_result, "evidence": evidence,
              "limitations": "Model-based authenticity classification; not proof of provenance. Compression, editing and unseen generators can cause errors."}
    return {"media_type": "image", "result": result,
            "details": {"model_analysis": model_result, "frequency_analysis": frequency_result,
                        "forensic_analysis": forensic_result, "metadata_analysis": metadata_result},
            "processing_time_sec": round(time.time()-start, 2),
            "image_size": {"width": pil_image.width, "height": pil_image.height}}
