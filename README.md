# 苹果投屏软件 · Apple Cast

[![简体中文](images/languages/zh.svg)](README.md) [![English](images/languages/en.svg)](README.en.md) [![日本語](images/languages/ja.svg)](README.ja.md) [![Deutsch](images/languages/de.svg)](README.de.md) [![Français](images/languages/fr.svg)](README.fr.md) [![Español](images/languages/es.svg)](README.es.md) [![한국어](images/languages/ko.svg)](README.ko.md)

当前版本仅支持无线传输。

实测环境：iOS 27 搭配 Windows 10 或 Windows 11。其他 iOS 版本、iPadOS 和 macOS 发送端尚未实测。

发行版要求 Windows 10/11 x64 和 Microsoft Edge WebView2 Runtime。完整解压发行包后打开 AppleCast.exe。两台设备连接同一局域网，点击「开始接收」，然后从苹果设备选择屏幕镜像或 AirPlay 音频。

## 首次运行注意事项

**Windows 11**　完整解压后双击 AppleCast.exe。如果出现“智能应用控制已阻止此应用的一部分”，可在「设置 → 隐私和安全性 → Windows 安全中心 → 应用和浏览器控制 → 智能应用控制设置」查看状态。微软建议向开发者索取有效签名的版本。选择“关闭”会影响整台电脑上其他应用的检查，请了解影响后自行决定。[微软官方说明](https://support.microsoft.com/zh-cn/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions)

**Windows 10**　控制面板需要 Microsoft Edge WebView2 Runtime。若提示缺少组件，请从微软安装 x64 Evergreen Runtime，然后双击 AppleCast.exe。[下载 WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)

## 如何选择接收模式

| 模式 | 在 iPhone 上怎么连接 | 电脑上会看到或听到什么 |
|---|---|---|
| 屏幕镜像 | 打开控制中心，点「屏幕镜像」，选择接收器名称 | Windows 打开独立投屏窗口，显示手机画面并播放随镜像传来的音频。画质设置决定请求的分辨率和帧率，实际尺寸看「实际收到」。 |
| 无损音频 · ALAC | 从音乐播放卡片打开 AirPlay 音频输出，选择接收器 | 电脑作为音箱播放音乐，无需显示手机画面。日志出现 ALAC 表示本次收到 Apple Lossless 音频；采样率、位深和声道以日志协商结果为准。 |
| 自适应 | 投画面用「屏幕镜像」，只听音乐用播放卡片的 AirPlay | 同一个接收名称等待两类连接，根据手机发起的会话进入镜像或音频播放。想在投屏和听歌之间切换用途时可选此项。 |

先选模式再点「开始接收」。接收服务运行期间模式按钮锁定，手动换模式需先停止接收，再选择并重新开始。

![Apple Cast · 日本語 · Dark](images/apple-cast-ja-dark.png)

[WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) · [Components and licensing](COMPONENTS.md)
## 首次使用

1. 安装 Python。用启动 `.pyw` 的同一个 Python 执行 `py -m pip install -r requirements.txt`。启动时如果缺少 Microsoft Edge WebView2 Runtime，可点击提示窗口里的「点击此处下载」，通过 Microsoft 安装程序安装后自动打开。
2. 应用会自动查找 `runtime/msys64/ucrt64/bin/uxplay.exe`。如果项目中缺少引擎，双击 `tools/setup-engine.cmd`，下载 MSYS2、构建 UxPlay 和安装 GStreamer。依赖保存在项目的 `runtime/` 中。脚本使用 UxPlay 的 1.74 开发版提交 `fbd040e70e754e01fa7e6df810fecd08b6484ada`，其内置 mDNS 可用于发现设备。
3. 双击 `main.pyw`，设置接收名称并点击「开始接收」。默认的「自适应」同时等待屏幕镜像和音频连接。电脑和苹果设备连接到同一局域网，在苹果设备的「屏幕镜像」或音频 AirPlay 菜单选择该设备。手机断开后，电脑继续等待下一次连接。
4. 如系统防火墙弹出访问提示，在可信任的专用网络中允许 UxPlay。点击「停止接收」或退出控制面板会停止接收。

也可在「UxPlay 引擎设置」中指定已有的 `uxplay.exe` 完整路径。该引擎需配好 GStreamer 和用于局域网发现的 mDNS 或 Bonjour。

## 画质和声音

默认请求 1440p、60 fps，使用 Direct3D 11 硬解优先和 WASAPI 系统默认输出。可在「画质」「硬件加速」和「声音输出」中切换到 1080p 兼容模式、2160p、CPU 多线程解码或 DirectSound。修改后停止接收、重新启动并在苹果设备上重新连接。

更高分辨率依赖发送端的 HEVC 支持。实际接收分辨率和帧率由发送端和网络条件决定。

如果仍然听不到声音，可勾选「声音兼容模式」后重新连接。该模式不等待发送端时间戳，可能影响音画同步。最近一次接收的音频诊断保存在 `data/receiver.log`。其中 `first packet received` 表示已收到音频包，`decoded PCM reached the output pipeline` 表示已解码并送入输出管线。

控制面板初始尺寸为 1200 × 720。投屏窗口在这一区域内按实际视频比例展开，连接时画面在原地淡入。接收服务停止后，画面在原地淡出。在画面上按住鼠标左键可以移动窗口，拖动四个圆角内侧可以等比例缩放。鼠标移到画面顶部时会显示全屏、最小化和关闭按钮。再次按全屏按钮会恢复原来的大小和位置。关闭按钮点击后停止当前接收并关闭它的子进程。关闭控制面板会先确认，取消可继续接收。程序运行时再次打开入口会弹出提示。页面「实际收到」显示解码后的像素尺寸，选择 2160p 时仍以发送端实际协商的尺寸为准。

## 无损音频

选择「无损音频 · ALAC」并开始接收。从苹果设备的音乐播放卡片打开音频 AirPlay 菜单，选择接收设备。日志出现 `ALAC 44100/16/2` 表示收到 44.1 kHz、16 位双声道 Apple Lossless 流。这个模式只播放声音。用「屏幕镜像」连接时，声音仍由发送端以 AAC-ELD 发送。

## 文件位置

- `main.pyw` 是双击启动入口。
- `apple_cast/` 存放窗口和接收进程代码，`apple_cast/web/` 存放本地网页资源。公共样式在 `web/css/theme.css`，页面脚本和复用的 iOS 动画脚本在 `web/js/`。
- `tools/` 存放引擎构建脚本。
- `runtime/` 存放第三方源码、构建和运行依赖。
- `data/` 存放设置及启动诊断，在使用时创建。

上游引擎及其许可证见 [FDH2/UxPlay](https://github.com/FDH2/UxPlay)。

## Contributors

[粗糙的鹿包（svip1321）](https://github.com/svip1321) · Project author

OpenAI Codex · AI coding assistant
