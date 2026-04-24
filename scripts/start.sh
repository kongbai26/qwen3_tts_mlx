#!/bin/bash

# Qwen3 TTS Server 启动脚本
# 从项目根目录运行此脚本

# 获取脚本所在目录的父目录（项目根目录）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# 检查是否已经在运行
if pgrep -f "python3.*src/main.py" > /dev/null; then
    echo "⚠️  服务器已在运行中"
    echo "   如需重启，请运行: ./scripts/restart.sh"
    exit 1
fi

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 Python，请先安装 Python 3.12+"
    exit 1
fi

# 检查依赖
echo "📦 检查依赖..."
python3 -c "import mlx_audio" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ 未找到 mlx-audio，请运行: pip install -r requirements.txt"
    exit 1
fi

# 启动服务器
echo "🚀 启动 Qwen3 TTS Server..."
echo "   地址: http://localhost:8000"
echo "   按 Ctrl+C 停止服务器"
echo ""

cd "$PROJECT_ROOT"
python3 src/main.py
