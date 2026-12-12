# 声序 · Kinetic 本地离线版

这是 2026-10-12 的 Windows x64 桌面源码快照，对应发布标签 [offline-2026.10.12](https://github.com/Zhanghaohao666/chinese-speech-assistant/releases/tag/offline-2026.10.12)。应用代码、图标、启动器源码和依赖清单取自同版便携包。程序使用 Qwen3-ASR-1.7B 转写，使用 Qwen3-ForcedAligner-0.6B 对齐时间，可按声音自动区分说话人。

## 直接使用

从上述发布页获取 Windows 离线包，按页面说明合并并完整解压到可写的短目录，双击 **声序.exe**。保留 runtime、models 和 src 等配套目录。拖入录音并点击 **开始转写**。在设置中可关闭自动分人，或在显卡不可用时选择 **仅 CPU**。完成后可回听、编辑并导出 TXT、DOCX、PDF、SRT、VTT 或 JSON。匿名分组和专业术语需回听核对。

## 从源码运行

源码快照不含 Python 运行环境或模型权重。原环境使用 Windows 10 / 11 x64、CPython 3.12.4、PySide6 6.9.2、PyTorch 2.7.1+cu126、Transformers 5.13.1 和 sherpa-onnx 1.13.8。完整版本见 [依赖锁定清单](requirements-lock.txt)。在源码根目录打开 PowerShell，安装依赖需要联网。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.7.1+cu126 --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
$env:PYTHONPATH = (Resolve-Path .\src).Path
.\.venv\Scripts\python.exe -m transcriber.app
~~~

离线使用前，可将同版便携包中的 models 文件夹复制到源码根目录。目录内应含 Qwen3-ASR-1.7B-hf、Qwen3-ForcedAligner-0.6B-hf 和 speaker-diarization。缺少所需模型时，源码会尝试联网下载。下载来源与校验信息见 [识别与对齐](src/transcriber/engine.py) 和 [说话人分离](src/transcriber/diarization.py)。

## 启动器与许可

[packaging/Launcher.cs](packaging/Launcher.cs) 通过 runtime 下的 pythonw.exe 调用 transcriber.portable。Windows 下配有 .NET Framework 4.x 编译器时可运行 packaging 目录的重建启动器.cmd。该脚本只编译启动器，运行环境与模型需要单独准备。任务和本机配置保存在程序目录，请勿提交自己的录音、配置和历史记录。

项目按 [GPL-3.0](LICENSE) 发布。第三方组件与模型来源见 [第三方声明](THIRD_PARTY_NOTICES.txt)。
