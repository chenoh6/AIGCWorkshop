"""AIGC Prompt Web System — FastAPI 入口"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from models import engine, Base
from routers import modules, templates, workbench, import_data, gallery, tags, assets, prompt_analysis, references, character_cards, generator

# 建表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AIGC Prompt System", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded files
upload_dir = Path(__file__).parent / "data" / "uploads"
upload_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")

assets_dir = Path(__file__).parent / "data" / "assets"
assets_dir.mkdir(parents=True, exist_ok=True)
app.mount("/old-assets", StaticFiles(directory=str(assets_dir)), name="old-assets")

app.include_router(modules.router)
app.include_router(templates.router)
app.include_router(workbench.router)
app.include_router(import_data.router)
app.include_router(gallery.router)
app.include_router(tags.router)
app.include_router(assets.router)
app.include_router(prompt_analysis.router)
app.include_router(references.router)
app.include_router(character_cards.router)
app.include_router(generator.router)

# v2.0: Serve genre-based storage hierarchy
ai_assets_dir = Path(__file__).parent / "data" / "ai_assets"
ai_assets_dir.mkdir(parents=True, exist_ok=True)
app.mount("/ai_assets", StaticFiles(directory=str(ai_assets_dir)), name="ai_assets")


@app.get("/api/health")
def health():
    return {"status": "ok"}

