"""
TrueSide AI — Backend
FastAPI application exposing the media-authenticity detection engine.
Endpoints: POST /analyze/image, /analyze/video, /analyze/url; GET /health, /model-info
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
from detection import image_detector, video_detector, social_resolver, model_detector

APP_VERSION = "TrueSide-AI-v5-Mirage"
app = FastAPI(title="TrueSide AI", description="Hybrid AI/ML Media Authenticity Detection Platform")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
MAX_IMAGE_BYTES = 15 * 1024 * 1024
MAX_VIDEO_BYTES = 100 * 1024 * 1024
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
VIDEO_EXTS = (".mp4", ".mov", ".avi", ".mkv", ".webm")

class UrlRequest(BaseModel):
    url: str

@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION}

@app.get("/model-info")
def model_info():
    return {
        "name": "TrueSide AI", "version": APP_VERSION,
        "primary_model": model_detector.status(),
        "pipeline": ["Mirage-Photo-Classifier (SigLIP2) primary authenticity classifier",
                     "Metadata / frequency / forensic analysis as supporting evidence only",
                     "AI GENERATED / REAL / UNCERTAIN decision"],
        "video_pipeline": ["Uniform frame sampling", "Mirage per-frame inference", "Median + majority aggregation"],
        "notes": "The selected Mirage checkpoint determines the main image verdict; heuristic signals never overwrite its probabilities.",
        "training_workflow": "Optional CIFAKE fine-tuning and independent GenImage evaluation scripts are provided in the training/ folder.",
        "active_checkpoint": model_detector.status().get("model"),
    }

@app.post("/analyze/image")
async def analyze_image(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(IMAGE_EXTS):
        raise HTTPException(400, f"Unsupported image type. Allowed: {IMAGE_EXTS}")
    content = await file.read()
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Image too large (max 15MB)")
    try:
        result = image_detector.analyze_image_bytes(content)
    except Exception as e:
        raise HTTPException(422, f"Could not analyze image: {e}")
    result["filename"] = file.filename
    result["model_version"] = APP_VERSION
    return result

@app.post("/analyze/video")
async def analyze_video(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(VIDEO_EXTS):
        raise HTTPException(400, f"Unsupported video type. Allowed: {VIDEO_EXTS}")
    content = await file.read()
    if len(content) > MAX_VIDEO_BYTES:
        raise HTTPException(413, "Video too large (max 100MB)")
    try:
        result = video_detector.analyze_video_bytes(content, filename_hint=file.filename)
    except Exception as e:
        raise HTTPException(422, f"Could not analyze video: {e}")
    result["filename"] = file.filename
    result["model_version"] = APP_VERSION
    return result

@app.post("/analyze/url")
async def analyze_url(payload: UrlRequest):
    resolution = social_resolver.resolve_media(payload.url)
    if not resolution["accessible"]:
        return {"media_type": None, "accessible": False, "platform": resolution["platform"],
                "reason": resolution["reason"],
                "fallback": "Media could not be accessed automatically. Please upload the image/video directly."}
    try:
        media_bytes = social_resolver.download_media(resolution["media_url"])
    except Exception as e:
        return {"media_type": None, "accessible": False, "platform": resolution["platform"],
                "reason": social_resolver.describe_download_failure(e),
                "fallback": "Please upload the image/video directly instead."}
    if resolution["media_type"] == "video":
        result = video_detector.analyze_video_bytes(media_bytes)
    else:
        result = image_detector.analyze_image_bytes(media_bytes)
    result["platform"] = resolution["platform"]
    result["source_url"] = payload.url
    result["accessible"] = True
    result["model_version"] = APP_VERSION
    return result

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
