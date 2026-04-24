"""模型加载与缓存"""

import logging

from mlx_audio.tts.utils import load_model as load_tts_model
from mlx_audio.stt.utils import load_model as load_stt_model

logger = logging.getLogger("qwen3_tts")

# ── 模型缓存 ──────────────────────────────────────────────

_tts_model_cache: dict[str, object] = {}
_asr_model_cache: dict[str, object] = {}


def get_cached_tts_model(model_path: str):
    """加载 TTS 模型（带缓存），首次加载后常驻内存"""
    if model_path not in _tts_model_cache:
        logger.info(f"加载 TTS 模型: {model_path}")
        _tts_model_cache[model_path] = load_tts_model(model_path)
    return _tts_model_cache[model_path]


def get_cached_asr_model(model_path: str):
    """加载 ASR 模型（带缓存），首次加载后常驻内存"""
    if model_path not in _asr_model_cache:
        logger.info(f"加载 ASR 模型: {model_path}")
        _asr_model_cache[model_path] = load_stt_model(model_path)
    return _asr_model_cache[model_path]


def invalidate_model_cache():
    """清空所有模型缓存（配置变更后调用）"""
    _tts_model_cache.clear()
    _asr_model_cache.clear()
    logger.info("已清空模型缓存")


# ── 可下载模型注册表（单一数据源）──────────────────────────

AVAILABLE_MODELS = {
    "tts": {
        "Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit": {
            "model_id": "mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit",
            "description": "高质量语音合成模型（推荐）",
            "size": "~1.5GB",
            "features": ["语音合成", "情感控制"],
            "type": "CustomVoice",
        },
        "Qwen3-TTS-12Hz-0.6B-Base-8bit": {
            "model_id": "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-8bit",
            "description": "基础语音合成模型，支持声音克隆",
            "size": "~1.2GB",
            "features": ["语音合成", "声音克隆"],
            "type": "Base",
        },
        "Qwen3-TTS-12Hz-0.6B-Base-4bit": {
            "model_id": "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit",
            "description": "轻量级语音合成模型",
            "size": "~800MB",
            "features": ["语音合成", "声音克隆"],
            "type": "Base",
        },
    },
    "asr": {
        "Qwen3-ASR-0.6B-8bit": {
            "model_id": "mlx-community/Qwen3-ASR-0.6B-8bit",
            "description": "轻量级语音识别模型（推荐）",
            "size": "~600MB",
            "features": ["语音识别"],
            "type": "ASR",
        },
        "whisper-small-mlx-8bit": {
            "model_id": "mlx-community/whisper-small-mlx-8bit",
            "description": "Whisper语音识别模型",
            "size": "~500MB",
            "features": ["语音识别"],
            "type": "ASR",
        },
    },
}
