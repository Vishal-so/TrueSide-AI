"""EXIF metadata signal. Missing metadata is neutral, not evidence of AI."""
from PIL import Image
from PIL.ExifTags import TAGS
KNOWN_AI_SOFTWARE_HINTS = ["midjourney", "dall-e", "dalle", "stable diffusion", "diffusion", "runway",
 "firefly", "leonardo.ai", "nightcafe", "playground ai", "ideogram", "flux", "comfyui", "automatic1111"]
CAMERA_TAGS = {"Make", "Model", "LensModel", "FocalLength", "ExposureTime", "FNumber", "ISOSpeedRatings"}

def analyze(pil_image: Image.Image) -> dict:
    exif_data = {}
    try:
        for tag_id, value in pil_image.getexif().items():
            exif_data[str(TAGS.get(tag_id, tag_id))] = str(value)
    except Exception:
        pass
    has_camera = any(k in exif_data for k in CAMERA_TAGS)
    software = " ".join(v.lower() for k,v in exif_data.items() if "software" in k.lower())
    ai_hit = next((h for h in KNOWN_AI_SOFTWARE_HINTS if h in software), None)
    if ai_hit:
        score, flags = 0.95, [f"Metadata references AI-generation software ('{ai_hit}')"]
    elif has_camera:
        score, flags = 0.12, ["Camera metadata present (supporting real-capture signal)"]
    elif exif_data:
        score, flags = 0.50, ["Metadata present but no camera/generator signature (neutral)"]
    else:
        score, flags = 0.50, ["No usable metadata (inconclusive; common after re-encoding)"]
    return {"score":score, "features":{"has_exif":bool(exif_data), "has_camera_signature":has_camera,
            "ai_software_hint":ai_hit, "exif_field_count":len(exif_data)}, "flags":flags}
