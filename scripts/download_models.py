#!/usr/bin/env python3
"""
模型下载脚本
用于下载 Qwen3 TTS 和 ASR 模型
"""

import os
import sys
import json
from pathlib import Path
from typing import Optional

# 检查并安装依赖
def check_dependencies():
    """检查并安装必要的依赖"""
    try:
        import modelscope
        print("✓ modelscope 已安装")
    except ImportError:
        print("正在安装 modelscope...")
        os.system(f"{sys.executable} -m pip install modelscope -q")
        print("✓ modelscope 安装完成")

# 模型列表
AVAILABLE_MODELS = {
    "tts": {
        "Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit": {
            "model_id": "mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit",
            "description": "高质量语音合成模型（推荐）",
            "size": "~1.5GB",
            "language": "多语言",
            "features": ["语音合成", "情感控制"]
        },
        "Qwen3-TTS-12Hz-0.6B-Base-8bit": {
            "model_id": "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-8bit",
            "description": "基础语音合成模型，支持声音克隆",
            "size": "~1.2GB",
            "language": "多语言",
            "features": ["语音合成", "声音克隆"]
        },
        "Qwen3-TTS-12Hz-0.6B-Base-4bit": {
            "model_id": "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit",
            "description": "轻量级语音合成模型",
            "size": "~800MB",
            "language": "多语言",
            "features": ["语音合成", "声音克隆"]
        }
    },
    "asr": {
        "Qwen3-ASR-0.6B-8bit": {
            "model_id": "mlx-community/Qwen3-ASR-0.6B-8bit",
            "description": "轻量级语音识别模型（推荐）",
            "size": "~600MB",
            "language": "多语言",
            "features": ["语音识别"]
        },
        "whisper-small-mlx-8bit": {
            "model_id": "mlx-community/whisper-small-mlx-8bit",
            "description": "Whisper语音识别模型",
            "size": "~500MB",
            "language": "多语言",
            "features": ["语音识别"]
        }
    }
}


def list_models():
    """列出所有可用模型"""
    print("\n" + "="*60)
    print("可用模型列表")
    print("="*60)
    
    print("\n【语音合成 (TTS) 模型】")
    for name, info in AVAILABLE_MODELS["tts"].items():
        print(f"\n  {name}")
        print(f"    描述: {info['description']}")
        print(f"    大小: {info['size']}")
        print(f"    语言: {info['language']}")
        print(f"    功能: {', '.join(info['features'])}")
    
    print("\n【语音识别 (ASR) 模型】")
    for name, info in AVAILABLE_MODELS["asr"].items():
        print(f"\n  {name}")
        print(f"    描述: {info['description']}")
        print(f"    大小: {info['size']}")
        print(f"    语言: {info['language']}")
        print(f"    功能: {', '.join(info['features'])}")


def download_model(model_name: str, local_dir: str) -> bool:
    """下载指定模型"""
    # 尝试不同的导入方式
    try:
        # 首先尝试直接导入
        from modelscope import snapshot_download
        # 验证是否真的是函数
        if not callable(snapshot_download):
            raise AttributeError("snapshot_download is not callable")
    except (ImportError, AttributeError, TypeError):
        try:
            # 备用导入方式 - 直接从模块导入函数
            from modelscope.hub.snapshot_download import snapshot_download
        except ImportError:
            print("错误: 无法导入 modelscope.snapshot_download，请确保已安装 modelscope>=1.10.0 库")
            return False
    
    # 查找模型信息
    model_info = None
    for category in AVAILABLE_MODELS.values():
        if model_name in category:
            model_info = category[model_name]
            break
    
    if not model_info:
        print(f"错误: 未找到模型 {model_name}")
        return False
    
    print(f"\n开始下载模型: {model_name}")
    print(f"模型ID: {model_info['model_id']}")
    print(f"保存路径: {local_dir}")
    print(f"预计大小: {model_info['size']}")
    print("\n下载中，请耐心等待...")
    
    try:
        snapshot_download(
            model_info['model_id'],
            local_dir=local_dir
        )
        print(f"\n✓ 模型下载成功: {local_dir}")
        return True
    except Exception as e:
        print(f"\n✗ 模型下载失败: {e}")
        return False


def interactive_download():
    """交互式下载"""
    print("\n" + "="*60)
    print("模型下载向导")
    print("="*60)
    
    # 选择模型类型
    print("\n请选择模型类型:")
    print("1. 语音合成 (TTS)")
    print("2. 语音识别 (ASR)")
    print("3. 查看所有模型")
    print("0. 退出")
    
    while True:
        choice = input("\n请输入选择 (0-3): ").strip()
        
        if choice == "0":
            print("退出程序")
            return
        elif choice == "3":
            list_models()
            continue
        elif choice in ["1", "2"]:
            break
        else:
            print("无效选择，请重新输入")
    
    # 选择具体模型
    category = "tts" if choice == "1" else "asr"
    models = list(AVAILABLE_MODELS[category].keys())
    
    print(f"\n可用的{('语音合成' if category == 'tts' else '语音识别')}模型:")
    for i, name in enumerate(models, 1):
        info = AVAILABLE_MODELS[category][name]
        print(f"{i}. {name} - {info['description']}")
    
    while True:
        model_choice = input(f"\n请选择模型 (1-{len(models)}): ").strip()
        try:
            model_idx = int(model_choice) - 1
            if 0 <= model_idx < len(models):
                model_name = models[model_idx]
                break
            else:
                print("无效选择，请重新输入")
        except ValueError:
            print("请输入数字")
    
    # 选择保存路径
    print("\n请选择模型保存路径:")
    print("1. 默认路径 (~/models/)")
    print("2. 自定义路径")
    
    while True:
        path_choice = input("\n请输入选择 (1-2): ").strip()
        
        if path_choice == "1":
            default_dir = os.path.expanduser("~/models/mlx-community")
            local_dir = os.path.join(default_dir, model_name)
            break
        elif path_choice == "2":
            custom_path = input("请输入自定义路径: ").strip()
            if custom_path:
                local_dir = os.path.expanduser(custom_path)
                local_dir = os.path.join(local_dir, model_name)
                break
            else:
                print("路径不能为空")
        else:
            print("无效选择，请重新输入")
    
    # 确认下载
    print(f"\n准备下载:")
    print(f"  模型: {model_name}")
    print(f"  保存路径: {local_dir}")
    
    confirm = input("\n确认下载? (y/n): ").strip().lower()
    if confirm == "y":
        download_model(model_name, local_dir)
    else:
        print("取消下载")


def main():
    """主函数"""
    print("="*60)
    print("Qwen3 TTS 模型下载工具")
    print("="*60)
    
    # 检查依赖
    check_dependencies()
    
    # 交互式下载
    interactive_download()


if __name__ == "__main__":
    main()