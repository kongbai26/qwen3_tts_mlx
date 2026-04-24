"""声音克隆路由 — 使用 Base 模型，支持有/无参考音频两种模式"""

import logging
import os
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from mlx_audio.tts.generate import generate_audio

from src.config import get_tts_model_path, INPUT_WAV_DIR
from src.models import get_cached_tts_model
from src.utils.files import (
    get_output_path, find_generated_audio, save_audio_and_respond, cleanup_temp_dir,
)

logger = logging.getLogger("qwen3_tts")
router = APIRouter()


@router.post("/v1/audio/voice-clone")
async def voice_clone(
    text: str = Form(..., max_length=10000),
    model: str = Form(""),
    ref_audio: Optional[UploadFile] = File(None),
    ref_text: str = Form("", max_length=5000),
    lang_code: str = Form("auto"),
    speed: float = Form(1.0),
    max_tokens: int = Form(2048),
    audio_format: str = Form("wav"),
):
    """使用 Base 模型生成语音

    - 传 ref_audio + ref_text：克隆参考音频的声音
    - 不传 ref_audio：使用模型默认声音生成
    """
    has_ref = ref_audio is not None and ref_audio.filename
    logger.info(f"声音克隆请求: model={model}, lang={lang_code}, has_ref={has_ref}")
    logger.info(f"  text: {text[:50]}{'...' if len(text) > 50 else ''}")

    ref_audio_path = None
    output_path = None
    try:
        gen_kwargs = {}
        if has_ref:
            # 保存参考音频（用 uuid 避免并发同名）
            uid = uuid.uuid4().hex[:8]
            ref_filename = f"ref_{uid}_{ref_audio.filename}"
            ref_audio_path = INPUT_WAV_DIR / ref_filename

            content = await ref_audio.read()
            if len(content) > 50 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="参考音频文件过大，最大支持 50MB")
            with open(ref_audio_path, "wb") as f:
                f.write(content)

            logger.info(f"  ref_audio: {ref_audio.filename}, ref_text: {ref_text[:50]}{'...' if len(ref_text) > 50 else ''}")
            gen_kwargs["ref_audio"] = str(ref_audio_path)
            if ref_text:
                gen_kwargs["ref_text"] = ref_text

        model_path = get_tts_model_path(model) if model else get_tts_model_path(model_type="Base")
        if not model_path:
            raise HTTPException(status_code=400, detail="未找到可用的Base模型，请先配置模型")

        logger.info(f"使用模型: {model_path}")
        cached_model = get_cached_tts_model(model_path)
        output_path, file_prefix = get_output_path(audio_format)

        generate_audio(
            model=cached_model,
            text=text,
            lang_code=lang_code,
            speed=speed,
            max_tokens=max_tokens,
            output_path=output_path,
            file_prefix=file_prefix,
            audio_format=audio_format,
            join_audio=True,
            **gen_kwargs,
        )

        audio_file = find_generated_audio(output_path, audio_format)
        label = "clone" if has_ref else "base"
        response = save_audio_and_respond(audio_file, label, "voice", audio_format)
        logger.info(f"{'声音克隆' if has_ref else 'Base生成'}成功")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"声音克隆失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="声音克隆失败，请查看服务器日志")
    finally:
        if ref_audio_path and ref_audio_path.exists():
            os.remove(ref_audio_path)
        if output_path:
            cleanup_temp_dir(output_path)
