# Contributing to qwen3-tts-mlx

感谢您对本项目的关注！欢迎任何形式的贡献。

## 如何贡献

### 提交 Issue

1. 在提交 Issue 前，请先搜索是否已有类似问题
2. 使用清晰的标题描述问题
3. 提供详细的复现步骤
4. 包含系统信息（macOS 版本、Python 版本等）
5. 如有错误信息，请提供完整的日志

### 提交 Pull Request

1. Fork 本仓库
2. 创建您的特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交您的更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

### 代码规范

- 使用 Python 3.12+
- 遵循 PEP 8 规范
- 使用 `ruff` 进行代码检查
- 为函数添加类型提示和 docstring

### 测试

- 运行测试：`pytest case/`
- 确保所有测试通过
- 新功能需要添加相应的测试

### Commit 规范

使用以下格式的 commit message：

```
<type>: <description>

[optional body]

[optional footer]
```

类型：
- `feat`: 新功能
- `fix`: 修复 bug
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 重构
- `test`: 测试相关
- `chore`: 构建/工具相关

## 开发环境设置

```bash
# 克隆仓库
git clone https://github.com/your-username/qwen3-tts-mlx.git
cd qwen3-tts-mlx

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # macOS/Linux

# 安装依赖
pip install -r requirements.txt
pip install -e ".[dev]"  # 安装开发依赖

# 运行测试
pytest case/

# 代码检查
ruff check .
```

## 许可证

贡献的代码将遵循本项目的 MIT 许可证。
