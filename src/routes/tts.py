"""TTS 语音合成路由"""

import logging

from fastapi import APIRouter, Form, HTTPException

from mlx_audio.tts.generate import generate_audio

from src.config import get_tts_model_path
from src.models import get_cached_tts_model
from src.utils.files import (
    get_output_path, find_generated_audio, save_audio_and_respond, cleanup_temp_dir,
)

logger = logging.getLogger("qwen3_tts")
router = APIRouter()


@router.post("/v1/audio/custom-voice")
async def custom_voice(
    text: str = Form(..., max_length=10000),
    model: str = Form(""),
    speaker: str = Form("Vivian"),
    lang_code: str = Form("auto"),
    instruct: str = Form("", max_length=500),
    speed: float = Form(1.0),
    max_tokens: int = Form(2048),
    audio_format: str = Form("wav"),
):
    """使用预定义说话者生成语音"""
    logger.info(f"TTS请求: model={model}, speaker={speaker}, lang={lang_code}")
    logger.info(f"  text: {text[:50]}{'...' if len(text) > 50 else ''}")
    logger.info(f"  instruct: {instruct or '(无)'}, speed: {speed}, max_tokens: {max_tokens}")

    output_path = None
    try:
        output_path, file_prefix = get_output_path(audio_format)
        model_path = get_tts_model_path(model) if model else get_tts_model_path(model_type="CustomVoice")

        if not model_path:
            raise HTTPException(status_code=400, detail="未找到可用的TTS模型，请先配置模型")

        logger.info(f"使用模型: {model_path}")
        cached_model = get_cached_tts_model(model_path)

        generate_audio(
            model=cached_model,
            text=text,
            voice=speaker,
            instruct=instruct if instruct else None,
            speed=speed,
            max_tokens=max_tokens,
            lang_code=lang_code,
            output_path=output_path,
            file_prefix=file_prefix,
            audio_format=audio_format,
            join_audio=True,
        )

        audio_file = find_generated_audio(output_path, audio_format)
        response = save_audio_and_respond(audio_file, "tts", speaker, audio_format)
        logger.info("音频生成成功")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"TTS生成失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="语音生成失败，请查看服务器日志")
    finally:
        if output_path:
            cleanup_temp_dir(output_path)
