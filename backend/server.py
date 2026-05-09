"""
Sz's Wallpaper App — Backend
Serves images from disk, returns listing with metadata.
"""
from pathlib import Path
from datetime import datetime
import mimetypes

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Sz's Wallpaper App")

# Allow any origin for dev / local use
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

IMAGES_DIR = Path(__file__).resolve().parent.parent / "images"
SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample-images"

# Priority: images/ first, sample-images/ as fallback
def all_image_dirs():
    dirs = []
    if IMAGES_DIR.exists():
        dirs.append(IMAGES_DIR)
    if SAMPLE_DIR.exists():
        dirs.append(SAMPLE_DIR)
    return dirs

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".heic"}


def scan_images():
    """Scan all image dirs and return deduplicated filename list."""
    seen = set()
    files = []
    for d in all_image_dirs():
        for f in sorted(d.iterdir()):
            if f.suffix.lower() in SUPPORTED_EXTENSIONS and f.name not in seen:
                seen.add(f.name)
                files.append(f)
    return files


@app.get("/api/images")
def list_images():
    """Returns list of available wallpaper images with metadata."""
    items = []
    for f in scan_images():
        stat = f.stat()
        items.append({
            "id": f.stem,
            "filename": f.name,
            "title": f.stem.replace("-", " ").replace("_", " ").title(),
            "size_bytes": stat.st_size,
            "added": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "url": f"/api/images/{f.name}",
            "thumb_url": f"/api/images/{f.name}?thumb=400",
        })
    return {"images": items, "count": len(items)}


@app.get("/api/images/{filename}")
def serve_image(filename: str, thumb: int = 0):
    """Serve original image or thumbnail."""
    for d in all_image_dirs():
        filepath = d / filename
        if filepath.exists() and filepath.suffix.lower() in SUPPORTED_EXTENSIONS:
            if thumb:
                # For thumbnails, we just serve the original — the browser
                # will scale via CSS. Proper resizing would need Pillow.
                return FileResponse(filepath)
            return FileResponse(filepath)

    raise HTTPException(status_code=404, detail=f"Image '{filename}' not found")


# Serve frontend
frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
