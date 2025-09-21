# backend/app/main.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from backend.app.services import misuse, database, serpapi, gemini, monitoring
from backend.models.response import DetectionResponse
import os, uuid, shutil

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="ProtectAI Backend")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.post("/analyze-image/", response_model=DetectionResponse)
async def analyze_image(file: UploadFile = File(...), uploader_id: str = None, image_name: str = None):
    if not file:
        raise HTTPException(status_code=400, detail="file required")

    # save file
    if image_name:
        filename = image_name
    else:
        filename = f"{uuid.uuid4().hex}_{file.filename}"
    path = os.path.join(UPLOAD_DIR, filename)
    with open(path, "wb") as f:
        f.write(await file.read())

    # 1) basic fingerprint
    import hashlib
    with open(path, "rb") as fh:
        raw = fh.read()
        fingerprint = hashlib.sha256(raw).hexdigest()

    # 2) perform reverse image search (if you want to use public url, you'd upload image to storage first)
    serp = None
    try:
        # If your serpapi expects a publicly accessible image_url, you'd upload the image somewhere first.
        serp = serpapi.reverse_image_search("https://example.com/path/to/" + filename)
    except Exception:
        serp = {"error": "serpapi unavailable"}

    # 3) run gemini or other analysis
    try:
        analysis = gemini.analyze_image_file(path)
    except Exception:
        analysis = {"warning": "analysis failed"}

    # 4) calculate misuse
    misuse_score = misuse.calculate_misuse_score({**(analysis or {}), "serp": serp})

    summary = analysis.get("summary") if isinstance(analysis, dict) else "No summary"

    # 5) store summary in DB
    try:
        database.insert_fingerprint(filename, fingerprint)
    except Exception:
        pass

    return {
        "image_name": filename,
        "fingerprint": fingerprint,
        "serp_results": serp,
        "misuse_score": float(misuse_score or 0.0),
        "summary": summary
    }

@app.post("/user-verify")
async def user_verify(payload: dict):
    image_name = payload.get("image_name")
    if not image_name:
        raise HTTPException(status_code=400, detail="image_name required")
    # Implement actual verification logic (email/push/whatever)
    return {"image_name": image_name, "verified": True, "notes": "placeholder"}

@app.post("/auto-takedown")
async def auto_takedown(payload: dict):
    image_name = payload.get("image_name")
    action = payload.get("action", "remove")
    if not image_name:
        raise HTTPException(status_code=400, detail="image_name required")
    result = {"image_name": image_name, "action": action, "status": "not_implemented"}
    if action == "remove":
        candidate = os.path.join(UPLOAD_DIR, image_name)
        try:
            if os.path.exists(candidate):
                os.remove(candidate)
                result["status"] = "removed"
            else:
                result["status"] = "file_not_found"
        except Exception as e:
            result["status"] = f"error: {e}"
    return result
