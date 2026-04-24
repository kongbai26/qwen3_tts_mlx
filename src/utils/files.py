"""文件列表和输出路径工具函数"""

import logging
import os
import shutil
import tempfile
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import JSONResponse

from src.config import OUTPUT_WAV_DIR

logger = logging.getLogger("qwen3_tts")


def get_output_path(audio_format: str) -> tuple[str, str]:
    """生成临时输出文件路径"""
    temp_dir = tempfile.gettempdir()
    file_id = str(uuid.uuid4())[:8]
    file_prefix = f"tts_{file_id}"
    output_path = os.path.join(temp_dir, file_prefix)
    return output_path, file_prefix


def list_directory_files(directory: Path, download_prefix: str) -> list[dict]:
    """列出目录中的文件及元信息"""
    if not directory.exists():
        return []
    files = []
    for file in directory.iterdir():
        if file.is_file() and not file.name.startswith("."):
            files.append({
                "filename": file.name,
                "size": file.stat().st_size,
                "modified": datetime.fromtimestamp(file.stat().st_mtime).isoformat(),
                "download_url": f"/v1/files/download/{download_prefix}/{file.name}"
            })
    return sorted(files, key=lambda x: x["modified"], reverse=True)


def save_audio_and_respond(
    audio_file: Path,
    prefix: str,
    label: str,
    audio_format: str,
) -> JSONResponse:
    """将生成的音频文件复制到输出目录并返回 JSON 响应"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"{prefix}_{label}_{timestamp}.{audio_format}"
    output_filepath = OUTPUT_WAV_DIR / output_filename
    shutil.copy2(audio_file, output_filepath)
    return JSONResponse(content={
        "status": "success",
        "filename": output_filename,
        "filepath": f"/output/out_wav/{output_filename}",
        "download_url": f"/v1/files/download/out_wav/{output_filename}"
    })


def find_generated_audio(output_path: str, audio_format: str) -> Path:
    """查找生成的音频文件，找不到则抛出 HTTPException"""
    output_dir = Path(output_path)
    if not output_dir.exists():
        logger.error(f"输出目录不存在: {output_path}")
        raise HTTPException(status_code=500, detail="音频生成失败")

    audio_files = list(output_dir.glob(f"*.{audio_format}"))
    if not audio_files:
        logger.error(f"未找到音频文件: {output_path}/*.{audio_format}")
        raise HTTPException(status_code=500, detail="未找到生成的音频文件")

    return audio_files[0]


def cleanup_temp_dir(output_path: str):
    """清理临时输出目录"""
    temp_dir = Path(output_path)
    if temp_dir.exists() and temp_dir.is_dir():
        shutil.rmtree(temp_dir, ignore_errors=True)
