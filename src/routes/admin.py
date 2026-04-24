"""管理路由：健康检查、模型状态、下载、配置管理、系统工具"""

import copy
import logging
import os
import subprocess
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from src.config import (
    PROJECT_ROOT, load_config, save_config, get_full_path,
)
from src.models import AVAILABLE_MODELS, invalidate_model_cache

logger = logging.getLogger("qwen3_tts")
router = APIRouter()


# ── 健康检查 ──────────────────────────────────────────────

@router.get("/health")
async def health_check():
    """健康检查"""
    logger.info("健康检查请求")
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


# ── 模型列表与状态 ────────────────────────────────────────

@router.get("/v1/models")
async def list_models():
    """列出可用模型"""
    logger.info("获取模型列表")
    config = load_config()
    models = config.get("models", {})

    model_list = []
    for name, info in models.items():
        model_type = info.get("type", "CustomVoice") if isinstance(info, dict) else "CustomVoice"
        model_list.append({
            "id": name,
            "object": "model",
            "created": int(datetime.now().timestamp()),
            "owned_by": "mlx-community",
            "type": model_type,
        })
    return {"object": "list", "data": model_list}


@router.get("/v1/speakers")
async def list_speakers():
    """列出可用说话者"""
    logger.info("获取说话者列表")
    config = load_config()
    return {"speakers": config.get("speakers", [])}


