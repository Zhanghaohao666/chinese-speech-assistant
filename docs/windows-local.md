# 本地三模型版 · v1.2.0

在电脑本机转写。程序含运行库，支持 SenseVoice、Qwen 和 FireRed 三选一。首次使用时只需准备一个引擎的模型。需要直接离线使用时，可选[内置模型的声序版](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/tag/offline-2026.10.12)。

## Windows 10 / 11 x64 下载

请把下面 **2 个分卷和 2 个合并脚本** 放入同一个空文件夹，保留原名。分卷合计约 2.94 GB。合并和解压建议预留 13 GB 空间，另留模型及任务空间。建议电脑内存至少 16 GB。

- [chinese-speech-assistant-v1.2.0-windows-x64-no-models.zip.001](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/v1.2.0/chinese-speech-assistant-v1.2.0-windows-x64-no-models.zip.001)
- [chinese-speech-assistant-v1.2.0-windows-x64-no-models.zip.002](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/v1.2.0/chinese-speech-assistant-v1.2.0-windows-x64-no-models.zip.002)
- [merge-package.cmd](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/v1.2.0/merge-package.cmd)
- [merge-package.ps1](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/v1.2.0/merge-package.ps1)

1. 双击 `merge-package.cmd`。脚本逐卷校验 SHA-256 并生成 `chinese-speech-assistant-v1.2.0-windows-x64-no-models.zip`。看到 `SUCCESS` 后再解压。也可将全部分卷放在一起，用 7-Zip 打开 `.001` 直接解压。
2. 完整解压到可写短目录，例如 `D:\ASR2`。Windows 报 `0x80010135` 时换短目录重解。保留 runtime、src、models 等配套目录。
3. 在解压出的文件夹内双击 **wwh专属语音助手.exe**。普通用户无需安装 Python。GitHub 的 [Source code](https://github.com/Zhanghaohao666/chinese-speech-assistant/tree/v1.2.0) 供开发使用，源码压缩包不含运行环境。

## 首次使用

在 **模型管理** 选择一个引擎，用浏览器下载并解压模型。点击 **选择本地目录**，选择直接含权重的目录，然后点击 **检查缓存**。可先打开程序目录的 **模型下载指南.html**。

| 选项 | 准备内容 |
|---|---|
| 轻量快转 | SenseVoiceSmall INT8，约 239 MB。选择含 `model.int8.onnx` 和 `tokens.txt` 的目录，使用 CPU。 |
| 高质量 A | Qwen3-ASR-1.7B 与 Qwen3-ForcedAligner-0.6B，分别选择两个文件夹。 |
| 高质量 B | FireRedASR2-AED 第二代模型。内置时间对齐，可能缺少标点。 |

自动分人默认关闭。需要时准备 `segmentation.onnx` 和 `embedding.onnx`，在设置中开启。已解压声序离线版时，可在“模型管理”直接选该版 models 下的 Qwen、对齐器和说话人目录，避免重复下载。

## 转写与保存

在工作台拖入录音，或复制文件后按 `Ctrl+V`，再点 **开始转写**。本机 GPU 加载失败时，可在设置中选 **仅 CPU**。点击段首时间回听。说话人编号只按声音分组，请核对人名、数字及重叠发言。

阅读稿支持 TXT、DOCX、PDF，字幕支持 SRT、VTT。继续编辑可保存 JSON 项目并保留原录音。任务和设置保存在程序目录，分享时请使用原始压缩包。

合并后 ZIP 的 SHA-256 为 `87fc904aa89508d643e78f349c1d537de2632443d18a7bac46a64aa9df164386`。校验错误时请重新下载出错分卷。若有上次中断的 `.merging` 文件，请先将它移到其他目录。
