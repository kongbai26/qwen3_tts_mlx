"""ASR 语音识别路由"""

import logging
import os
import shutil
import tempfile
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from mlx_audio.stt.generate import generate_transcription

from src.config import get_asr_model_path, INPUT_WAV_DIR, OUTPUT_TEXT_DIR
from src.models import get_cached_asr_model

logger = logging.getLogger("qwen3_tts")
router = APIRouter()


@router.post("/v1/audio/transcriptions")
async def transcriptions(
    file: UploadFile = File(...),
    model: str = Form("Qwen3-ASR-0.6B"),
    language: str = Form(""),
    prompt: str = Form(""),
    response_format: str = Form("json"),
    temperature: float = Form(0.0),
):
    """语音转文字"""
    logger.info(f"ASR请求: model={model}, file={file.filename}, language={language or '自动检测'}")

    audio_path = None
    asr_temp_dir = None
    try:
        # 保存上传的音频（用 uuid 避免并发同名）
        uid = uuid.uuid4().hex[:8]
        audio_path = INPUT_WAV_DIR / f"asr_{uid}_{file.filename}"

        content = await file.read()
        if len(content) > 100 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="音频文件过大，最大支持 100MB")
        with open(audio_path, "wb") as f:
            f.write(content)

        # 获取模型路径
        model_path = get_asr_model_path(model)
        if not model_path:
            raise HTTPException(status_code=400, detail="未找到可用的ASR模型，请先配置模型")

        logger.info(f"使用模型: {model_path}")

        # 判断是否为 whisper 模型
        is_whisper = "whisper" in model.lower() or "whisper" in model_path.lower()
        text = ""

        if is_whisper:
            import mlx_whisper
            result = mlx_whisper.transcribe(
                str(audio_path),
                path_or_hf_repo=model_path,
                temperature=max(0.0, temperature),
                language=language or None,
            )
            text = result.get("text", "")
        else:
            asr_model = get_cached_asr_model(model_path)
            asr_temp_dir = os.path.join(tempfile.gettempdir(), f"asr_{uid}")

            transcription = generate_transcription(
                model=asr_model,
                audio=str(audio_path),
                output_path=asr_temp_dir,
                verbose=False,
            )

            if hasattr(transcription, 'text'):
                text = transcription.text
            elif hasattr(transcription, 'strings'):
                text = transcription.strings()[0] if transcription.strings() else ""
            else:
                text = str(transcription)

        text = text or ""
        logger.info(f"转录完成: {len(text)} 字符")

        # 保存文本到输出目录
        output_filename = f"asr_{uid}.txt"
        output_filepath = OUTPUT_TEXT_DIR / output_filename
        with open(output_filepath, "w", encoding="utf-8") as f:
            f.write(text)

        return JSONResponse(content={
            "status": "success",
            "text": text,
            "filename": output_filename,
            "filepath": f"/output/out_text/{output_filename}",
            "download_url": f"/v1/files/download/out_text/{output_filename}"
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"ASR转录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="语音转录失败，请查看服务器日志")
    finally:
        if audio_path and audio_path.exists():
            os.remove(audio_path)
        if asr_temp_dir and os.path.isdir(asr_temp_dir):
            shutil.rmtree(asr_temp_dir, ignore_errors=True)
