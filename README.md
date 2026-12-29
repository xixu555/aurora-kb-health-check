# aurora-kb-health-check

> **Zero-dependency, 100% read-only Python 3 health auditor that exposes exact SHA-256 duplicate files, disk hogs, and empty junk folders in seconds — without deleting a single file.**
>
> **零依赖只读硬盘/个人知识库体检脚本：1 秒揪出 SHA-256 精确重复大文件、体积杀手与空文件夹，绝不误删任何源文件。**

## Why / 解决什么痛点？

- 硬盘和网盘同步目录越积越大，同一份 PDF / 安装包 / 图纸存了 4 遍却不敢乱删？
- 装第三方清理工具怕误删工程文件、怕上传隐私目录？
- `kb_health_check.py` 纯 Python 3 标准库实现（**0 依赖、0 联网、100% 只读零删除**），先按文件体积快速预筛，再对同体积文件做 **SHA-256 精确指纹比对**，一键生成暗黑清爽 HTML 体检单，让你心里有数再动手！

## Quick Start / 3 秒上手

```bash
# Audit current folder -> outputs kb_health_report.html
python kb_health_check.py .

# Audit your knowledge base or engineering archive (check duplicates >= 500 KB)
python kb_health_check.py /path/to/your/folder -o health_report.html --min-kb 500
```

## Companion Tools & Full Suite / 配套开源与完整工具包

- 🗺️ **Companion Open-Source Tool (MIT)**: [aurora-file-tree-map](https://github.com/xixu555/aurora-file-tree-map) — Turn any messy folder into a searchable interactive HTML file map in 3 seconds.
- 🎮 **Live Playable Demo & Workshop**: [https://xixu555.github.io/](https://xixu555.github.io/)
- 🛒 **Full Pro Engineering & AI Kits**:
  - China (WeChat / Alipay): [极光智算工作室 · 爱发电](https://ifdian.net/a/aurora_studio)
  - Global (USD / Tax-Compliant MoR): [Aurora Engineering Studio · Creem](https://creem.io/stores/aurora-engineering-studio)

## License

MIT License — free for personal and commercial use.
