# Body Follow · 人体跟随风扇

我想让一台只能开启、停止摆头的风扇，在转到人所在的方向时停下来。目标是让 ESP32-S3 独立采集 OV2640 画面、检测人体、判断方向，并通过红外信号控制风扇摆头。

## 工程结构

- [prototype/](prototype/) 用 Python 和 YOLO11n 在电脑上验证人体检测与方向判断，已可运行。
- [firmware/](firmware/) 是 ESP32-S3 的 ESP-IDF 工程，目前只有工程骨架。下一步用 RMT 记录风扇遥控器的摆头信号。

使用 ESP-IDF v6.1.1 开发时，打开 `firmware` 目录，在 ESP-IDF 终端首次执行 `idf.py set-target esp32s3`，然后执行 `idf.py build` 编译。

## 当前演示

运行 [learnpy.py](prototype/learnpy.py) 后，在摄像头前左右移动。YOLO11n 在镜像画面中检测人体，绿色矩形框住目标，红点标出检测框中心。蓝线连接红点与黄色中心线，左上角显示水平偏移量 `dx`，单位为像素。

两条绿色竖线标出居中范围。红点在两线之间或压线时显示 `center`，越过左线或右线后分别显示 `left` 或 `right`。方向以镜像画面为准。

程序只检测人体，置信度阈值为 0.5。没有检测到人时，画面保留参考线并显示无人提示。多人入镜时，每帧只取第一个检测框，目标可能在不同人之间切换。

## 在 Windows 上运行

在 `prototype` 目录打开 PowerShell。首次使用时，用 Python 3.11 创建环境并安装依赖。已有 `.venv` 时跳过第一行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe learnpy.py
```

模型权重 `yolo11n.pt` 未随仓库提交。首次运行时，若 `prototype` 目录中没有该文件，Ultralytics 会尝试联网下载。也可以提前将权重文件放在 `learnpy.py` 旁边。

需要可用的默认摄像头。程序在本机处理画面，不保存视频。点击预览窗口，按小写 `q` 退出。

## 开发记录

**2026-12-28**　将 Python 原型移入 `prototype`，在 `firmware` 中建立 ESP32-S3 工程。

**2026-12-26**　接入 YOLO11n，用人体检测框中心替换模拟红点，实时显示检测框、水平偏移量和方向，并处理无人入镜的情况。

**2026-12-25**　实现了摄像头实时镜像预览和水平偏移量显示。用移动红点验证了方向判断，确认目标偏离中心 30 像素时仍判为居中，超过 30 像素才切换为左侧或右侧。
