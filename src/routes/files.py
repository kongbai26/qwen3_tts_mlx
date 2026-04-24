"""文件列表和下载路由"""

import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from src.config import OUTPUT_WAV_DIR, OUTPUT_TEXT_DIR, INPUT_WAV_DIR, INPUT_TEXT_DIR
from src.utils.files import list_directory_files

logger = logging.getLogger("qwen3_tts")
router = APIRouter()


@router.get("/v1/files/list")
async def list_files():
    """列出所有文件"""
    logger.info("获取文件列表")
    try:
        return JSONResponse(content={
            "out_wav_files": list_directory_files(OUTPUT_WAV_DIR, "out_wav"),
            "out_text_files": list_directory_files(OUTPUT_TEXT_DIR, "out_text"),
            "in_wav_files": list_directory_files(INPUT_WAV_DIR, "in_wav"),
            "in_text_files": list_directory_files(INPUT_TEXT_DIR, "in_text"),
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取文件列表失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务器日志")


_DIR_MAP = {
    "out_wav": OUTPUT_WAV_DIR,
    "out_text": OUTPUT_TEXT_DIR,
    "in_wav": INPUT_WAV_DIR,
    "in_text": INPUT_TEXT_DIR,
}


@router.get("/v1/files/download/{file_type}/{filename}")
async def download_file(file_type: str, filename: str):
    """下载文件"""
    logger.info(f"下载文件: {file_type}/{filename}")
    try:
        base_dir = _DIR_MAP.get(file_type)
        if base_dir is None:
            raise HTTPException(status_code=400, detail="无效的文件类型")

        file_path = (base_dir / filename).resolve()
        # 防止路径穿越（确认解析后的路径仍在 base_dir 内）
        try:
            file_path.relative_to(base_dir.resolve())
        except ValueError:
            raise HTTPException(status_code=400, detail="非法文件路径")
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="文件不存在")

        return FileResponse(
            path=str(file_path),
            filename=filename,
            media_type="application/octet-stream"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下载文件失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务器日志")
