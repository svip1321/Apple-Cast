# Apple Cast 2.0.2 source layout

- apple_cast/: receiver, AirDrop integration, UI, translations, and application logic.
- native_host/: C# WinForms WebView2 host, native bridge, Python worker and build entry.
- tools/: engine setup, MSI construction, localization, and verification.
- tests/: automated AirDrop logic and recovery tests.
- runtime/source/uxplay-candidate/: modified UxPlay engine source and original upstream licenses.
- runtime/airdrop/: component notices, driver configuration and upstream reference; acquire release-compatible runtime binaries independently from upstream. See the runtime README and tools/setup-airdrop.ps1.

No local user configuration, session files, credentials, logs, cache, installed drivers or compiled third-party runtime binaries are tracked. Application assets intentionally displayed publicly in the original distribution are part of the UI source.

Build requirements and steps: [INSTALL-MSI.md](INSTALL-MSI.md) and [README](README.md). The included standard WiX dialog translation tables were extracted from WiX Toolset 3.14.1; upstream terms apply. Some externally supplied runtime components must be acquired before packaging; the repository is not a standalone binary distribution. See [AppleCast-LICENSE.txt](AppleCast-LICENSE.txt) and component-specific licenses.
