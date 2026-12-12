# 中文会议语音助手 · 本机与云端双模式版

这是 2026-10-14 的 Windows x64 桌面源码快照，对应发布标签 [dual-2026.10.14](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/tag/dual-2026.10.14)。应用代码取自双模式便携包的 src 目录，启动器和基础版本号沿用 v1.2.0。可在 **设置 → 运行位置** 切换计算位置。

## 直接使用

按上述发布页说明获取 Windows 程序包、合并并完整解压到独立的短目录。双击 **wwh专属语音助手.exe**，保留 runtime、src 和其余组件。便携包与本地三模型版使用相同的内部目录名，请分开解压。

| 模式 | 支持的引擎 | 首次使用 |
|---|---|---|
| 本机处理 | SenseVoiceSmall INT8、Qwen3-ASR-1.7B、FireRedASR2-AED | 根据[模型下载指南](模型下载指南.html)准备所需模型，在模型管理中选择本地目录并检查缓存。Qwen 还需 ForcedAligner-0.6B。 |
| 云端处理 | Qwen、FireRed | 需要自行准备兼容的 HTTPS 服务地址和有效用户密钥，密钥至少 32 个字符。在设置中填写并保存云端连接。 |

这里仅提供桌面程序，不含预设服务地址、用户密钥或服务端程序。云端处理会上传录音，请先确认允许上传。此版本的说话人分析在本机完成，需另外准备分段与声纹模型。

在工作台选择引擎，拖入录音，点击 **开始转写**。完成后可回听、编辑并导出 TXT、DOCX、PDF、SRT、VTT 或 JSON。任务和配置保存到程序目录，请勿公开本机配置、录音或转写历史。

## 从源码运行

源码快照不含运行环境或模型权重。原环境使用 Windows 10 / 11 x64、CPython 3.12.4、PySide6 6.9.2、PyTorch 与 torchaudio 2.7.1+cu126、Transformers 5.13.1 和 sherpa-onnx 1.13.8。完整版本见 [依赖锁定清单](requirements-lock.txt)。在源码根目录打开 PowerShell，安装依赖需要联网。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.7.1+cu126 torchaudio==2.7.1+cu126 --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
$env:PYTHONPATH = (Resolve-Path .\src).Path
.\.venv\Scripts\python.exe -m transcriber.app
~~~

## 启动器与许可

[packaging/Launcher.cs](packaging/Launcher.cs) 通过 runtime 下的 pythonw.exe 调用 transcriber.portable。Windows 下配有 .NET Framework 4.x 编译器时可运行 packaging 目录的重建启动器.cmd。该脚本只编译启动器，运行环境与所需模型请单独准备。

项目按 [GPL-3.0](LICENSE) 发布。第三方组件、模型来源和 FireRed 代码改动见 [第三方声明](THIRD_PARTY_NOTICES.txt) 和 [FireRed 来源记录](src/transcriber/vendor/fireredasr2/ORIGIN.json)。
