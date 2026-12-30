# Apple Cast v2.0.5 MSI hotfix build notes

The MSI directly packages the current `main.pyw` (Python 3.15 x64, pywebview 6.2.1, PyInstaller 6.22.3), web UI, freshly compiled native C++ window DLL, and the developer's latest staged UxPlay/GStreamer engine (`uxplay-animated.next`, deployed as `uxplay-animated.exe`). The NekoDrop runtime and AirDrop configuration remain separate. Original application source is unmodified by the packaging process.

## Build
1. Use a disposable Windows x64 build directory holding a `source` copy of this repository and sibling `temp` directory. Never package a live checkout, user data, cache, credentials, or installed drivers.
2. In the source copy apply `git apply --ignore-space-change packaging/msi-v2.0.5/staging.patch`. Acquire compatible runtime dependencies independently; build current UxPlay corresponding source from `runtime/source/uxplay-candidate`, including the native window-control headers at their original repository-relative locations.
3. Compile the native DLL using `native_chrome/build.py` and run the folder-build procedure (`build_win_exe.bat` in the independent copy only). The runtime build selects a staged `.next` engine when present. The portable wrapper is not included in the MSI. Build UxPlay with relative compiler source paths to prevent embedding personal filesystem paths; the release normalized three read-only compiler path strings without changing executable sections.
4. Compile `packaging/msi-v2.0.5/StopInstalledCast.cs` using the .NET Framework x64 compiler into the build workspace beside `source` as `StopInstalledCast.exe` (no TEST definition):
   ```bat
   "%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /debug- /r:System.ServiceProcess.dll /out:..\StopInstalledCast.exe packaging\msi-v2.0.5\StopInstalledCast.cs
   ```
5. Use WiX Toolset 3.14.1: `py -3.15 -B tools/build_msi.py --payload <folder-build> --wix-bin <wix-tools> --version 2.0.5 --data-contract localappdata-v1 --output <isolated-base>`. Apply `tools/localize_msi.py` with `tools/wix-ui-translations.json`, then verify via `tools/verify_msi.py <msi> <manifest> --extract` and `tools/verify_msi_ui.py <msi>`.
6. The installer uses the existing MSI upgrade family, native component lookup for the previous installation path, and a scoped close action before InstallValidate. The helper targets only executable paths associated with the registered old MSI. The optional NekoDrop service is stopped, never installed/deleted/reconfigured by the main MSI. Running sessions may be interrupted. User data stays in LocalAppData.

## Verified artifact

- `AppleCast-2.0.5-x64.msi`: 165,588,992 bytes; SHA-256 `a8e1dd73a32ef289b92bf5c6796055db41ceb6bb50eb508bd05fa577d4a7462c`.
- 1,131 extracted program files matched the manifest; seven installer language routes, English fallback, shortcuts and interactive uninstaller checked.
- 31 packaged APIs, 67 source regressions, four local AirPlay and two local AirDrop service cycles passed. The first rapid window transition test failed to minimize; a repeat after allowing the window transition to settle passed. Actual Windows 11 and iPhone device acceptance is not claimed by this packaging verification.
- Upgrade IDs from 2.0.1 through 2.0.4 match; native MSI AppSearch directory lookup and simulated previous custom directory restoration checked. The process-close fixture terminated three scoped processes and preserved two unrelated same-name processes. No actual upgrade installation was performed on the developer machine.
- Developer-reported engine checks: 15 H.265 and 6 H.264 starts with output; two simulated sleep recoveries with 60 frames each. These are separate from the installer checks.

Third-party notices and corresponding source remain in the repository; see [COMPONENTS.md](../../COMPONENTS.md) and the project license.
