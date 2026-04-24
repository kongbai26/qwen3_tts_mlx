"""Qwen3 TTS Server — 基于 Apple MLX 框架的本地语音服务"""

import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中，以支持 python src/main.py 方式启动
_project_root = str(Path(__file__).parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.config import load_config, logger, cleanup_old_files
from src.routes import tts, voice_clone, asr, files, admin

app = FastAPI(
    title="Qwen3 TTS Server",
    description="基于 Apple MLX 框架的本地语音服务",
    version="0.2.0",
)

# CORS — 仅允许本地访问，防止恶意网页通过浏览器调用 localhost API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(tts.router)
app.include_router(voice_clone.router)
app.include_router(asr.router)
app.include_router(files.router)
app.include_router(admin.router)

# 静态文件（必须放在最后，因为挂载在 "/" 是 catch-all）
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")

if __name__ == "__main__":
    cleanup_old_files()
    config = load_config()
    # 从配置文件读取 host/port，读不到则用默认值
    # （中间的 {} 防止 "server" 键不存在时报错，没有host 就默认 0.0.0.0）
    host = config.get("server", {}).get("host", "127.0.0.1")
    port = config.get("server", {}).get("port", 8000)
    logger.info(f"启动服务器: {host}:{port}")
    uvicorn.run(app, host=host, port=port)