@router.get("/v1/models/status")
async def get_models_status():
    """获取模型状态"""
    logger.info("获取模型状态")
    try:
        config = load_config()
        models = config.get("models", {})

        installed = []
        installed_names = []

        for name, model_info in models.items():
            if isinstance(model_info, dict):
                path = model_info.get("path", "")
                description = model_info.get("description", "模型")
                model_type = model_info.get("type", "CustomVoice")
            else:
                path = model_info
                description = "模型"
                model_type = "CustomVoice"

            if not path or path.strip() == "":
                continue
            installed.append({
                "name": name,
                "path": path,
                "description": description,
                "type": model_type,
            })
            installed_names.append(name)

        total_count = sum(
            1 for info in models.values()
            if (isinstance(info, dict) and info.get("path", "").strip())
            or (isinstance(info, str) and info.strip())
        )

        return JSONResponse(
            content={
                "installed": installed,
                "installed_count": len(installed),
                "total_count": total_count,
                "available": installed_names,
            },
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取模型状态失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务器日志")


@router.get("/v1/models/available")
async def list_available_models():
    """列出所有可下载的模型（单一数据源）"""
    return AVAILABLE_MODELS


# ── 模型下载 ──────────────────────────────────────────────

@router.post("/v1/models/download")
async def download_model(request: dict):
    """下载模型"""
    logger.info(f"下载模型请求: {request}")
    try:
        model_name = request.get("model_name")
        model_id = request.get("model_id")
        local_dir = request.get("local_dir")

        if not model_name or not model_id or not local_dir:
            raise HTTPException(status_code=400, detail="缺少必要参数")

        local_dir = get_full_path(local_dir)
        os.makedirs(local_dir, exist_ok=True)

        try:
            from modelscope import snapshot_download
            if not callable(snapshot_download):
                raise AttributeError()
        except (ImportError, AttributeError, TypeError):
            try:
                from modelscope.hub.snapshot_download import snapshot_download
            except ImportError:
                raise ImportError("无法导入 modelscope.snapshot_download，请确保已安装 modelscope>=1.10.0 库")

        snapshot_download(model_id, local_dir=local_dir)
        logger.info(f"模型下载成功: {local_dir}")

        return JSONResponse(content={
            "status": "success",
            "message": f"模型 {model_name} 下载成功",
            "path": local_dir,
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"模型下载失败: {e}", exc_info=True)
        # 给用户更明确的错误提示
        err_msg = str(e).lower()
        if "not found" in err_msg or "404" in err_msg or "does not exist" in err_msg:
            detail = f"模型 '{model_id}' 不存在，请检查模型ID是否正确"
        elif "connection" in err_msg or "timeout" in err_msg or "network" in err_msg or "ssl" in err_msg:
            detail = "网络连接失败，请检查网络后重试"
        elif "import" in err_msg or "modelscope" in err_msg:
            detail = "请先安装 modelscope: pip install modelscope>=1.10.0"
        elif "invalid repo_id" in err_msg:
            detail = "模型ID格式错误，正确格式为: 命名空间/模型名（如 mlx-community/Qwen3-TTS-xxx）"
        else:
            detail = f"下载失败: {e}"
        raise HTTPException(status_code=500, detail=detail)


# ── 配置更新 ──────────────────────────────────────────────

@router.post("/v1/config/update")
async def update_config(request: dict):
    """更新配置文件"""
    logger.info(f"更新配置请求: {request}")
    try:
        config = copy.deepcopy(load_config())

        model_name = request.get("model_name")
        model_path = request.get("model_path")
        model_type = request.get("model_type")
        description = request.get("description", "")

        if model_name and model_path and model_type:
            if "models" not in config:
                config["models"] = {}

            abs_path = get_full_path(model_path)
            if not os.path.isdir(abs_path):
                return JSONResponse(
                    status_code=400,
                    content={"detail": f"路径 '{abs_path}' 不存在或不是目录"}
                )
            logger.info(f"模型名称: {model_name}, 原始路径: {model_path}, 绝对路径: {abs_path}")

            old_name = request.get("old_name", "")

            # 编辑模式：名称已改
            if old_name and old_name != model_name:
                if model_name in config["models"]:
                    return JSONResponse(
                        status_code=400,
                        content={"detail": f"模型名称 '{model_name}' 已被使用"}
                    )
                if old_name in config["models"]:
                    del config["models"][old_name]
            # 编辑模式：名称未改
            elif old_name and old_name == model_name:
                for name, info in config["models"].items():
                    if name != model_name and isinstance(info, dict):
                        if info.get("path", "") == abs_path:
                            return JSONResponse(
                                status_code=400,
                                content={"detail": f"路径 '{abs_path}' 已被模型 '{name}' 使用"}
                            )
            else:
                # 添加模式
                if model_name not in config["models"]:
                    for name, info in config["models"].items():
                        if isinstance(info, dict) and info.get("path", "") == abs_path:
                            return JSONResponse(
                                status_code=400,
                                content={"detail": f"路径 '{abs_path}' 已被模型 '{name}' 使用"}
                            )

            config["models"][model_name] = {
                "path": abs_path,
                "description": description or f"{model_type}模型",
                "type": model_type,
            }

        # 目录配置（批量添加）
        _add_dir_model(config, request.get("tts_models_dir"), "CustomVoice",
                       "Qwen3-TTS-CustomVoice", "Qwen3 TTS CustomVoice 模型")
        _add_dir_model(config, request.get("vc_models_dir"), "Base",
                       "Qwen3-TTS-Base", "Qwen3 TTS Base 模型（用于声音克隆）")
        _add_dir_model(config, request.get("asr_models_dir"), "ASR",
                       "Qwen3-ASR", "Qwen3 ASR 模型")

        save_config(config)
        invalidate_model_cache()
        logger.info("配置更新成功")

        return JSONResponse(content={"status": "success", "message": "配置更新成功"})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"配置更新失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务器日志")


def _add_dir_model(config: dict, dir_path: str | None, model_type: str, default_name: str, description: str):
    """将目录路径配置为指定类型的模型（仅在该类型无模型时添加）"""
    if not dir_path or not dir_path.strip():
        return
    if "models" not in config:
        config["models"] = {}
    has_type = any(
        info.get("type") == model_type
        for info in config["models"].values()
        if isinstance(info, dict)
    )
    if not has_type:
        config["models"][default_name] = {
            "path": get_full_path(dir_path),
            "description": description,
            "type": model_type,
        }


@router.post("/v1/config/delete")
async def delete_model(request: dict):
    """删除模型配置"""
    model_name = request.get("model_name")
    logger.info(f"删除模型请求: {model_name}")

    if not model_name:
        raise HTTPException(status_code=400, detail="缺少model_name参数")

    try:
        config = copy.deepcopy(load_config())

        if "models" in config and model_name in config["models"]:
            del config["models"][model_name]
            save_config(config)
            invalidate_model_cache()
            logger.info(f"模型 {model_name} 删除成功")
            return JSONResponse(content={"status": "success", "message": f"模型 {model_name} 删除成功"})
        else:
            return JSONResponse(status_code=404, content={"detail": f"模型 {model_name} 不存在"})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除模型失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务器日志")


# ── 系统工具 ──────────────────────────────────────────────

@router.get("/v1/system/select-directory")
async def select_directory():
    """调用系统文件选择框选择目录"""
    logger.info("调用系统文件选择框")
    try:
        script = '''
        tell application "System Events"
            activate
            set folderPath to choose folder with prompt "选择模型目录"
            return POSIX path of folderPath
        end tell
        '''
        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True)

        # 让浏览器重新获取焦点
        focus_script = '''
        tell application "System Events"
            set frontmost of first process whose frontmost is true to true
        end tell
        '''
        subprocess.run(['osascript', '-e', focus_script], capture_output=True)

        if result.returncode == 0 and result.stdout.strip():
            folder_path = result.stdout.strip().rstrip('/')
            logger.info(f"选择的目录: {folder_path}")
            return JSONResponse(content={"status": "success", "path": folder_path})
        else:
            return JSONResponse(content={"status": "cancelled", "path": ""})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"选择目录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务器日志")
