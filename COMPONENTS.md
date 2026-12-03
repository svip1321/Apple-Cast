# 组件、设计与分发

控制面板负责设备枚举、设置保存、接收服务启停和日志展示。独立引擎负责 AirPlay 发现与媒体接收。硬件状态固定在日志顶部。画质、硬件、声音、语言、主题和圆角设置共用折叠菜单动效，展开时将子项滚入可见区。非阻塞提示自动收起，退出确认使用模态卡片。主界面支持深色、浅色和跟随系统。投屏窗口提供等比缩放、置顶、横竖屏布局和自适应圆角。接收分辨率和帧率以发送端实际协商结果为准。

## 已识别的上游

[UxPlay](https://github.com/FDH2/UxPlay) · [引擎基础提交](https://github.com/FDH2/UxPlay/tree/fbd040e70e754e01fa7e6df810fecd08b6484ada) · [GStreamer 与官方插件](https://gitlab.freedesktop.org/gstreamer/gstreamer) · [FFmpeg](https://ffmpeg.org/) · [libplist](https://github.com/libimobiledevice/libplist) · [OpenSSL](https://github.com/openssl/openssl)

[CPython](https://github.com/python/cpython) · [pywebview](https://github.com/r0x0r/pywebview) · [pythonnet](https://github.com/pythonnet/pythonnet) · [clr-loader](https://github.com/pythonnet/clr-loader) · [Bottle](https://github.com/bottlepy/bottle) · [proxy_tools](https://pypi.org/project/proxy-tools/) · [typing_extensions](https://github.com/python/typing_extensions) · [Tcl/Tk](https://www.tcl-lang.org/) · [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/)

[MSYS2](https://www.msys2.org/) · [MinGW-w64](https://www.mingw-w64.org/) · [GCC](https://gcc.gnu.org/) · [CMake](https://cmake.org/) · [Ninja](https://ninja-build.org/) · [PyInstaller](https://github.com/pyinstaller/pyinstaller)

## 权利与二次分发

项目权属明确的原创控制端、文案和界面实现，未经权利人书面许可禁止商业使用。复制、修改和二次分发请依照适用文件的授权。[原创部分版权声明](AppleCast-LICENSE.txt)。

修改后的 UxPlay 引擎适用上游 GPL。分发其二进制时应保留版权、许可证和修改说明，并按适用条款提供与二进制匹配的完整对应源码和构建脚本。接收者可以依据 GPL 收费再分发。其余组件分别遵守各自许可。[GNU GPL v3](https://www.gnu.org/licenses/gpl-3.0.html)。

项目现有资料未提供可核验的专利号、授权地区或权利要求。上述设计说明描述具体软件实现。
