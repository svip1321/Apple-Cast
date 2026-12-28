"""Verify an Apple Cast MSI against its generated payload manifest.
Uses read-only MSI database and administrative-image extraction (no app installation).
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

MSI=C.WinDLL("msi")
H=W.UINT
def bind(name, argtypes, restype):
    fun=getattr(MSI,name)
    fun.argtypes=argtypes;fun.restype=restype
    return fun
open_db=bind("MsiOpenDatabaseW",[W.LPCWSTR,C.c_void_p,C.POINTER(H)],W.UINT)
open_view=bind("MsiDatabaseOpenViewW",[H,W.LPCWSTR,C.POINTER(H)],W.UINT)
execute=bind("MsiViewExecute",[H,H],W.UINT)
fetch=bind("MsiViewFetch",[H,C.POINTER(H)],W.UINT)
get_string=bind("MsiRecordGetStringW",[H,W.UINT,W.LPWSTR,C.POINTER(W.DWORD)],W.UINT)
fields=bind("MsiRecordGetFieldCount",[H],W.UINT)
close=bind("MsiCloseHandle",[H],W.UINT)
def must(code):
    if code: raise RuntimeError(f"Windows Installer API returned {code}")
def query(db,sql):
    vh=H()
    must(open_view(db,sql,C.byref(vh)))
    try:
        must(execute(vh,0))
        result=[]
        while True:
            rec=H()
            ret=fetch(vh,C.byref(rec))
            if ret==259: break
            must(ret)
            try:
                row=[]
                for i in range(1,fields(rec)+1):
                    size=W.DWORD(32768)
                    buf=C.create_unicode_buffer(size.value)
                    must(get_string(rec,i,buf,C.byref(size)))
                    row.append(buf.value)
                result.append(row)
            finally: close(rec)
        return result
    finally: close(vh)
def verify_tables(msi, manifest):
    db=H()
    must(open_db(str(msi),None,C.byref(db)))
    try:
        tables={x[0] for x in query(db,"SELECT `Name` FROM `_Tables`")}
        props=dict(query(db,"SELECT `Property`,`Value` FROM `Property`"))
        assert props.get("ProductVersion")==manifest["version"], props
        assert props.get("ALLUSERS")=="1"
        assert props.get("WIXUI_INSTALLDIR")=="INSTALLFOLDER"
        rows=query(db,"SELECT `File`,`FileName` FROM `File`")
        assert len(rows)==len(manifest["files"]),(len(rows),len(manifest["files"]))
        assert not ({"ServiceInstall","ServiceControl","MsiDriverPackages"} & tables),"Installer must not install services/drivers"
        if "product_code" in manifest:
            assert props["ProductCode"]==manifest["product_code"], "ProductCode mismatch"
            file_names={r[1].rsplit("|",1)[-1]:r[0] for r in rows}
            assert "uninstall.exe" in file_names
            links=query(db,"SELECT * FROM `Shortcut`")
            assert len(links)==2,links
            byid={r[0]:r for r in links}
            assert byid["AppleCastStart"][1]=="ProgramMenuFolder"
            assert byid["AppleCastDesktop"][1]=="DesktopFolder"
            assert all(r[4]=="[INSTALLFOLDER]AppleCast.exe" and r[11]=="INSTALLFOLDER" for r in links),links
            dirs={r[0]:r for r in query(db,"SELECT * FROM `Directory`")}
            assert dirs["DesktopFolder"][1]=="TARGETDIR" and dirs["ProgramMenuFolder"][1]=="TARGETDIR"
            components={r[0]:r for r in query(db,"SELECT * FROM `Component`")}
            assert len({r[3] for r in links})==1
            component=components[links[0][3]]
            assert component[2]=="INSTALLFOLDER" and int(component[3])&4
            registry={r[0]:r for r in query(db,"SELECT * FROM `Registry`")}
            assert registry[component[5]][1]=="-1", "HKLM machine-wide shortcut keypath"
            assert all("LocalAppData" not in str(r) and "AppDataFolder" not in str(r) for r in dirs.values())
            actions={r[0]:r for r in query(db,"SELECT * FROM `InstallExecuteSequence`")}
            assert int(actions["InstallInitialize"][2]) < int(actions["RemoveExistingProducts"][2]) < int(actions["InstallFiles"][2])
            assert "RemoveShortcuts" in actions and "CreateShortcuts" in actions
            upgrade=query(db,"SELECT * FROM `Upgrade`")
            previous=[r for r in upgrade if r[-1]=="WIX_UPGRADE_DETECTED"]
            assert len(previous)==1 and previous[0][2]==manifest["version"] and not(int(previous[0][4])&0x200)
            print("Shortcut table: public desktop and Start menu (non-advertised; MSI removal); x64 uninstall File row; standard major upgrade.")

        if "CustomAction" in tables:
            actions=query(db,"SELECT `Action`,`Type` FROM `CustomAction`")
            assert all(a[0].startswith("WixUI") or
                       ("ui_languages" in manifest and a[0].startswith("ACSetLang_") and a[1]=="51")
                       for a in actions),actions
            print("UI-only custom actions:",actions)
        print("MSI database: ProductVersion",props["ProductVersion"],"files",len(rows),"perMachine, WiX directory dialog")
    finally: close(db)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("msi",type=Path)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("--extract",action="store_true",help="Verify every extracted program file by SHA-256")
    opts=ap.parse_args()
    msi=opts.msi.resolve(strict=True)
    manifest=json.loads(opts.manifest.read_text(encoding="utf-8"))
    assert msi.stat().st_size==manifest["msi_bytes"] and digest(msi)==manifest["msi_sha256"],"MSI hash mismatch"
    verify_tables(msi,manifest)
    if opts.extract:
        parent=Path(__file__).resolve().parents[1]/"cache"/"msi_work"
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="verify-admin-",dir=parent) as work:
            work=Path(work).resolve()
            assert parent.resolve() in work.parents
            target=work/"image"
            cmd=[str(Path(os.environ["SystemRoot"])/"System32/msiexec.exe"),
                 "/a",str(msi),"/qn","/norestart",f"TARGETDIR={target}","/l*v",str(work/"admin.log")]
            ret=subprocess.run(cmd,timeout=600).returncode
            if ret!=0:
                print((work/"admin.log").read_text(encoding="utf-16",errors="replace")[-4000:] if (work/"admin.log").exists() else "No install log")
                raise RuntimeError(f"Administrative extraction failed: {ret}")
            roots=[f.parent for f in target.rglob("AppleCast.exe") if (f.parent/"components").is_dir()]
            assert len(roots)==1,roots
            image=roots[0]
            actual={f.relative_to(image).as_posix():{"bytes":f.stat().st_size,"sha256":digest(f)}
                    for f in image.rglob("*") if f.is_file()}
            assert actual==manifest["files"],"No exact payload match. Missing or extra: "+str(set(actual)^set(manifest["files"]))
            if "product_code" in manifest:
                exe=image/"uninstall.exe"
                binary=exe.read_bytes()
                pe=int.from_bytes(binary[60:64],"little")
                assert binary[:2]==b"MZ" and binary[pe:pe+4]==b"PE\x00\x00"
                assert int.from_bytes(binary[pe+4:pe+6],"little")==0x8664
                assert ("/x "+manifest["product_code"]).encode("utf-16-le") in binary
                assert "/quiet".encode("utf-16-le") not in binary
                print("Uninstall entry: x64 PE, exact interactive msiexec /x ProductCode.")
            print("Administrative image exact SHA-256/size verification:",len(actual),"files")
    print("MSI validation passed. No application installed and no runtime data written.")

if __name__=="__main__": main()
