# 双模式版 · 2026-10-14

在 **设置 → 运行位置** 切换本机和自建的兼容 HTTPS 服务。本机有三个引擎可选。云端支持 Qwen 和 FireRed。**本包不含模型、服务地址、访问密钥或服务器程序。**

## Windows 10 / 11 x64 下载

请把下面 **2 个分卷和 2 个合并脚本** 放入同一个空文件夹，保留原名。分卷合计约 2.97 GB。合并和解压建议预留 13 GB 空间，另留模型及任务空间。建议电脑内存至少 16 GB。

- [speech-dual-win64.zip.001](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/dual-2026.10.14/speech-dual-win64.zip.001)
- [speech-dual-win64.zip.002](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/dual-2026.10.14/speech-dual-win64.zip.002)
- [merge-dual.cmd](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/dual-2026.10.14/merge-dual.cmd)
- [merge-dual.ps1](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/dual-2026.10.14/merge-dual.ps1)

1. 双击 `merge-dual.cmd`。脚本逐卷校验 SHA-256 并生成 `speech-dual-win64.zip`。看到 `SUCCESS` 后再解压。也可将全部分卷放在一起，用 7-Zip 打开 `.001` 直接解压。
2. 完整解压到可写短目录，例如 `D:\ASR4`。Windows 报 `0x80010135` 时换短目录重解。保留 runtime、src、models 等配套目录。
3. 在解压出的文件夹内双击 **wwh专属语音助手.exe**。普通用户无需安装 Python。GitHub 的 [Source code](https://github.com/Zhanghaohao666/chinese-speech-assistant/tree/dual-2026.10.14) 供开发使用，源码压缩包不含运行环境。

## 首次使用

### 在本机使用

选择 **本机处理**。打开“模型管理”，用浏览器下载所选引擎的模型，解压后选择直接包含权重的文件夹，点击 **检查缓存**。SenseVoiceSmall INT8 适合 CPU。Qwen3-ASR-1.7B 另需 Qwen3-ForcedAligner-0.6B。FireRedASR2-AED 使用第二代 AED 的完整目录。模型配好后可断网转写。程序目录内附模型下载指南。

### 连接自建服务

选择 **云端处理**，填写兼容服务的 HTTPS 地址与有效用户密钥，点击 **保存云端连接**。此版要求密钥至少 32 个字符，使用当前 Windows 账户加密保存。代码中未预填任何可用服务。录音会上传到所选服务器，请先确认允许上传及服务的数据保留方式。

此版分人由本机处理。需在本机配置含 `segmentation.onnx` 和 `embedding.onnx` 的目录，保留原录音后可点 **区分说话人**。和 v1.2.0 本地版解压后的文件夹同名，两版请分开解压。

## 转写与保存

在工作台拖入录音，或复制文件后按 `Ctrl+V`，再点 **开始转写**。本机 GPU 加载失败时，可在设置中选 **仅 CPU**。点击段首时间回听。说话人编号只按声音分组，请核对人名、数字及重叠发言。

阅读稿支持 TXT、DOCX、PDF，字幕支持 SRT、VTT。继续编辑可保存 JSON 项目并保留原录音。任务和设置保存在程序目录，分享时请使用原始压缩包。

合并后 ZIP 的 SHA-256 为 `409d36942827ceb844d81f57433baf216e1fc545e7804d5d86345bccf703e5ed`。校验错误时请重新下载出错分卷。若有上次中断的 `.merging` 文件，请先将它移到其他目录。
