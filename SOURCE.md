# Apple Cast 2.0.5 source layout

- apple_cast/: receiver, AirDrop integration, UI, translations, and application logic.
- native_chrome/: current C++ window controls, composition headers and x64 DLL build entry.
- native_host/: historical v2.0.2 C# WinForms host, bridge and worker retained for reference.
- tools/: engine setup, MSI construction, localization, and verification.
- tests/: automated AirDrop logic, discovery, bidirectional loopback and recovery tests.
- packaging/msi-v2.0.5/: isolated distribution patch, audited MSI manifest, engine build-path sanitization record, scoped upgrade shutdown source, upgrade verification and reproducibility notes.
- runtime/source/uxplay-candidate/: modified UxPlay engine source and original upstream licenses.
- runtime/airdrop/: component notices, driver configuration and upstream reference; acquire release-compatible runtime binaries independently from upstream. See the runtime README and tools/setup-airdrop.ps1.

No local user configuration, session files, credentials, logs, cache, installed drivers or compiled third-party runtime binaries are tracked. Application assets intentionally displayed publicly in the original distribution are part of the UI source.

The v2.0.5 installer is based on `main.pyw`, pywebview/WebView2 and `native_chrome`; the MSI-only data-directory adjustments are recorded separately rather than replacing the developer source. See [build notes](packaging/msi-v2.0.5/README.md).

Build requirements and steps: [INSTALL-MSI.md](INSTALL-MSI.md) and [README](README.md). The included standard WiX dialog translation tables were extracted from WiX Toolset 3.14.1; upstream terms apply. Some externally supplied runtime components must be acquired before packaging; the repository is not a standalone binary distribution. See [AppleCast-LICENSE.txt](AppleCast-LICENSE.txt) and component-specific licenses.
