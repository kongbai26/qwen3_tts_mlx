# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-03-31

### Refactored
- 将单体 `main.py`（1073 行）拆分为模块化结构：
  - `config.py` — 配置加载与 mtime 缓存
  - `models.py` — TTS/ASR 模型缓存
  - `routes/tts.py` — 语音合成路由
  - `routes/voice_clone.py` — 声音克隆路由
  - `routes/asr.py` — 语音识别路由
  - `routes/files.py` — 文件列表与下载路由
  - `routes/admin.py` — 模型管理、配置、健康检查路由
  - `utils/files.py` — 文件操作工具函数
- 提取前端共享 CSS/JS 为 `static/css/common.css` 和 `static/js/common.js`
- `AVAILABLE_MODELS` 三处重复定义统一为后端 `/v1/models/available` 端点
- 文件列表 4 段重复代码合并为 `list_directory_files()`
- 删除 `find_model_path()`（遍历 `/Users` 目录的无用代码）
- 移除 `global CONFIG, MODELS, SPEAKERS` 散乱的全局状态管理
- 添加 `.gitignore`，忽略缓存、日志、输出、模型等文件

### Optimized
- TTS/ASR 模型缓存：首次加载后常驻内存，避免每次请求重新加载权重
- 配置文件 mtime 缓存：`load_config()` 仅在文件变更时重新读取
- 模型路径查找逻辑简化：提取 `_extract_path()` 和 `_find_model_by_type()`
- 模型缓存失效机制：配置更新/删除后自动清空模型缓存

### Fixed
- **声音克隆致命 bug**：原代码调用了 `qwen3.Model` 的 `prepare_zeroprompt`/`prepare_input_ids`/`parse_output` 方法，但实际加载的 `qwen3_tts.Model` 不存在这些方法。重写为使用 `generate_audio(ref_audio=..., ref_text=...)` + Base 模型 ICL 路径
- **语言代码无效 bug**：前端传 `zh`/`en`/`ja` 等缩写，但模型期望 `chinese`/`english`/`japanese` 等完整英文单词，导致语言选择完全不生效。已全部修正
- **音色描述错误**：Eric 标注为"英文"实为四川方言，Dylan 标注为"英文"实为北京方言
- **speed 参数无效**：验证确认 `qwen3_tts.Model.generate()` 接收 speed 但未传递给下游方法，前端已加"当前模型暂不支持"提示

### Changed
- 声音克隆参考音频和参考文本改为可选（不传则使用 Base 模型默认声音生成）
- 语言下拉框新增 `auto`（自动检测）、北京方言、四川方言选项
- 默认语言从 `zh` 改为 `auto`
- 默认 max_tokens 从 4096 改为 2048

### Security
- 修复 CORS 配置：`allow_origins` 从 `["*"]` 改为仅允许 localhost，防止恶意网页通过浏览器调用本地 API（CSRF 攻击）
- 修复文件下载路径穿越漏洞：添加 `.resolve()` + 路径前缀校验
- 修复模型路径注入：`/v1/config/update` 验证路径必须是真实存在的目录
- 错误信息脱敏：500 响应不再返回包含本地路径的异常详情
- 文本参数长度限制：text 最长 10000 字符，instruct 最长 500
- 上传文件大小限制：voice_clone 50MB，ASR 100MB
- 启动时自动清理超过 7 天的旧输出文件

### Added
- `GET /v1/models/available` — 可下载模型列表端点（单一数据源）
- ASR 临时目录清理（finally 块中 shutil.rmtree）
- `.gitignore` 文件，忽略 `__pycache__`、`.pytest_cache`、`.DS_Store`、日志、输出、模型等
- `.gitkeep` 保留空目录结构（output/input）
- 模型下载错误中文提示（模型不存在、网络失败、ID格式错误、缺少依赖）
- `utils/files.py` 新增 `find_generated_audio()` 提取重复的音频文件查找逻辑

### Improved
- 音频文件查找逻辑统一为 `find_generated_audio()`，tts.py 和 voice_clone.py 不再各写一份
- 路径穿越检查从字符串 `startswith` 改为更安全的 `Path.relative_to()`
- ASR 临时文件名用 uuid 替代 timestamp，避免并发冲突
- `cleanup_temp_dir` 移入 finally 块，确保异常时也能清理
- `start.sh` 中 `python` 改为 `python3`
- 所有路由的 `except Exception` 前统一加 `except HTTPException: raise`，确保 400 错误不被吞成 500
- 前端所有 `fetch` 调用统一添加 `response.ok` 检查
- 前端 `data.installed`、`model.features` 添加 null 保护
- 修复前端 `addEventListener` + `onclick` 重复绑定导致下载请求发两次的 bug
- 模型下载路径自动拼接模型名子目录（`ensureModelDir`），防止文件散落
- 自定义下载模型名优先取用户填写的名称，其次从ID取最后一段


## [0.1.0] - 2026-03-26

### Added
- 基于 Apple MLX 、MLX_Audio框架的本地语音服务
- 语音合成 (TTS) 功能，支持预定义说话者和情感控制
- 声音克隆 (Voice Clone) 功能，支持上传参考音频
- 语音识别 (ASR) 功能，支持多语言转录
- Web 界面，支持语音预览、下载、生成状态显示
- OpenAI 兼容 API
- 模型管理功能，支持在线下载和配置模型
- 交互式模型下载脚本
- 启动/停止/重启管理脚本
- 日志系统，支持日志轮转
- 配置文件支持动态更新

### API Endpoints
- `GET /health` - 健康检查
- `GET /v1/models` - 列出可用模型
- `GET /v1/speakers` - 列出可用说话者
- `POST /v1/audio/custom-voice` - 语音合成
- `POST /v1/audio/voice-clone` - 声音克隆
- `POST /v1/audio/transcriptions` - 语音转文字
- `GET /v1/models/status` - 获取模型状态
- `POST /v1/models/download` - 下载模型
- `POST /v1/config/update` - 更新配置
- `POST /v1/config/delete` - 删除模型配置
- `GET /v1/files/list` - 列出输出文件
- `GET /v1/files/download/{file_type}/{filename}` - 下载文件

### Supported Models
- Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit (推荐)
- Qwen3-TTS-12Hz-0.6B-Base-8bit
- Qwen3-TTS-12Hz-0.6B-Base-4bit
- Qwen3-ASR-0.6B-8bit (推荐)
- whisper-small-mlx-8bit
