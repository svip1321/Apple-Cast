# Apple Cast v2.0.3 MSI build notes

The published MSI directly packages the current `main.pyw` (Python 3.15.2 x64, pywebview 6.2.1 and PyInstaller 6.22.3), HTML/CSS/JS resources, the C++ native window library and the current UxPlay/GStreamer and AirDrop components. The old C# controller/backend belongs to v2.0.2. The source files above are the original development versions. `staging.patch` records the actual MSI-only changes: frozen applications use per-user LocalAppData; the MSI audit checks the current pywebview/native Chrome payload; verification operates on the isolated build workspace.

## Build and verification

1. Create a disposable Windows x64 build workspace, with a `source` copy of this repository and a sibling `temp` directory. Do not work on a live checkout or copy data, user identities, browser profiles or private keys.
2. From the copied source, run `git apply --ignore-space-change packaging/msi-v2.0.3/staging.patch`. Obtain the compatible external runtime components listed by `tools/setup-airdrop.ps1` and the existing engine build documentation. The runtime components are not all stored in Git. Use the actual UxPlay source under `runtime/source/uxplay-candidate` and shared headers under `native_chrome` (keep their repository-relative paths).
3. Build the x64 native DLL using `native_chrome/build.py` and create the folder build using `build_win_exe.bat` (in the independent copy only). The original build script also creates a portable wrapper; that wrapper is not included in the MSI. Use the folder-build payload, and review the file list against the versioned manifest. The release used the existing current compiled DLL and UxPlay engine, with three embedded compiler source-path strings in the engine's read-only data section normalized to relative source names; executable code sections were unchanged. Reproducible builds should use relative compiler source paths in the first place.
4. Use official WiX 3.14.1 command-line binaries and the patched `tools/build_msi.py --payload <folder-build> --wix-bin <wix-tools> --version 2.0.3 --data-contract localappdata-v1 --output <isolated-base>`. Apply `tools/localize_msi.py` using `tools/wix-ui-translations.json` to produce the seven-language release. Run patched `tools/verify_msi.py <msi> <manifest> --extract` and `tools/verify_msi_ui.py <msi>` from the isolated build.
5. Keep runtime user configuration and installed AirDrop drivers separate. Do not include a populated `data` directory. Confirm the release's MSI SHA-256 and each extracted program file before publication.

## Verified artifact

- `AppleCast-2.0.3-x64.msi`: 165,584,896 bytes; SHA-256 `8ed024909ced5115c497d12c39af1e7e330411645db2a56fa35e38d9c4560692`.
- 1,131 installed files matched the manifest after administrative extraction. Seven language routes, path defaults and fallback, shortcuts and interactive uninstaller were checked.
- The real packaged application exposed all 31 required interfaces. Four local AirPlay and two AirDrop service start/stop cycles passed; 67 source regressions passed, including real-engine bidirectional localhost transfers. A physical iPhone wireless transfer and actual mirrored audio/video have not yet been tested on this build.

Third-party licenses and corresponding source notices remain in their original locations. See the project license and [upstream components](../../COMPONENTS.md).
