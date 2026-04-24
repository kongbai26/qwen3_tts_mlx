#!/bin/bash

# Qwen3 TTS Server 停止脚本

# 通过端口查找进程
PID=$(lsof -ti:8000 2>/dev/null)

if [ -z "$PID" ]; then
    echo "ℹ️  服务器未运行"
    exit 0
fi

# 停止进程
echo "🛑 正在停止服务器 (PID: $PID)..."

# 先尝试正常停止
kill $PID 2>/dev/null

# 等待进程结束
sleep 2

# 检查是否还在运行
if lsof -ti:8000 > /dev/null 2>&1; then
    echo "⚠️  正常停止失败，强制停止..."
    kill -9 $PID 2>/dev/null
    sleep 1
fi

# 最终检查
if lsof -ti:8000 > /dev/null 2>&1; then
    echo "❌ 停止失败，请手动终止进程: kill -9 $PID"
    exit 1
else
    echo "✅ 服务器已停止"
fi
