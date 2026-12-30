<p align="center"><img src="apple_cast_logo_n.png" alt="Apple Cast" width="112"></p>

# 苹果投屏软件 · Apple Cast

[简体中文](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**Windows 上的无线 AirPlay 屏幕镜像、音频接收及可选的实验性双向隔空投送。** Apple Cast 将本地接收控制面板、独立影音引擎与文件传输管理整合在同一个应用中。

> 当前正式版本 **v2.0.5**；历史版本 v2.0.3, v2.0.2、v1.0.1（原标签 v2026.12.04）。 [v2.0.5 Release](https://github.com/svip1321/Apple-Cast/releases/tag/v2.0.5)

### v2.0.5 · Windows 11 兼容性热修复（2026-12-30）

- **窗口输入**：修复部分 Windows 11 设备窗口正常显示但键鼠无响应的问题，回退可能造成输入穿透或焦点异常的分层圆角窗口方案，保留红黄绿按钮与动效。
- **投屏**：修复熄屏后重连画面卡住的问题，恢复 GStreamer 解码器输出；修复透明拖动层遮挡红绿灯，移动区域使用普通箭头，保留四角缩放。
- **覆盖升级**：识别 2.0.1–2.0.4 已安装版本和原安装目录，更新前关闭旧程序及相关投屏进程、停止已有隔空投送服务，不删除用户数据、不自动安装驱动。
- **保持原有体验**：画质、音画延迟参数和隔空投送优化保持不变。开发者报告 H.265 连续 15 轮及 H.264 连续 6 轮画面正常，两次模拟熄屏恢复均输出完整 60 帧。发行包另完成 67 项回归、六轮本机服务、1,131 个安装文件验证；新版 Windows 11 实机与 iPhone 无线验收仍需持续反馈。

### v2.0.3 · 窗口、投屏与隔空投送更新（2026-12-30）

- **原生窗口与交互**：按当前 `main.pyw` 完整打包 Python + pywebview（WebView2）和 C++ 原生窗口组件，保留原 HTML/CSS/JS。去除传统标题栏，采用右上角自定义关闭、最小化、最大化/还原控件及悬停反馈；保留窗口拖动、尺寸调整、主题切换和高 DPI 适配。Windows 10 使用兼容窗口路径，Windows 11 使用新版原生窗口组件。
- **投屏引擎**：纳入当前 UxPlay/GStreamer 引擎及其原生投屏窗口控制更新；保留 CPU/GPU 解码、1080p/1440p/2160p、H.264/H.265、WASAPI 音频与无损音频模式。检查接收服务启动、RTSP、本机设备枚举、停止和进程回收；实际画质、声画同步、帧率取决于设备与网络。
- **隔空投送**：沿用当前 NekoDrop 引擎，纳入设备持续发现、搜索刷新、BLE/链路恢复、收发超时、迟到回执、取消和任务回收等配套逻辑修复。仍由用户独立安装及管理可选 AirDrop 驱动与服务；主 MSI 不自动安装驱动。兼容性依硬件而定。
- **安装与验证**：七语言安装、英文回退、桌面/开始菜单快捷方式、卸载入口及安装目录规则均保留；运行数据与程序分开，打包不包含个人数据。31 个接口、4 轮本机投屏服务启停、2 轮 AirDrop 服务启停、67 项回归测试（含真实引擎本机双向回环传输）、1,131 个安装文件解包校验通过。尚无新版 iPhone 真机无线音视频或双向投送验收；此记录不是对所有设备兼容性的保证。

> 下方 2.0.2 架构与构建说明保留为历史参考；当前源代码目录与 2.0.5 安装包构建说明见 [SOURCE.md](SOURCE.md) 和 [MSI 构建记录](packaging/msi-v2.0.5/README.md)。

**2.0.2 安装体验更新**：保持原版 1200×720 逻辑尺寸；按 DPI 转换物理像素，不改变网页缩放、元素布局或镜像画面宽高比。MSI 首屏选择七种语言，默认预选受支持的系统默认语言，不支持默认英语，可手动切换。安装后创建桌面和开始菜单快捷方式；安装目录提供 `uninstall.exe`，调用标准 Windows Installer 交互卸载，保留本机用户数据；AirDrop 驱动仍独立管理。系统级提示/UAC 及窗口圆角由 Windows 决定。

安装目录规则：选择 `C:\TEMP` 实际安装至 `C:\TEMP\Apple Cast`；末级目录已经叫 Apple Cast 则直接使用，不重复创建。

## 1. 新版新增与增强功能

| 功能 | 旧版基础 | 新版源码中的实现 |
|---|---|---|
| 无线 AirPlay | 屏幕镜像、声音播放 | 保留三种接收模式、实际协商尺寸及编码显示 |
| AirDrop | 未列入旧版公开说明 | 可选隔空投送收发、附近设备识别、文件选择与拖放、独立传输进度、取消和真实回执 |
| 设备 | GPU 优先、CPU 多线程、默认音频 | 枚举可用 GPU 解码器、WASAPI 播放设备，支持刷新与失效检查 |
| 界面 | 本地控制面板、独立投屏窗 | 七语言切换、深浅色/跟随系统、折叠菜单、圆角设置、弹簧回弹、提示卡及进度环 |
| 分发 | 文件夹运行 | 完整文件夹版和可自解包校验的单文件 EXE；本机独立持久配置 |
| 可靠性 | 接收启停、日志 | 状态分离、进程回收、设置备份、逐阶段诊断、可选 AirDrop 服务检查、更新与卸载 |

**明确边界：** 当前支持网络 AirPlay，不是 USB 有线镜像工具，不实现手机触屏/键鼠反控。电脑可用网线接入同一 LAN，但苹果发送端仍通过网络协议投屏。隔空投送属实验功能，需特定网卡、蓝牙和管理员部署；不保证所有设备兼容。本文不承诺固定 120 fps、零延迟、所有分辨率或 DRM 内容可投送。

## 2. 系统与硬件要求

- 接收端：Windows 10/11 **x64**；发行包需 .NET Framework 4.8 和 Microsoft Edge [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)；无需另装 Python。
- 已记录基础实测：iOS 27 与 Windows 10/11。其他 iOS、iPadOS、macOS 发送端虽有相应 AirPlay 入口，尚未逐版本实测。
- 普通镜像/音频：同一可互访、支持设备发现的局域网；电脑可以 Ethernet 或 Wi-Fi。无需安装 AirDrop 驱动，也无需电脑蓝牙。
- 推荐可用 Direct3D 11/12 H.264/H.265 硬件解码器与正常 Windows 声卡；CPU 解码可作为兼容后备。显卡、网络、发送端编码和后台负载都会影响延迟与画质。
- 实验性 AirDrop：Windows x64 内部版本至少 19041；有默认网关的 PCI 有线网卡、上游兼容且空闲的 PCIe/USB 无线网卡，主动发现手机还要求 BLE 广播能力。详见 [NekoDrop v3.7.4](https://github.com/zheznanohana/nekodrop/releases/tag/v3.7.4)。

## 3. 安装与首次运行

1. 从可信来源取得完整发行包。文件夹版完整解压，双击 `AppleCast.exe`，保留同级 `components/`、`runtime/`、`tools/`、`licenses/`、空 `data/`，无需附带 `portable/`。不可只复制该 EXE。
2. 单文件版仅复制 `win_exe/portable/AppleCast.exe`：首次运行校验并解包到 `%LOCALAPPDATA%\Apple Cast\packages`；后续复用同一版本，配置保存在 `%LOCALAPPDATA%\Apple Cast\data`。不同构建可能各占一份空间。退出后可清理不再使用的版本目录，但保留 data。首次解包需足够空间，目标机无需 Python。
3. 若缺 WebView2，使用应用提示或微软 x64 Evergreen Runtime 安装程序；Windows 11 若智能应用控制提示阻止未签名组件，优先获取有效签名的可信版本或请管理员检查。不要为运行应用全局关闭系统安全保护。[微软智能应用控制说明](https://support.microsoft.com/windows/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003)。
4. 普通 AirPlay 安装后直接使用；AirDrop 支持不能仅靠复制 EXE 自动启用。其配置见第 7 节。

**新版 MSI（2.0.5）**：从版本目录或正式发布页获取完整 MSI，双击安装，默认 C:\Program Files\Apple Cast，可选安装目录，开始菜单启动/系统设置卸载。程序与个人数据分离，设置、日志和 WebView2 缓存保存在 %LOCALAPPDATA%\Apple Cast\data。安装主程序不会自动装 AirDrop 驱动；请按第 7 节及 [MSI 安装手册](INSTALL-MSI.md) 操作。未经可信代码签名的开发测试包不视为商店认证包。

## 4. 屏幕镜像和无损音频：逐步连接

| 接收模式 | 手机操作 | 电脑行为 |
|---|---|---|
| 屏幕镜像 | 控制中心 → 屏幕镜像 → 选择接收名称 | 独立窗口显示画面、播放镜像附带音频 |
| 无损音频 · ALAC | 播放音乐 → 播放卡片 AirPlay 音频输出 → 选择名称 | 仅播放音频；实际编码由日志确认 |
| 自适应（默认） | 按需要使用上述两个入口之一 | 等待两类连接，按实际会话接收 |

1. 电脑和手机连接到同一可互访的网络。打开控制面板，在「接收设备名称」输入易辨认的名称（1–50 个 UTF-8 字节，无双引号、开头短横线或结尾反斜杠）。
2. 先选接收模式、画质、解码设备及声音输出，再点「开始接收」。防火墙提示仅允许可信的专用网络。
3. 在 iPhone/iPad 的控制中心打开屏幕镜像或音乐播放卡片的 AirPlay 设备菜单，选择上一步名称；Mac 发送端可尝试控制中心的屏幕镜像或声音输出。
4. 连接后观察「实际收到」、编码、声音输出及日志顶部 GPU 状态；不要把设置中的请求值当成已实际达到的值。
5. 手机断开后，控制面板可继续等待下一次连接。若要换接收模式或画质，先停止接收、修改设置、重新开始，再从苹果设备连接。
6. 点击投屏窗口关闭或「停止接收」，停止本次接收及相关子进程；关闭主面板会要求确认，取消后继续接收。重复启动会显示已运行提示。

## 5. 画质、音频和窗口

| 选项 | 请求/效果 | 适用场景 |
|---|---|---|
| 1080p | 1920×1080 @ 60 fps，兼容模式 | 老硬件、网络不稳或 HEVC 不可用 |
| 1440p（默认） | 2560×1440 @ 60 fps，请求 HEVC | 日常清晰度与负载平衡 |
| 2160p | 3840×2160 @ 60 fps，请求 HEVC | 网络与解码资源足够时尝试 |
| 自动 · GPU 优先 | Direct3D 硬解优先；可刷新并选择实际枚举 GPU | 降低 CPU 解码压力 |
| CPU 多线程 | 软件解码 | 排查硬解异常 |
| WASAPI（默认） | 系统默认或枚举的目标播放端点，低延迟选项 | 普通使用 |
| DirectSound / 自动 | 其他音频后备输出 | 无声、设备兼容 |
| 声音兼容 | 不等待发送端时间戳 | 无声时尝试，可能降低音画同步 |

ALAC 模式仅音频：日志 `ALAC 44100/16/2` 表示本次为 44.1 kHz / 16-bit / 双声道 Apple Lossless。镜像音频仍可能采用 AAC-ELD；不保证所有音源均为无损，也不宣称源文件 bit-perfect。高分辨率依赖发送端 HEVC 支持和协商结果。

控制面板初始 1200×720（最小 460×560）。定制引擎的独立视频窗口根据实际视频比例显示，原地淡入淡出；按住画面左键移动，拖动圆角内侧等比缩放，鼠标移到顶部显示全屏/恢复、最小化及关闭按钮。附加选项中可选择默认、iPhone 风格或自适应圆角（依引擎/系统支持）。全屏返回恢复原尺寸、位置；横竖屏按实际画面重新适配。系统减少动效设置会影响定制动画。

## 6. 个性化与原创界面交互

- 画质、硬件、AirDrop、声音、界面语言、主题、附加选项统一折叠菜单；展开时把内容滚入可见区域。
- 简体中文、English、Deutsch、Español、Français、日本語、한국어七种语言；在「界面语言」实时切换。主题支持深色、浅色、跟随系统。
- 项目自己的布局、卡片、选项按钮、图标交互、独立文字反馈、弹簧轨迹及过渡组合；关键帧交由浏览器渲染，避免将所有动画进度通过 Python 桥连续推送。实际帧率以设备测量为准。
- 接收日志顶部固定硬件状态，普通提示自动收起，关闭确认采用模态卡片；AirDrop 面板内使用设备头像、真实传输圆环、等待与取消状态。
- 自定义头像仅在本机显示，不会替换 iPhone 系统联系人头像。项目作者联系方式位于页脚。

## 7. 实验性隔空投送：检查、部署、收发

**不需要 AirDrop 时保持关闭。普通投屏不需要安装或变更任何无线驱动。** 完整硬件和操作说明位于完整源码/发行包的 `runtime/airdrop/README.md`。

1. 电脑接网线并确认网络正常，断开电脑 Wi-Fi 连接，保持兼容无线网卡启用且空闲；开启电脑蓝牙，iPhone 打开 Wi-Fi、蓝牙。单位设备先征得管理员许可，保留原 WLAN 驱动，不覆盖现有 NekoDrop 服务/配置。
2. 停止接收 → 展开「隔空投送」→「检查与配置」；文件夹版也可启动 `tools/AirDrop.cmd`。菜单 **3** 只读检查网卡、BLE 与服务，**1** 安装、**4** 更新、**2** 卸载、**0** 退出。安装/更新必须先退出 Apple Cast 和 NekoDrop，阅读系统变更说明，按 Y 确认 UAC 管理员授权。
3. 重开软件，勾选「启用隔空投送」→ 开始接收。服务按需运行；兼容性不足时关掉此选项继续普通投屏。停止接收会请求归还无线网卡。
4. **从 iPhone 发到电脑：** 点击连接设备旁的圆形 AirDrop 图标 → 设置接收文件夹（默认桌面）→ iPhone 选文件/照片 → 分享 → 隔空投送 → 选择电脑 → 在电脑核实发送者并接受。完成后打开接收目录；旧文件不自动移动。
5. **从电脑发到 iPhone：** 解锁手机，必要时临时选择「所有人（10 分钟）」；在卡片中选择文件或拖入 1–100 个普通文件，核对文件名，点击真实发现的目标设备，手机按系统确认。圆环指示实际数据进展，收到完成回执后才显示完成。关闭卡片不取消已提交的传输。
6. 发送时刷新按钮变为取消发送，仅取消当前发送，不影响接收和镜像。正常拒绝/完成可重新选择在线设备；链路异常需重新发现，不自动重发。连接/等待超 60 秒、上传 45 秒未进展、最终回执超 135 秒会请求取消，再等 5 秒无事件释放本地任务。回执缺失先检查对方是否收到。
7. 收件默认逐次确认。首次允许后可在本次接收会话内记住设备，按链路本地地址、名称、型号匹配（不能验证真实身份，可能被冒用），成功保存后生效；只在可信环境使用。断链、停止或取消免确认会清除；链接仍需手动确认。

部署会安装 NekoDropService、驱动与本机专用签名证书，组件按 SHA-256 核验；本机信任签名不等于厂商签名。防火墙限制在指定 IPv6 链路本地范围与引擎端口。服务和无线网卡转换由配置工具管理。卸载按 2 并确认，工具核对归还状态后移除其记录的服务、代理驱动、防火墙规则和证书；保留已收到文件，历史旧驱动不一定可完全恢复。不要复制另一台机器的私钥、证书或身份数据。

## 8. 常见问题与诊断

| 情况 | 排查步骤 |
|---|---|
| 控制面板不打开 | 确认 Windows x64、WebView2、完整发行包；检查源代码依赖与启动诊断 |
| 手机看不到接收器 | 接收服务是否已启动；同一可互访 LAN、AP 隔离/访客隔离、可信私网防火墙、mDNS |
| 黑屏、卡顿或实际分辨率较低 | 重新连接；改 1080p，尝试 CPU 或其他可用 GPU；确认发送端 HEVC、网络、驱动及实际协商状态 |
| 无声 | 选择正确音频端点、确认系统音量；尝试 DirectSound/自动或声音兼容；检查日志 |
| 日志显示收到音频但未听到 | `first packet received` 是收到包；`decoded PCM reached the output pipeline` 是解码并送入输出管线，不证明扬声器已出声 |
| 能接收 AirDrop 但附近列表为空 | 检查 BLE 广播、空闲无线网卡和手机可见性；iPhone 可停留在分享→隔空投送设备列表；仅真实发现的目标可发送 |
| BluetoothError(1) | Windows 当时无法提供蓝牙无线电，不直接等同硬件损坏；检查 BLE 广播支持 |
| AirDrop 回执未到 | 先核对接收端文件，避免重复发送；必要时刷新设备再手动重发 |

问题反馈：[Issues](https://github.com/svip1321/Apple-Cast/issues)。提供 Windows 版本、发送设备/系统、接收模式、网卡/显卡、画质、可复现步骤和经脱敏的 `data/receiver.log`；勿上传私人文件、序列号、私钥、完整 data 或其他敏感数据。

## 9. 从完整源码运行与构建

Windows x64，64 位 CPython 3.13/3.14/3.15 可用于源码运行，推荐项目记录的 3.15.2，构建脚本要求 3.15。保证 Tcl/Tk、WebView2 和依赖可用。若仓库只公开部分文件，需另取得完整源码和依法可分发的引擎组件后才可构建。

```bat
cd /d C:\Apple
py -3.15 -m pip install -r requirements.txt
tools\setup-engine.cmd
pyw -3.15 main.pyw
```

若已具备相匹配的 UxPlay/GStreamer，可无需重复安装；设置或配置项支持指定已存在引擎完整路径。引擎构建基于 UxPlay 1.74 开发提交 `fbd040e70e754e01fa7e6df810fecd08b6484ada`。脚本准备 MSYS2 UCRT64 与 GStreamer、mDNS；自定义版为 `uxplay-animated.exe`。普通接收与 AirDrop 分开验证。

在构建机安装 64 位 Python 3.15、.NET Framework 4.8 C# 编译器及完整项目组件，运行 `build_win_exe.bat`。Python 打包采用 PyInstaller onedir；脚本检查引擎与 AirDrop 清单、资源、许可及包布局，生成文件夹版 `win_exe/AppleCast.exe` 与 C# 自解包版 `win_exe/portable/AppleCast.exe`。新版 2.0.2 改用 C# WinForms 原生 WebView2 宿主，保持原 HTML/CSS/JS；Python 接收逻辑为独立后台进程。用 `native_host/build_native.py` 生成干净文件夹载荷，再用 `tools/build_msi.py` 与 `tools/verify_msi.py` 构建、解包回验 MSI，详细命令见 [MSI 安装手册](INSTALL-MSI.md)。上面的 Python 启动与 EXE 构建命令保留为旧宿主/开发回归路径。若要重新分发，先遵守第 11 节许可要求。

## 10. 架构和目录说明

```text
main.pyw                            启动、单实例及错误处理
apple_cast/app.py                   WebView2 宿主与窗口交互
apple_cast/receiver.py              接收控制、进程、配置与日志
apple_cast/devices.py               GPU / WASAPI 设备枚举
apple_cast/airdrop.py               可选隔空投送服务与引擎交互
apple_cast/drop_transfers.py        文件队列、回执与本地状态
apple_cast/web/                     本地 HTML、CSS、JS、主题、语言和动效
tools/                              引擎准备、AirDrop 检查/配置、打包
runtime/msys64/                     UxPlay / GStreamer 运行组件
runtime/airdrop/                    实验功能部署文件、许可证、使用指南
runtime/source/                     引擎源码/构建资料（完整树）
data/                               本机数据、日志和 WebView2 配置
build_win_exe.py / .bat              构建入口
AppleCast-LICENSE.txt               原创部分版权与第三方声明
```

2.0.2 控制面板（历史实现）：C# WinForms + 原生 Microsoft WebView2（原 HTML/CSS/JS 资源保持一致） → 异步消息桥 `native_host/bridge.js` → Python 后台 `AppleCastBackend.exe`（不加载 pywebview 或 pythonnet） → UxPlay/GStreamer 影音进程。旧版与源码回归入口为 Python + pywebview 6.2.1。该版本桥接不保证所有硬件帧率，但避免同步阻塞界面；用户数据默认保存在 LocalAppData。AirDrop 另走 NekoDrop/AWDL，不是 AirPlay 的文件传输模式。设置含备份；分发时使用空 data，勿附个人身份。

## 11. 原创技术、知识产权及专利状态

Copyright © 2026 粗糙的鹿包（Clumsy Fawn / svip1321）。保留项目中权属明确的原创部分版权。以下列举的是实现与设计贡献，不将第三方协议、库或系统技术声称为原创发明：

| 类别 | 本项目具体实现 |
|---|---|
| 原创界面设计 | 控制面板信息层级、布局、主题、文案、卡片、配色、图标及可见交互组合（不主张 Apple 系统图标或商标所有权） |
| 原创交互设计 | 折叠菜单弹簧轨迹与滚动关联、提示卡、收发设备卡片、传输进度和状态联动 |
| 接收控制 | 设备枚举展示、模式设置、进程启停与回收、协商信息、日志与配置备份 |
| 投屏窗 | 基于上游引擎修改实现的窗口适配、圆角、比例、动效及关闭联动；修改引擎部分遵循 GPL |
| AirDrop 集成 | 自行编写的控制端、设备与收发队列管理、取消/超时/回执、部署检查与恢复流程；协议、引擎、无线驱动归各上游 |
| 分发与资源 | 本地单文件解包校验、版本目录复用、原始资源完整性检查与恢复逻辑 |

**专利清单：** 目前项目资料没有可验证的专利申请号、公开号、授权号、授权地区、权利要求或法律状态。故不标注“专利申请中”“已授权”“独占专利”；上述表格仅是原创实现说明，不是专利声明。后续如有证书或正式申请，可列出专利名称、申请人、地区、号码、申请/公开/授权日期、状态和官方检索链接。

## 12. 上游组件、许可与分发

| 项目 | 用途 | 许可证/条款 |
|---|---|---|
| [UxPlay](https://github.com/FDH2/UxPlay) | AirPlay 接收；定制引擎基于它 | GPL v3 或适用后续版本；见上游及随包许可证 |
| [GStreamer](https://gstreamer.freedesktop.org/) / 插件 | 解码与影音管线 | 依实际插件和组件许可证 |
| [NekoDrop](https://github.com/zheznanohana/nekodrop) | 实验性 AirDrop（v3.7.4） | 上游 GPL-2.0 及各组件独立许可证 |
| [pywebview](https://github.com/r0x0r/pywebview) / [CPython](https://www.python.org/) | 旧宿主/开发所需 SDK 组件来源与 Python 后台运行环境 | 各自许可证 |
| [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) | Microsoft Edge 渲染 | Microsoft 条款 |
| [MSYS2](https://www.msys2.org/) / [PyInstaller](https://pyinstaller.org/) | 构建环境、依赖、分发 | 各组件许可 |

AirDrop 包含 AWDL、驱动、固件、GPUI 等组件，具体见 `runtime/airdrop/licenses/`、发行包 `licenses/` 与 [组件说明](https://github.com/svip1321/Apple-Cast/blob/main/COMPONENTS.md)。分发修改的 UxPlay 二进制时保留版权及许可证，并按 GPL 提供匹配的完整对应源码及构建脚本；其他组件按各自许可。原创控制端、界面及素材适用 [AppleCast-LICENSE.txt](AppleCast-LICENSE.txt)，其限制不覆盖上游 GPL 或其他独立许可权利。Apple、AirPlay、AirDrop、iPhone、iPad、Mac 等商标归各权利人；本项目与 Apple Inc. 无官方授权、赞助或认可关系，不承诺官方兼容认证。

## 13. 作者与支持

- [粗糙的鹿包（svip1321）](https://github.com/svip1321) · 项目作者
- OpenAI Codex · AI 编程辅助
- [GitHub](https://github.com/svip1321/Apple-Cast) · [Issues](https://github.com/svip1321/Apple-Cast/issues)
- 邮箱：svip1321@gmail.com
