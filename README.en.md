<p align="center"><img src="apple_cast_logo_n.png" alt="Apple Cast" width="112"></p>

# Apple Cast · Wireless screen mirroring for Windows

[简体中文](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**AirPlay screen mirroring and audio reception for Windows, plus optional experimental bidirectional AirDrop.** A local control panel coordinates a separate media engine and file-transfer manager.

> Current release **v2.0.5**; previous releases v2.0.3, v2.0.2 and v1.0.1 (formerly v2026.12.04). [v2.0.5 Release](https://github.com/svip1321/Apple-Cast/releases/tag/v2.0.5)

### v2.0.5 · Windows 11 compatibility hotfix (2026-12-30)

- **Window input:** Addresses an unresponsive keyboard and mouse in visible windows on affected Windows 11 systems by reverting the layered rounded-window approach suspected of interfering with input and focus. Keeps the traffic-light controls and their animations.
- **Mirroring:** Restores the GStreamer decoder output on reconnection after screen sleep; fixes the transparent drag layer obscuring window controls, uses a normal arrow cursor, and retains corner resizing.
- **In-place upgrades:** Detects versions 2.0.1–2.0.4 and the existing install path; closes old app/mirroring processes and stops the existing optional AirDrop service before replacing files. Preserves user data and does not install drivers automatically.
- **Compatibility and validation:** Picture quality, audio/video latency settings and AirDrop improvements are unchanged. Developer-reported checks include 15 H.265 and 6 H.264 starts, plus two simulated sleep recoveries producing 60 frames each. The MSI passed 67 regressions, six local service cycles and 1,131 extracted-file checks; physical Windows 11/iPhone wireless acceptance remains to be confirmed.

### v2.0.3 · Window, AirPlay and AirDrop updates (2026-12-30)

- **Native window and interaction:** packages the current `main.pyw` with Python, pywebview (WebView2) and the C++ native window component, preserving the existing HTML/CSS/JS. The traditional title bar is replaced by custom upper-right close, minimise and maximise/restore controls with hover feedback. Dragging, resizing, themes and high-DPI handling remain; Windows 10 uses the compatibility path.
- **AirPlay engine:** includes the current UxPlay/GStreamer engine and its updated native mirroring window controls. CPU/GPU decoding, 1080p/1440p/2160p options, H.264/H.265, WASAPI and lossless audio remain available. Receiver start/stop, local RTSP response, device enumeration and process cleanup were checked; actual quality and latency depend on hardware and network.
- **AirDrop:** retains the NekoDrop engine and integrates fixes in its surrounding discovery, refresh, BLE/link recovery, send/receive deadlines, late receipts, cancellation and task cleanup logic. Optional AirDrop drivers/services remain separately configured; the main MSI never installs them automatically. Hardware compatibility varies.
- **Installation and validation:** seven installer languages with English fallback, desktop and Start shortcuts, uninstall entry, installation directory handling and per-user data isolation remain. All 31 bridge interfaces were present; four local AirPlay and two AirDrop service start/stop rounds, 67 regression tests including real-engine bidirectional loopback transfers, and exact extraction of 1,131 installed files passed. Wireless iPhone audio/video and bidirectional AirDrop on this build have not yet been validated on a physical peer.

> The v2.0.2 architecture and build documentation below remains historical reference. See [source layout](SOURCE.md) and the [v2.0.5 MSI build notes](packaging/msi-v2.0.5/README.md) for the current implementation.

**2.0.2 installation update:** restores the original 1200×720 logical window size, applying DPI only to physical pixels without changing WebView layout or video aspect ratio. The MSI first offers seven languages, preselects a supported system default or English, and allows manual selection. It creates desktop and Start menu shortcuts and installs `uninstall.exe`, which invokes standard interactive Windows Installer removal while retaining per-user data; AirDrop drivers remain separately managed. System-level prompts/UAC and window rounding are controlled by Windows.

Directory rule: selecting `C:\TEMP` installs into `C:\TEMP\Apple Cast`; if the final folder is already named Apple Cast, it is used directly.

## 1. What's new

| Area | Earlier baseline | New source |
|---|---|---|
| AirPlay | Wireless mirroring and audio | Three reception modes; negotiated video size and codec diagnostics |
| AirDrop | Not described in the earlier public release | Optional send/receive, nearby discovery, native file picker and drag-and-drop, progress, cancellation and verified completion receipts |
| Devices | GPU-priority and CPU decoding, default audio | Enumerates available GPU decoders and WASAPI endpoints; refresh and availability checks |
| Interface | Local panel and independent video window | Seven languages, light/dark/system themes, animated accordions, corners, spring transitions, confirmation cards and transfer rings |
| Distribution | Folder-based application | Folder build and verified self-extracting single EXE, persistent local configuration |
| Reliability | Service control and log | Process cleanup, backed-up settings, stage diagnostics, optional AirDrop check/update/uninstall |

AirPlay is network-based: Ethernet on the PC is supported when both devices share a reachable LAN. This is **not** USB mirroring, remote touchscreen or mouse/keyboard control. AirDrop is experimental and needs compatible hardware. Fixed 120 fps, zero delay, every resolution and DRM-protected content are not guaranteed.

## 2. Requirements and compatibility

- Windows 10/11 x64; packaged application requires .NET Framework 4.8 and [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/), not a separate Python installation.
- Base mirroring was tested with iOS 27 and Windows 10/11. Other iOS versions and iPadOS/macOS senders are not comprehensively tested.
- Standard AirPlay needs a mutually reachable LAN with device discovery. The PC can use Ethernet or Wi-Fi; no Bluetooth or AirDrop driver installation is needed.
- Direct3D H.264/H.265 hardware decoders and a functioning audio endpoint are recommended; CPU decoding is a fallback.
- Experimental AirDrop: Windows x64 build 19041 or later, PCI Ethernet interface with default gateway, compatible idle PCIe/USB wireless adapter and BLE advertising for active discovery. See [NekoDrop v3.7.4](https://github.com/zheznanohana/nekodrop/releases/tag/v3.7.4).

## 3. Install and start

1. Obtain the complete package from a trusted source. Extract the folder build entirely and run `AppleCast.exe` beside `components/`, `runtime/`, `tools/`, `licenses/` and an empty `data/`; do not copy the EXE alone. The `portable/` subfolder is optional for this edition.
2. For the single-file edition, copy only `win_exe/portable/AppleCast.exe`. On first launch it extracts and verifies files under `%LOCALAPPDATA%\Apple Cast\packages`. Future launches reuse that version; settings and device identity stay in `%LOCALAPPDATA%\Apple Cast\data`. Ensure free space; after exiting you may remove unused version folders, but retain data.
3. If WebView2 is missing, install Microsoft's x64 Evergreen Runtime using the prompt. If Windows 11 Smart App Control blocks unsigned components, prefer a trusted signed build or administrator review rather than disabling system-wide protections.
4. Standard AirPlay works without AirDrop setup. File transfer requires separate explicit per-PC configuration.

**New MSI (2.0.5):** obtain the matching installer, select the installation directory (default C:\Program Files\Apple Cast), launch from Start and uninstall through Windows Settings. Per-user settings, logs and WebView2 cache remain under %LOCALAPPDATA%\Apple Cast\data. The MSI does not automatically install AirDrop drivers; follow Section 7 and the [MSI installation guide](INSTALL-MSI.md). An unsigned test build is not a Store-certified submission.

## 4. Connect an Apple device

| Mode | Sender action | PC result |
|---|---|---|
| Screen Mirroring | Control Center → Screen Mirroring → receiver name | Independent video window and accompanying audio |
| Lossless Audio · ALAC | Music playback card → AirPlay audio output → receiver name | Audio only; check negotiated codec |
| Adaptive (default) | Either entry point | Waits for either kind of session |

1. Join the same reachable LAN. Open Apple Cast, enter a recognizable receiver name (1–50 UTF-8 bytes; no double quote, leading hyphen or trailing backslash).
2. Select mode, quality, decoder and audio output; click Start Receiving. Allow receiver access only on a trusted private network if Windows Firewall prompts.
3. On iPhone/iPad, select the receiver from Screen Mirroring or the music card's AirPlay audio list. A Mac may use Control Center or audio output; its compatibility is not fully tested.
4. Check Actual Received, codec and hardware status in the log. Requested settings are not measured results.
5. Disconnect on the sender to wait for another connection. To change mode or quality, stop, adjust, restart, then reconnect.
6. Stop Receiving or close the mirroring window to stop the session/process. Closing the panel prompts for confirmation. A duplicate launch shows an existing-instance notice.

## 5. Video, audio and window options

| Option | Request or effect |
|---|---|
| 1080p | 1920×1080 @ 60 fps, compatibility fallback |
| 1440p (default) | 2560×1440 @ 60 fps, requests HEVC |
| 2160p | 3840×2160 @ 60 fps, requests HEVC |
| Automatic GPU / selected GPU | Hardware decoder preference, enumerated supported devices |
| CPU multi-thread | Software decoding fallback |
| WASAPI (default) | System default or selected enumerated endpoint; low-latency option |
| DirectSound / Auto | Alternate audio sinks |
| Audio compatibility | Plays without waiting for sender timestamps; may affect A/V sync |

Actual dimensions and rate depend on sender negotiation, codec, GPU and network. `ALAC 44100/16/2` in the log indicates 44.1 kHz, 16-bit stereo Apple Lossless for that session. Mirror audio may be AAC-ELD; lossless and bit-perfect output are not universally guaranteed.

The control panel starts at 1200×720, minimum 460×560. The modified engine displays a separate aspect-ratio video window with in-place fades. Drag the picture to move it, drag inside a corner to resize proportionally, and hover at the top for fullscreen/restore, minimize and close. Fullscreen restores the earlier size and position. Choose default, iPhone-style or adaptive corners in Additional Options where supported. Portrait/landscape follows actual video; reduced-motion settings affect customized transitions.

## 6. Interface and original interaction design

- Seven interface languages: Simplified Chinese, English, German, Spanish, French, Japanese and Korean. Switch in Interface Language. Light, dark and system-following themes.
- Unified accordion interaction for quality, acceleration, AirDrop, audio, language, theme and extras, with scrolling into view.
- Project-specific layout, cards, typography, palette, icon interaction, spring curves and coordinated transitions. Motion keyframes are passed to the browser renderer rather than driving every frame through Python. Performance depends on measurement, not a guaranteed refresh rate.
- Hardware status remains at the top of logs; transient notices dismiss automatically; exit confirmation is modal. AirDrop has device cards, truthful progress rings, waiting/cancellation states and a local-only avatar that does not replace iPhone contact photos.

## 7. Experimental AirDrop: setup, send and receive

Keep AirDrop off if not needed; **ordinary AirPlay never requires wireless-driver installation**. The complete source/package contains the detailed hardware guide at `runtime/airdrop/README.md`.

1. Connect the PC by Ethernet, confirm connectivity, disconnect Wi-Fi connections but leave a compatible idle WLAN adapter enabled. Turn on PC Bluetooth and iPhone Wi-Fi/Bluetooth. Keep the original WLAN driver; do not overwrite existing NekoDrop settings or services; obtain your administrator's consent on managed PCs.
2. Stop reception → AirDrop → Check and Configure, or run `tools/AirDrop.cmd`. Menu: **3** read-only check, **1** install, **4** update, **2** uninstall, **0** exit. Exit Apple Cast and NekoDrop before installing/updating; review changes, confirm Y and UAC.
3. Open Apple Cast, enable AirDrop, Start Receiving. Service runs on demand; if incompatible, disable AirDrop and use ordinary mirroring. Stopping requests restoration of the wireless adapter.
4. **Receive on Windows:** click the round AirDrop icon beside Connect Devices, choose the destination (desktop by default), on iPhone select file/photo → Share → AirDrop → PC, then verify sender and accept on PC. Open the receiving folder; old files are not moved automatically.
5. **Send to iPhone:** unlock iPhone and, if appropriate, enable Everyone for 10 Minutes temporarily. In the panel select or drop 1–100 ordinary files, review filenames, click a genuine discovered device, and confirm on the phone. Rings represent progress; completion requires a genuine receipt. Closing the panel does not cancel submitted work.
6. Refresh becomes Cancel Send while sending; it affects only that outgoing request. Re-select reachable peers after completion/decline. No automatic resend. Connection/offer timeout 60 s, upload idle 45 s, final receipt 135 s, followed by 5 s cancellation grace. Check recipient files before resending when completion is unconfirmed.
7. Incoming offers require confirmation by default. Optional remembering is limited to the current session, after successful save, using link-local address/name/model; it does not authenticate the sender and can be impersonated. Use only in trusted surroundings. Forget, disconnect or stop clears the memory; URL offers still require confirmation.

Setup installs NekoDropService, driver and a local signing certificate, validates components by SHA-256, and limits firewall access to designated IPv6 link-local addresses and engine ports. A locally trusted signature is not a manufacturer signature. The configuration tool restores the adapter and removes its recorded service, proxy driver, firewall rules and certificate when uninstalling (menu 2, confirm Y). Saved files remain. Older driver installations may not be fully reversible. Never share another PC's private keys, certificates or identity data.

## 8. Troubleshooting

| Symptom | Check |
|---|---|
| Panel fails to start | x64 OS, WebView2 Runtime, complete package and startup diagnostics |
| Receiver not listed | Receiver running, reachable LAN, guest/AP isolation, mDNS and private-network firewall |
| Black screen/stutter/low actual resolution | Reconnect, try 1080p, CPU or alternate GPU, check HEVC and actual negotiated size |
| No audio | Correct endpoint and system volume; DirectSound/Auto or compatibility mode |
| Audio diagnostics | `first packet received` is packet reception; `decoded PCM reached the output pipeline` means decoded data entered output, not proof speakers played it |
| AirDrop receive works but discovery empty | BLE advertising, idle wireless adapter, iPhone visibility; leave Share → AirDrop open, choose only genuine discovered peers |
| BluetoothError(1) | Windows radio unavailable at the time, not proof of broken hardware |
| Missing final receipt | Verify recipient's saved files before retrying manually |

Report reproducible steps, OS/sender version, mode, GPU/network/audio settings and sanitized `data/receiver.log` at [Issues](https://github.com/svip1321/Apple-Cast/issues). Do not upload private files, serial numbers, credentials or complete data folders.

## 9. Build and run from complete source

64-bit CPython 3.13/3.14/3.15 is supported for source launch (project-recommended 3.15.2); packaging requires 3.15. Obtain the complete source and legally distributable runtime components if the public repository contains only a subset.

```bat
cd /d C:\Apple
py -3.15 -m pip install -r requirements.txt
tools\setup-engine.cmd
pyw -3.15 main.pyw
```

Keep Tcl/Tk and WebView2 available. An existing compatible UxPlay/GStreamer installation can be selected in configuration instead of reinstalling. Engine setup uses MSYS2 UCRT64, GStreamer and mDNS; the base is UxPlay 1.74 development commit `fbd040e70e754e01fa7e6df810fecd08b6484ada`. The modified engine is `uxplay-animated.exe`.

To build, prepare 64-bit Python 3.15, .NET Framework 4.8 C# compiler, complete runtime and packaging dependencies. Run `build_win_exe.bat`. PyInstaller onedir and the C# self-extracting launcher create `win_exe/AppleCast.exe` and `win_exe/portable/AppleCast.exe`; the build checks engine, AirDrop manifest, resources, licenses and layout. For v2.0.2, `native_host/build_native.py` builds the C# WinForms WebView2 host and Python receiver worker from the same UI resources, followed by `tools/build_msi.py` and `tools/verify_msi.py` for MSI packaging and extraction verification. See the [MSI installation guide](INSTALL-MSI.md). The preceding Python and EXE commands remain the legacy-host/development reference. Observe license obligations before distributing.

## 10. Architecture and files

```text
main.pyw                         Startup, single instance, errors
apple_cast/app.py                WebView2 hosting and window bridge
apple_cast/receiver.py           Receiver lifecycle, settings, logs
apple_cast/devices.py            GPU and WASAPI enumeration
apple_cast/airdrop.py            Optional service/engine integration
apple_cast/drop_transfers.py     Queue, receipt and local state
apple_cast/web/                  HTML, CSS, JS, themes, languages, motion
tools/                           Setup, checks, packaging
runtime/msys64/                  UxPlay/GStreamer runtime
runtime/airdrop/                 Experimental deployment and licenses
runtime/source/                  Engine sources/build materials (complete tree)
data/                            Local settings, logs, WebView2 profile
build_win_exe.py / .bat           Build entry points
AppleCast-LICENSE.txt            Original-work and third-party notices
```

v2.0.1 uses a C# WinForms native WebView2 host with unchanged HTML/CSS/JS, an asynchronous message bridge (`native_host/bridge.js`), and `AppleCastBackend.exe` (Python worker without pywebview/pythonnet), which manages the separate UxPlay/GStreamer engine. The older source entry uses pywebview 6.2.1. Rendering remains WebView2; the change does not itself guarantee any refresh rate. The optional NekoDrop/AWDL path is separate from AirPlay. Local settings are backed up; ship empty data, never personal identity data.

## 11. Original work, intellectual property and patent status

Copyright © 2026 Clumsy Fawn (粗糙的鹿包 / svip1321). Original contributions, where ownership is established:

| Category | Implementation |
|---|---|
| UI design | Original layout, visual hierarchy, cards, colors, copy, icons and interaction composition, not ownership of Apple's symbols or marks |
| Interaction | Spring paths, accordion/scroll transitions, notices and transfer-state rings |
| Receiver control | Device enumeration UI, session lifecycle, settings backups and diagnostic presentation |
| Video window | Custom window geometry, proportional resizing, corners and transitions based on the upstream engine; engine modifications remain under GPL |
| File transfer integration | Project-authored control panel, transfer state, timeout/cancellation/receipt logic, setup checks/recovery; upstream owns its protocols, code and drivers |
| Packaging/resources | Local verified extraction, version reuse and project resource integrity/recovery |

**Patent register:** the project materials provide no verifiable patent/application/publication numbers, jurisdiction, claims or legal status. No claim of pending, granted or exclusive patent protection is made. The list above describes original implementation only, not patent rights. A future verified entry should include title, applicant, jurisdiction, number, dates, status and official register link.

## 12. Upstream, licenses and distribution

| Project | Role | License |
|---|---|---|
| [UxPlay](https://github.com/FDH2/UxPlay) | AirPlay engine, modified for this project | GNU GPL v3 or applicable later version; see upstream notice |
| [GStreamer](https://gstreamer.freedesktop.org/) and plugins | Media pipeline | Component-specific licenses |
| [NekoDrop](https://github.com/zheznanohana/nekodrop) v3.7.4 | Experimental AirDrop | Upstream GPL-2.0 and component licenses |
| [pywebview](https://github.com/r0x0r/pywebview) / [CPython](https://www.python.org/) | Legacy host, SDK build dependency and Python worker runtime | Individual licenses |
| [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) | Rendering | Microsoft terms |
| [MSYS2](https://www.msys2.org/) / [PyInstaller](https://pyinstaller.org/) | Build and packaging | Individual licenses |

AWDL, drivers, firmware and GPUI have separate notices in `runtime/airdrop/licenses/` and package `licenses/`. See [Components](https://github.com/svip1321/Apple-Cast/blob/main/COMPONENTS.md). Distributors of modified UxPlay binaries must preserve notices and provide matching complete corresponding source and build scripts under GPL. Original controller code, graphics and assets are governed by [AppleCast-LICENSE.txt](AppleCast-LICENSE.txt); those restrictions do not override upstream GPL or other separate licenses. Apple, AirPlay, AirDrop, iPhone, iPad and Mac are their owners' trademarks. This project is not affiliated with, sponsored or endorsed by Apple Inc.

## 13. Credits and support

- [Clumsy Fawn (svip1321)](https://github.com/svip1321) · project author
- OpenAI Codex · AI coding assistance
- [GitHub](https://github.com/svip1321/Apple-Cast) · [Issues](https://github.com/svip1321/Apple-Cast/issues) · svip1321@gmail.com
