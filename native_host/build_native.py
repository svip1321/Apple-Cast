"""Build native Apple Cast v2.0.2 folder payload without touching old Win32 host.
Run with 64-bit Python 3.15, PyInstaller 6.22+, pywebview SDK DLL source.
The root app is C# WinForms + native WebView2; the backend is a console sidecar
started without a window and does not import pywebview or pythonnet.
"""
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import webview

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import build_win_exe as existing

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def run(cmd):
    subprocess.run([str(x) for x in cmd],cwd=ROOT,check=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--work',type=Path,required=True)
    args=parser.parse_args()
    work=args.work.resolve()
    if not work.is_relative_to(ROOT/'cache'/'native_work'):
        raise ValueError('Build in the isolated cache/native_work directory')
    if os.name!='nt' or sys.version_info[:2]!=(3,15) or struct.calcsize('P')!=8:raise RuntimeError('Requires Windows x64 Python 3.15')
    existing.verify_source(ROOT)
    work.mkdir(parents=True,exist_ok=True)
    dist=work/'dist'
    result=dist/'AppleCastBackend'
    if result.exists():raise FileExistsError('Choose a fresh work directory; previous build preserved')
    icon=work/'AppleCast.ico'
    existing.build_icon(ROOT/'apple_cast_logo_n.png',icon)
    run([sys.executable,'-m','PyInstaller','--clean','--onedir','--contents-directory','components','--console','--noupx','--name','AppleCastBackend','--icon',icon,'--distpath',dist,'--workpath',work/'build','--specpath',work,'--paths',ROOT,'--add-data',str(ROOT/'apple_cast/web')+':apple_cast/web','--add-data',str(ROOT/'apple_cast/feed/qr.py')+':apple_cast/feed','--add-data',str(ROOT/'apple_cast/feed/qr_data.py')+':apple_cast/feed',ROOT/'native_host/backend.py'])
    assert (result/'AppleCastBackend.exe').is_file()
    assert not (result/'components/webview').exists(),'Legacy UI unexpectedly bundled'
    lib=Path(webview.__file__).parent/'lib'
    for dll in ('Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll'):
        shutil.copy2(lib/dll,result/dll)
    shutil.copy2(lib/'runtimes/win-x64/native/WebView2Loader.dll',result/'WebView2Loader.dll')
    shutil.copy2(ROOT/'native_host/bridge.js',result/'components/apple_cast/native_bridge.js')
    for asset in (ROOT/'apple_cast/web').rglob('*'):
        if asset.is_file(): assert sha(asset)==sha(result/'components/apple_cast/web'/asset.relative_to(ROOT/'apple_cast/web'))
    existing.copy_runtime(ROOT,result)
    existing.embed_engine_icon(result/existing.RUNTIME/'bin'/existing.ENGINE,ROOT/'uxplay-animated.png',work)
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    run([csc,'/nologo','/target:winexe','/platform:x64','/optimize+','/utf8output','/out:'+str(result/'AppleCast.exe'),'/win32icon:'+str(icon),'/win32manifest:'+str(ROOT/'native_host/app.manifest'),'/r:System.dll','/r:System.Core.dll','/r:System.Drawing.dll','/r:System.Windows.Forms.dll','/r:System.Web.Extensions.dll','/r:'+str(result/'Microsoft.Web.WebView2.Core.dll'),'/r:'+str(result/'Microsoft.Web.WebView2.WinForms.dll'),ROOT/'native_host/AppleCastHost.cs'])
    assert not any((result/'data').iterdir()),'Payload data must remain empty'
    manifest={p.relative_to(result).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(result.rglob('*')) if p.is_file()}
    (work/'native-build-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Native folder payload:',result)
    print('Files:',len(manifest),'bytes:',sum(v['bytes'] for v in manifest.values()))
if __name__=='__main__':main()
