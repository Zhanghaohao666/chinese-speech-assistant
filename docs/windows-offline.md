# 声序 Kinetic 本地离线版 · 2026-10-12

完整程序包内置 Qwen3-ASR-1.7B、ForcedAligner-0.6B 和两份说话人模型。可在本机断网转写，无需另下模型。适合录音需要留在电脑上的场景。

## Windows 10 / 11 x64 下载

请把下面 **5 个分卷和 2 个合并脚本** 放入同一个空文件夹，保留原名。分卷合计约 7.85 GB。合并和解压建议预留 32 GB 空间，另留模型及任务空间。建议电脑内存至少 16 GB。

- [speech-offline-win64.zip.001](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/offline-2026.10.12/speech-offline-win64.zip.001)
- [speech-offline-win64.zip.002](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/offline-2026.10.12/speech-offline-win64.zip.002)
- [speech-offline-win64.zip.003](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/offline-2026.10.12/speech-offline-win64.zip.003)
- [speech-offline-win64.zip.004](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/offline-2026.10.12/speech-offline-win64.zip.004)
- [speech-offline-win64.zip.005](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/offline-2026.10.12/speech-offline-win64.zip.005)
- [merge-offline.cmd](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/offline-2026.10.12/merge-offline.cmd)
- [merge-offline.ps1](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/download/offline-2026.10.12/merge-offline.ps1)

1. 双击 `merge-offline.cmd`。脚本逐卷校验 SHA-256 并生成 `speech-offline-win64.zip`。看到 `SUCCESS` 后再解压。也可将全部分卷放在一起，用 7-Zip 打开 `.001` 直接解压。
2. 完整解压到可写短目录，例如 `D:\ASR3`。Windows 报 `0x80010135` 时换短目录重解。保留 runtime、src、models 等配套目录。
3. 在解压出的文件夹内双击 **声序.exe**。普通用户无需安装 Python。GitHub 的 [Source code](https://github.com/Zhanghaohao666/chinese-speech-assistant/tree/offline-2026.10.12) 供开发使用，源码压缩包不含运行环境。

## 首次使用

程序自带 Qwen 和时间对齐器。首次加载会稍慢。自动分人默认开启，服务器与访问密钥均无需配置。在 **设置 → 说话人分离** 可取消自动分人以节省时间。人数填 0 时自动估计。若出现模型下载提示，先检查是否完整解压了 models 目录。

### 预装模型与许可

完整离线包已内置下面四项，包内通用声明中的单独下载提示适用于缺少权重时的源码运行。代码、库和模型各自保留其许可证。

- Qwen Team 的 [Qwen3-ASR-1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B-hf) 和 [Qwen3-ForcedAligner-0.6B](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B-hf) 适用 Apache-2.0。
- [3D-Speaker ERes2Net](https://modelscope.cn/models/iic/speech_eres2net_base_sv_zh-cn_3dspeaker_16k) 适用 Apache-2.0。[pyannote segmentation 3.0](https://huggingface.co/pyannote/segmentation-3.0) 适用 MIT，版权归 CNRS（2022）。
- 两份 ONNX 转换文件来自 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)。许可文本随压缩包和发布附件提供。

## 转写与保存

在工作台拖入录音，或复制文件后按 `Ctrl+V`，再点 **开始转写**。本机 GPU 加载失败时，可在设置中选 **仅 CPU**。点击段首时间回听。说话人编号只按声音分组，请核对人名、数字及重叠发言。

阅读稿支持 TXT、DOCX、PDF，字幕支持 SRT、VTT。继续编辑可保存 JSON 项目并保留原录音。任务和设置保存在程序目录，分享时请使用原始压缩包。

合并后 ZIP 的 SHA-256 为 `130c3466ff065e86e69849c0a00bc5c99e15ce917bceb8274cf1a94cb4700c7a`。校验错误时请重新下载出错分卷。若有上次中断的 `.merging` 文件，请先将它移到其他目录。
