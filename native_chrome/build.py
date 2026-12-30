"""Rebuild the local Win32 caption DLL with x64 Visual C++ and the Windows SDK."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
DLL = HERE.parent / "apple_cast" / "AppleCastChrome.dll"


def newest(paths):
    return max(paths, key=lambda path: tuple(int(v) for v in path.name.split(".")), default=None)


def toolchain():
    # Also support a side-by-side Build Tools installation on another Windows drive.
    roots = [Path(os.environ["ProgramFiles(x86)"]), Path(os.environ["ProgramFiles"])]
    if Path("D:/Program Files (x86)").is_dir():
        roots.append(Path("D:/Program Files (x86)"))
    installs = []
    where = roots[0] / "Microsoft Visual Studio/Installer/vswhere.exe"
    if where.is_file():
        found = subprocess.check_output([where, "-latest", "-products", "*", "-requires",
            "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath",
            "-utf8"], encoding="utf-8").strip()
        if found:
            installs.append(Path(found))
    for base in roots:
        installs.extend((base / "Microsoft Visual Studio").glob("*/*"))
    for install in installs:
        vc = newest(p for p in (install / "VC/Tools/MSVC").glob("[0-9]*")
                    if (p / "bin/Hostx64/x64/cl.exe").is_file())
        if not vc:
            continue
        for base in roots:
            kits = base / "Windows Kits/10"
            sdk = newest(p for p in (kits / "Include").glob("10.*") if (p / "um/dcomp.h").is_file()
                         and (kits / "Lib" / p.name / "um/x64/dcomp.lib").is_file())
            if sdk:
                return vc, sdk, kits / "Lib" / sdk.name
    raise RuntimeError("AppleCastChrome requires Visual C++ x64 Build Tools and the Windows 10/11 SDK.")


def build(output=DLL):
    vc, sdk, libs = toolchain()
    env = os.environ.copy()
    env["INCLUDE"] = os.pathsep.join(map(str, (vc / "include", sdk / "ucrt", sdk / "shared", sdk / "um", sdk / "winrt")))
    env["LIB"] = os.pathsep.join(map(str, (vc / "lib/x64", libs / "ucrt/x64", libs / "um/x64")))
    with tempfile.TemporaryDirectory(prefix="cast-chrome-", dir=output.parent) as temp:
        subprocess.run([vc / "bin/Hostx64/x64/cl.exe", "/nologo", "/std:c++20", "/EHsc",
                        "/utf-8", "/O2", "/MT", "/W4", "/LD", "/DUNICODE", "/D_UNICODE",
                        "/DNOMINMAX", "/D_WIN32_WINNT=0x0A00", HERE / "chrome.cpp",
                        "/link", "/Brepro", "/OUT:" + output.name, "gdi32.lib", "dwmapi.lib"],
                       env=env, cwd=temp, check=True)
        # On Windows, a file moved out of Python's private temporary directory
        # keeps its owner-only ACL. Copy to a sibling first to inherit the app ACL.
        staged = output.with_name(Path(temp).name + ".dll")
        try:
            shutil.copyfile(Path(temp) / output.name, staged)
            staged.replace(output)
        finally:
            staged.unlink(missing_ok=True)
    return output


if __name__ == "__main__":
    print(build())
