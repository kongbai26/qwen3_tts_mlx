#!/bin/bash

# Qwen3 TTS Server 重启脚本
# 从项目根目录运行此脚本

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "🔄 重启 Qwen3 TTS Server..."

# 先停止
"$SCRIPT_DIR/stop.sh"

# 等待一下
sleep 1

# 再启动
"$SCRIPT_DIR/start.sh"
