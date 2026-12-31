# Body Follow · 人体跟随风扇

我想让一台只能开启、停止摆头的风扇，在转到人所在的方向时停下来。目标是让 ESP32-S3 独立采集 OV2640 画面、检测人体、判断方向，并通过 Wi-Fi 在局域网内控制风扇左右摇头。

## 工程结构

- [人体检测](prototype/learnpy.py) 在电脑上用 YOLO11n 检测人体并计算水平偏移量。
- [风扇控制测试](prototype/fan_lan_test.py) 在 Windows 上通过 miIO 读取和切换左右摇头，已在断开外网的情况下实测通过。
- [ESP32-S3 固件](firmware/) 已在开发板上验证 Wi-Fi 连接和 DHCP 地址获取。下一步通过 UDP 与风扇握手。

人体检测和风扇控制目前各自独立运行。开发板还没有实现自动跟随。

## 验证局域网控制

实测设备为米家直流变频空气循环扇 Pro（BPLDS20DM）。原装遥控器使用蓝牙，因此改用风扇的 Wi-Fi 接口。测试仅向指定的局域网地址发送 UDP 请求，端口为 54321，无需 Home Assistant。首次配网和获取设备 Token 需要提前完成。

在 Windows 上使用 Python 3.11，从仓库根目录运行以下命令。此测试使用 Python 标准库和 Windows 自带的加密接口，无需安装视觉模型依赖。

~~~powershell
python ./prototype/fan_lan_test.py
~~~

1. 开启风扇，留出摇头空间，让电脑和风扇连接同一局域网。验证离线控制时，断开路由器外网并保留 Wi-Fi。
2. 按提示输入风扇的局域网 IPv4 地址和 32 位十六进制设备 Token。Token 输入时不回显，程序不会将它写入文件。
3. 按提示用遥控器切换两次左右摇头。程序检查属性 2/6 是否随按键变化并恢复。检查失败时不会写入。
4. 输入 y 允许程序切换摇头约 4 秒，观察风扇动作。程序会尝试恢复并回读确认。如果恢复失败，请用遥控器核对状态。

不要把 Token、Wi-Fi 密码或设备凭据截图提交到仓库。

## ESP32-S3 固件

[main.c](firmware/main/main.c) 调用 [Wi-Fi 模块](firmware/main/wifi_manager.c) 初始化 STA 并等待获取 IPv4 地址。模块用 FreeRTOS 事件组的 BIT0 记录联网状态。获取 IP 后置位，断开 Wi-Fi 或丢失 IP 时清零。

主任务最多等待 100 秒。等待成功后，串口打印 `Ready for UDP`。超时后主任务返回。当前固件还未实现自动重连和 UDP 握手。

首次编译前，将 [wifi_credentials.example.h](firmware/main/wifi_credentials.example.h) 复制为同目录下的 `wifi_credentials.h`，填写 2.4 GHz Wi-Fi 名称和密码。该本地文件已由 Git 忽略。请保留示例文件中的占位符，不要上传含有凭据的固件。

在 `firmware` 目录打开 ESP-IDF v6.1.1 终端，首次配置时运行 `idf.py set-target esp32s3`，然后运行 `idf.py flash monitor`。看到 `WIFI connected` 后，等待 `ip:` 和开发板地址。后续与风扇通信需要两台设备在局域网内互通。

### 之前的红外接收实验

[红外实验代码](https://github.com/BruteForceAesthetics/body-follow/blob/ebc89abd15aa5bf1b015d68a67961b2d5c3b4ea8/firmware/main/main.c) 使用 GPIO1 接收红外模块的 OUT 信号。RMT 接收完成后，回调通过 FreeRTOS 队列通知主任务。程序打印一次收到的符号数后返回，复位可再次接收。空调遥控器已验证接收链路，实验未解码按键。

## 人体检测演示

运行 [learnpy.py](prototype/learnpy.py) 后，在摄像头前左右移动。YOLO11n 在镜像画面中检测人体，绿色矩形框住目标，红点标出检测框中心。蓝线连接红点与黄色中心线，左上角显示水平偏移量 `dx`，单位为像素。

两条绿色竖线标出居中范围。红点在两线之间或压线时显示 `center`，越过左线或右线后分别显示 `left` 或 `right`。方向以镜像画面为准。

程序只检测人体，置信度阈值为 0.5。没有检测到人时，画面保留参考线并显示无人提示。多人入镜时，每帧只取第一个检测框，目标可能在不同人之间切换。

## 在 Windows 上运行人体检测

在 `prototype` 目录打开 PowerShell。首次使用时，用 Python 3.11 创建环境并安装依赖。已有 `.venv` 时跳过第一行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe learnpy.py
```

模型权重 `yolo11n.pt` 未随仓库提交。首次运行时，若 `prototype` 目录中没有该文件，Ultralytics 会尝试联网下载。也可以提前将权重文件放在 `learnpy.py` 旁边。

需要可用的默认摄像头。程序在本机处理画面，不保存视频。点击预览窗口，按小写 `q` 退出。

## 开发记录

**2026-12-31**　将 Wi-Fi 初始化和事件回调移入独立模块，用 FreeRTOS 事件组阻塞等待 IP 地址。已在 ESP32-S3 上完成烧录和联网验证。

**2026-12-30**　注册 Wi-Fi 和 IP 事件回调，在 ESP32-S3 上实测连接路由器成功，串口打印了 DHCP 分配的 IPv4 地址。

**2026-12-29**　用空调遥控器验证了 RMT 接收。确认风扇遥控器使用蓝牙后，改用 Wi-Fi，在断开外网的情况下通过电脑读取、切换并恢复了左右摇头状态。

**2026-12-28**　将 Python 原型移入 `prototype`，在 `firmware` 中建立 ESP32-S3 工程。

**2026-12-26**　接入 YOLO11n，用人体检测框中心替换模拟红点，实时显示检测框、水平偏移量和方向，并处理无人入镜的情况。

**2026-12-25**　实现了摄像头实时镜像预览和水平偏移量显示。用移动红点验证了方向判断，确认目标偏离中心 30 像素时仍判为居中，超过 30 像素才切换为左侧或右侧。
