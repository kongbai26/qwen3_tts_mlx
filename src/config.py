"""配置加载与缓存管理"""

import json
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 配置缓存
_config_cache: Optional[dict] = None
_config_mtime: float = 0


def load_config() -> dict:
    """加载配置文件（带 mtime 缓存）"""
    global _config_cache, _config_mtime
    config_path = PROJECT_ROOT / "config" / "config.json"
    try:
        current_mtime = config_path.stat().st_mtime
        if _config_cache is None or current_mtime > _config_mtime:
            with open(config_path, "r", encoding="utf-8") as f:
                _config_cache = json.load(f)
            _config_mtime = current_mtime
        return _config_cache
    except FileNotFoundError:
        logging.warning(f"配置文件不存在: {config_path}")
        return {}
    except json.JSONDecodeError as e:
        logging.error(f"配置文件 JSON 格式错误: {e}")
        return {}
    except Exception as e:
        logging.error(f"加载配置文件失败: {e}")
        return {}


def invalidate_config_cache():
    """强制刷新配置缓存（写入配置后调用）"""
    global _config_cache, _config_mtime
    _config_cache = None
    _config_mtime = 0


def save_config(config: dict):
    """保存配置文件并刷新缓存"""
    config_path = PROJECT_ROOT / "config" / "config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    invalidate_config_cache()


def get_full_path(path: str) -> str:
    """获取完整路径，展开用户目录并转换为绝对路径"""
    expanded = os.path.expanduser(path)
    return os.path.abspath(expanded)


def _extract_path(model_info) -> str:
    """从模型配置项中提取路径"""
    if isinstance(model_info, dict):
        return model_info.get("path", "")
    return model_info if isinstance(model_info, str) else ""


def _find_model_by_type(models: dict, target_type: str) -> str:
    """按类型查找第一个有路径的模型"""
    for info in models.values():
        if isinstance(info, dict) and info.get("type") == target_type and info.get("path"):
            return info["path"]
    return ""


def get_tts_model_path(model_name: Optional[str] = None, model_type: Optional[str] = None) -> str:
    """获取TTS模型路径

    查找优先级: 按名称 > 按类型 > 默认第一个 CustomVoice
    """
    models = load_config().get("models", {})

    if model_name and model_name in models:
        return _extract_path(models[model_name])

    return _find_model_by_type(models, model_type or "CustomVoice")


def get_asr_model_path(model_name: Optional[str] = None) -> str:
    """获取ASR模型路径"""
    models = load_config().get("models", {})

    if model_name and model_name in models:
        return _extract_path(models[model_name])

    return _find_model_by_type(models, "ASR")


# 输出/输入目录
OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_WAV_DIR = OUTPUT_DIR / "out_wav"
OUTPUT_TEXT_DIR = OUTPUT_DIR / "out_text"
INPUT_DIR = PROJECT_ROOT / "input"
INPUT_WAV_DIR = INPUT_DIR / "in_wav"
INPUT_TEXT_DIR = INPUT_DIR / "in_text"

# 确保目录存在
OUTPUT_WAV_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_TEXT_DIR.mkdir(parents=True, exist_ok=True)
INPUT_WAV_DIR.mkdir(parents=True, exist_ok=True)
INPUT_TEXT_DIR.mkdir(parents=True, exist_ok=True)


def cleanup_old_files(max_age_days: int = 7):
    """启动时清理超过 max_age_days 天的输出文件"""
    import time
    now = time.time()
    cutoff = now - max_age_days * 86400
    count = 0
    for directory in [OUTPUT_WAV_DIR, OUTPUT_TEXT_DIR]:
        if not directory.exists():
            continue
        for f in directory.iterdir():
            if f.is_file() and f.stat().st_mtime < cutoff:
                f.unlink()
                count += 1
    if count > 0:
        logging.info(f"已清理 {count} 个超过 {max_age_days} 天的旧文件")


def setup_logging() -> logging.Logger:
    """配置日志系统"""
    config = load_config()
    log_level = config.get("logging", {}).get("level", "INFO")
    app_log = config.get("logging", {}).get("app_log", "logs/app.log")
    error_log = config.get("logging", {}).get("error_log", "logs/error.log")

    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    app_handler = RotatingFileHandler(
        PROJECT_ROOT / app_log, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    app_handler.setLevel(logging.INFO)
    app_handler.setFormatter(formatter)

    error_handler = RotatingFileHandler(
        PROJECT_ROOT / error_log, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    root_logger.addHandler(app_handler)
    root_logger.addHandler(error_handler)
    root_logger.addHandler(console_handler)

    return logging.getLogger("qwen3_tts")


# 初始化日志
logger = setup_logging()
