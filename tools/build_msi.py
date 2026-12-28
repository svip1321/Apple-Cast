"""Apple Cast traditional x64 MSI builder. Requires WiX 3.14.1 binaries.
Never run on developer source tree. Input must be a clean folder distribution.
The installer only deploys program files; user data belongs to the app.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = "http://schemas.microsoft.com/wix/2006/wi"
ET.register_namespace("", NS)
APP_NAMESPACE = uuid.UUID("259c69e0-0769-4deb-9ae4-d5003948d032")
ALLOWED_TOP = {"components", "runtime", "tools", "licenses"}
# Explicit native-host DLLs. Other root files still fail the audit. The source
# of these three binaries must be the verified Microsoft WebView2 SDK payload.
NATIVE_SDK = {"Microsoft.Web.WebView2.Core.dll",
              "Microsoft.Web.WebView2.WinForms.dll", "WebView2Loader.dll"}
NATIVE_WORKER = "AppleCastBackend.exe"
ALLOWED_ROOT = {"AppleCast.exe", NATIVE_WORKER} | NATIVE_SDK
# data and portable are intentionally not accepted into the cabinet.
SENSITIVE_NAMES = {
    "data", "airdrop-identity", "airdrop-options.json", "receiver.log",
    "receiver.log.previous", "settings.json", "settings.json.bak",
    "startup.log", "uxplay.rc", "video-window.json", "webview",
    "user data", "local storage", "session storage", "indexeddb", "cache",
    "cookies", "login data", "local state", "credentials", "credential",
    "privatekey", "private_key", "private-keys", "private_keys", "id_rsa",
    "id_ed25519", ".git", ".env", "secrets", "__pycache__", "crashpad",
}
# pywebview's installed Python library itself has a directory named webview.
# That one exact library root is code, not a Chromium profile.
SENSITIVE_EXT = {".log", ".pfx", ".p12", ".pem", ".key", ".cer", ".crt",
                 ".jks", ".keystore", ".kdbx", ".sqlite", ".sqlite3",
                 ".db", ".bak", ".tmp", ".dmp", ".pyc"}
RUNTIME_PREFIXES = (
    "runtime/msys64/ucrt64/bin/",
    "runtime/msys64/ucrt64/lib/gstreamer-1.0/",
    "runtime/msys64/ucrt64/libexec/gstreamer-1.0/",
    "runtime/msys64/ucrt64/share/gstreamer-1.0/",
    "runtime/msys64/ucrt64/share/gst-plugins-base/",
    "runtime/msys64/ucrt64/share/glib-2.0/schemas/",
    "runtime/msys64/ucrt64/share/licenses/",
    "runtime/airdrop/",
)
TOOL_NAMES = {"tools/AirDrop.cmd", "tools/setup-airdrop.ps1",
              "tools/check-airdrop.ps1", "tools/cards-airdrop.ps1"}

def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def id_for(prefix: str, rel: str) -> str:
    return prefix + hashlib.sha256(rel.casefold().encode("utf-8")).hexdigest()[:32]

def stable_guid(value: str) -> str:
    return str(uuid.uuid5(APP_NAMESPACE, value)).upper()

def element(parent, tag, **attrs):
    return ET.SubElement(parent, "{" + NS + "}" + tag, {k:str(v) for k,v in attrs.items()})

def audit_embedded_airdrop(root: Path, files):
    """Validate explicit component manifest, not an arbitrary runtime directory."""
    prefix="runtime/airdrop/"
    included={p[len(prefix):] for p in files if p.startswith(prefix)}
    if not included:
        if any(k in files for k in TOOL_NAMES):
            raise ValueError("AirDrop configuration tools have no matching runtime")
        return
    if not TOOL_NAMES.issubset(files):
        raise ValueError("Missing matching AirDrop deployment tools")
    text=(root/"tools/setup-airdrop.ps1").read_text("ascii")
    pairs=re.findall(r"^    '([^']+)' = '([A-F0-9]{64})'",text,re.M)
    hashes={path.replace("\\","/"):sha.lower() for path,sha in pairs}
    if not hashes or len(hashes)!=len(pairs):
        raise ValueError("Missing or duplicate AirDrop component manifest")
    allowed=set(hashes)|{"README.md","licenses/GPUI.md","licenses/GPUI-dependencies.csv"}
    allowed.update(x for x in included if x.startswith("licenses/") and
                   len(x.split("/"))==2 and x.endswith(".txt"))
    if included != allowed:
        raise ValueError(f"AirDrop distribution differs from manifest and notices: {included^allowed}")
    for name, sha in hashes.items():
        if files.get(prefix+name,{}).get("sha256")!=sha:
            raise ValueError(f"AirDrop component hash mismatch: {name}")

def audit_producer_identifiers(root: Path, files):
    """Defense in depth: detect this Windows account/path in raw shipped file bytes.
    This is not a substitute for a clean source build or reviewing embedded resources.
    """
    values=[os.environ.get("USERNAME",""),os.environ.get("USERPROFILE","")]
    # A short ASCII username can occur as arbitrary library code; scan the absolute
    # profile path in that case rather than treating such incidental text as private.
    if len(values[0])<4 and values[0].isascii():
        values.pop(0)
    markers={v.encode(codec,errors="ignore") for v in values if len(v)>2
             for codec in ("utf-8","utf-16-le","gb18030")}
    markers={m for m in markers if m}
    if not markers:
        return
    tail_size=max(map(len,markers))-1
    for rel in files:
        if any(m in rel.encode(codec,errors="ignore") for codec in ("utf-8","utf-16-le","gb18030") for m in markers):
            raise ValueError("Producer-specific identifier in payload filename")
        with (root/rel).open("rb") as stream:
            tail=b""
            while chunk:=stream.read(2*1024*1024):
                block=tail+chunk
                if any(m in block for m in markers):
                    raise ValueError(f"Producer-specific identifier in shipped program file: {rel}")
                tail=block[-tail_size:] if tail_size else b""

def audit_payload(root: Path, require_native=False):
    root = root.resolve(strict=True)
    if root == ROOT or root == ROOT / "data" or root == ROOT / "runtime":
        raise ValueError("Use a clean folder build, not developer source or user data.")
    if root.is_symlink() or root.is_junction():
        raise ValueError("Payload root must not be a reparse-point link")
    files = {}
    folded = set()
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        parts = p.relative_to(root).parts
        if p.is_symlink() or p.is_junction():
            raise ValueError(f"Reparse-point in payload: {rel}")
        if parts[0].lower() in ("data", "portable"):
            # It is unsafe even to silently skip populated user state in an input build.
            # A completely empty data directory is tolerated but not installed.
            if parts[0].lower() == "data" and p.is_file():
                raise ValueError(f"Developer data in payload: {rel}; prepare a new clean build.")
            continue
        if p.is_dir():
            continue
        if rel not in ALLOWED_ROOT and parts[0] not in ALLOWED_TOP:
            raise ValueError(f"Unexpected payload path: {rel}")
        if parts[0] == "runtime" and not rel.startswith(RUNTIME_PREFIXES):
            raise ValueError(f"Unexpected runtime path: {rel}")
        if parts[0] == "tools" and rel not in TOOL_NAMES:
            raise ValueError(f"Unexpected tool path: {rel}")
        for i, part in enumerate(parts):
            # the actual code library is not a stored WebView2 browser profile
            pywebview = i == 1 and parts[0] == "components" and part.lower() == "webview"
            if part.lower() in SENSITIVE_NAMES and not pywebview:
                raise ValueError(f"Sensitive/state path in payload: {rel}")
        if p.suffix.lower() in SENSITIVE_EXT:
            raise ValueError(f"Sensitive/state file in payload: {rel}")
        if rel.casefold() in folded:
            raise ValueError(f"Case-insensitive duplicate: {rel}")
        folded.add(rel.casefold())
        files[rel] = {"bytes": p.stat().st_size, "sha256": digest(p)}
    required = ("AppleCast.exe", "runtime/msys64/ucrt64/bin/uxplay-animated.exe",
                "licenses/AppleCast-LICENSE.txt", "licenses/UxPlay-LICENSE.txt")
    for rel in required:
        if rel not in files:
            raise ValueError(f"Missing required file: {rel}")
    if not any(r.startswith("components/") for r in files):
        raise ValueError("Missing application components")
    native=bool((NATIVE_SDK|{NATIVE_WORKER}).intersection(files))
    if require_native and not native:
        raise ValueError("Final MSI requires the verified native C# host and packaged Python worker")
    if native:
        mandatory=NATIVE_SDK|{NATIVE_WORKER,"components/apple_cast/native_bridge.js",
                              "components/apple_cast/web/index.html","components/base_library.zip"}
        if not mandatory.issubset(files):
            raise ValueError(f"Incomplete native-host payload: {sorted(mandatory-set(files))}")
        if not any(re.fullmatch(r"components/python3\d+\.dll",name,re.I) for name in files):
            raise ValueError("Packaged Python worker runtime missing")
        if any(name.lower().startswith("components/webview/") for name in files):
            raise ValueError("Legacy pywebview frontend is not allowed in the native distribution")
        for binary in NATIVE_SDK|{"AppleCast.exe",NATIVE_WORKER}:
            image=(root/binary).read_bytes()
            if len(image)<64 or image[:2]!=b"MZ":
                raise ValueError(f"Invalid native-host binary: {binary}")
            off=int.from_bytes(image[60:64],"little")
            if off+24>len(image) or image[off:off+4]!=b"PE\x00\x00":
                raise ValueError(f"Invalid PE header: {binary}")
            machine=int.from_bytes(image[off+4:off+6],"little")
            optional=off+24
            optional_magic=int.from_bytes(image[optional:optional+2],"little")
            clr_offset=optional+(112 if optional_magic==0x20b else 96)+14*8
            has_clr=(clr_offset+8<=len(image) and
                     int.from_bytes(image[clr_offset:clr_offset+4],"little")!=0)
            if binary in {"AppleCast.exe",NATIVE_WORKER,"WebView2Loader.dll"} and (
                    machine!=0x8664 or optional_magic!=0x20b):
                raise ValueError(f"x64 PE32+ required: {binary}")
            if binary=="AppleCast.exe" and not has_clr:
                raise ValueError("Root AppleCast.exe must be the compiled C# native host")
            if binary==NATIVE_WORKER and has_clr:
                raise ValueError("AppleCastBackend.exe must be the native PyInstaller worker")
    audit_embedded_airdrop(root,files)
    audit_producer_identifiers(root,files)
    return files

def write_rtf(source: Path, target: Path):
    # preserve the original project license (including CJK) in the MSI dialog
    chars = []
    for ch in source.read_text(encoding="utf-8-sig"):
        if ch == "\n":
            chars.append(r"\par " + "\n")
        elif ch in "\\{}":
            chars.append("\\" + ch)
        elif 32 <= ord(ch) <= 126:
            chars.append(ch)
        elif ch != "\r":
            for i in range(0,len(ch.encode("utf-16-le")),2):
                unit = int.from_bytes(ch.encode("utf-16-le")[i:i+2],"little")
                if unit > 32767:
                    unit -= 65536
                chars.append(r"\u" + str(unit) + "?")
    target.write_text(r"{\rtf1\ansi\deff0{\fonttbl{\f0 Segoe UI;}}\f0\fs20 " + "".join(chars) + "}", encoding="ascii")

def product_code(version, preview):
    return stable_guid(f"product:{'candidate' if preview else 'release'}:{version}")

def build_uninstaller(work: Path, version: str, preview: bool):
    # Compile our own tiny launcher outside the user's payload. No arbitrary
    # uninstall executable may enter from the payload directory.
    csc=Path(os.environ["SystemRoot"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if not csc.is_file():
        raise RuntimeError("The .NET Framework x64 C# compiler is required")
    guid="{"+product_code(version,preview)+"}"
    source=work/"Uninstall.cs"
    program=work/"uninstall.exe"
    source.write_text("""using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;
[assembly: AssemblyTitle("Apple Cast Uninstaller")]
[assembly: AssemblyProduct("Apple Cast")]
[assembly: AssemblyCompany("Clumsy Fawn")]
[assembly: AssemblyFileVersion("%s.0")]
[assembly: AssemblyVersion("%s.0")]
internal static class Uninstall {
    private const string ProductCode = "%s";
    [STAThread] private static int Main(string[] args) {
        if(args.Length!=0) return 2;
        try {
            string installer = Path.Combine(Environment.SystemDirectory, "msiexec.exe");
            var start = new ProcessStartInfo(installer, "/x " + ProductCode);
            start.UseShellExecute = true;
            // Windows Installer displays its normal interactive uninstall dialog.
            // Exit promptly so MSI can remove this executable itself.
            Process.Start(start);
            return 0;
        } catch(Exception error) {
            MessageBox.Show(error.Message, "Apple Cast Uninstaller",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
"""%(version,version,guid),encoding="utf-8")
    subprocess.run([str(csc),"/nologo","/target:winexe","/platform:x64","/optimize+",
                    "/debug-","/r:System.Windows.Forms.dll","/out:"+str(program),str(source)],
                   check=True,cwd=work)
    image=program.read_bytes()
    off=int.from_bytes(image[60:64],"little")
    if not (image[:2]==b"MZ" and image[off:off+4]==b"PE\x00\x00" and
            int.from_bytes(image[off+4:off+6],"little")==0x8664 and
            ("/x "+guid).encode("utf-16-le") in image and
            "/quiet".encode("utf-16-le") not in image):
        raise ValueError("Generated uninstall entry failed x64 / interactive ProductCode verification")
    audit_producer_identifiers(work,{"uninstall.exe":{}})
    return program

def make_wxs(root: Path, files, version: str, preview: bool, out: Path, license_rtf: Path,
             uninstall: Path):
    wix = ET.Element("{" + NS + "}Wix")
    flavor = "candidate" if preview else "release"
    name = "Apple Cast — Host Preview" if preview else "Apple Cast"
    # Separate preview product family so it cannot replace a genuine release.
    product = element(wix, "Product", Id=product_code(version,preview),
                      Name=name, Language="1033", Codepage="1252",
                      Manufacturer="Clumsy Fawn", Version=version,
                      UpgradeCode=stable_guid(f"upgrade:{flavor}"))
    element(product,"Package", InstallerVersion="500", Compressed="yes",
            InstallScope="perMachine", Platform="x64", Description=name, Manufacturer="Clumsy Fawn")
    element(product,"MajorUpgrade", Schedule="afterInstallInitialize",
            DowngradeErrorMessage="A newer Apple Cast version is installed.")
    element(product,"MediaTemplate", EmbedCab="yes", CompressionLevel="high",
            MaximumUncompressedMediaSize="1500")
    element(product,"Property", Id="WIXUI_INSTALLDIR", Value="INSTALLFOLDER")
    element(product,"Property", Id="ARPCONTACT", Value="Clumsy Fawn")
    element(product,"Property", Id="ARPHELPLINK", Value="https://github.com/svip1321/Apple-Cast")
    element(product,"Property", Id="ARPURLINFOABOUT", Value="https://github.com/svip1321/Apple-Cast")
    # Windows 10/11, x64. No driver, service, network, or custom install actions.
    condition=element(product,"Condition",Message="Windows 10 or later (x64) is required.")
    major=element(product,"Property",Id="WINDOWSMAJORVERSION")
    element(major,"RegistrySearch",Id="FindWindowsMajorVersion",Root="HKLM",Key=r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",Name="CurrentMajorVersionNumber",Type="raw",Win64="yes")
    condition.text='Installed OR (VersionNT64 AND WINDOWSMAJORVERSION = "#10")' 
    target=element(product,"Directory",Id="TARGETDIR",Name="SourceDir")
    program=element(target,"Directory",Id="ProgramFiles64Folder")
    installation=element(program,"Directory",Id="INSTALLFOLDER",Name="Apple Cast Preview" if preview else "Apple Cast")
    element(target,"Directory",Id="ProgramMenuFolder")
    element(target,"Directory",Id="DesktopFolder")
    dirs={"":installation}
    refs=[]
    def dir_node(rel):
        if rel in dirs:
            return dirs[rel]
        parent, _, name=rel.rpartition("/")
        node=element(dir_node(parent),"Directory",Id=id_for("dir_",rel),Name=name)
        dirs[rel]=node
        return node
    for rel in sorted(files):
        parent, _, namepart=rel.rpartition("/")
        cid=id_for("cmp_",rel)
        fid=id_for("file_",rel)
        comp=element(dir_node(parent),"Component",Id=cid,Guid=stable_guid(flavor+":file:"+rel.casefold()),Win64="yes")
        file=element(comp,"File",Id=fid,Source=str(uninstall if rel=="uninstall.exe" else root/rel),Name=namepart,KeyPath="yes")
        if rel == "AppleCast.exe":
            element(product,"Property",Id="ARPPRODUCTICON",Value="AppleCastIcon")
            element(product,"Icon",Id="AppleCastIcon",SourceFile=str(root/rel))
        refs.append(cid)
    # ALLUSERS=1 means DesktopFolder/ProgramMenuFolder are the common public
    # folders. MSI removes these managed links on uninstall (RemoveShortcuts);
    # never remove the shared parent directory. HKMU resolves to HKLM because
    # ALLUSERS=1; it satisfies MSI ICE43. The key path keeps this
    # machine-wide component separate from the executable file component.
    shortcut_id="AppleCastShortcuts"
    shortcut_component=element(installation,"Component",Id=shortcut_id,
                               Guid=stable_guid(flavor+":shortcuts"),Win64="yes")
    shortcut_name="Apple Cast Preview" if preview else "Apple Cast"
    exe_target="[INSTALLFOLDER]AppleCast.exe"
    for link_id, location in (("AppleCastStart","ProgramMenuFolder"),
                              ("AppleCastDesktop","DesktopFolder")):
        element(shortcut_component,"Shortcut",Id=link_id,Directory=location,
                Name=shortcut_name,Target=exe_target,Advertise="no",
                WorkingDirectory="INSTALLFOLDER",Description=name)
    element(shortcut_component,"RegistryValue",Root="HKMU",
            Key="Software\\Clumsy Fawn\\"+shortcut_name,Name="ShortcutsInstalled",
            Type="integer",Value="1",KeyPath="yes")
    refs.append(shortcut_id)
    feature=element(product,"Feature",Id="Complete",Title=name,Level="1",Display="expand",
                    ConfigurableDirectory="INSTALLFOLDER")
    for cid in refs:
        element(feature,"ComponentRef",Id=cid)
    element(product,"UIRef",Id="WixUI_InstallDir")
    element(product,"WixVariable",Id="WixUILicenseRtf",Value=str(license_rtf))
    ET.indent(wix)
    ET.ElementTree(wix).write(out,encoding="utf-8",xml_declaration=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload",required=True,type=Path,help="Verified clean folder distribution")
    parser.add_argument("--wix-bin",required=True,type=Path,help="WiX 3.14.1 binary directory, not installer")
    parser.add_argument("--version",default="2.0.2")
    parser.add_argument("--preview",action="store_true",help="Build isolated old-host preview, never a final release")
    parser.add_argument("--data-contract",required=True,choices=["localappdata-v1"],
                        help="Assert that the executable writes runtime data under per-user LocalAppData, not Program Files")
    parser.add_argument("--output",type=Path,help="Optional explicit output directory")
    opts=parser.parse_args()
    if not re.fullmatch(r"\d{1,3}\.\d{1,3}\.\d{1,5}",opts.version):
        parser.error("Use major.minor.build version")
    v=tuple(map(int,opts.version.split(".")))
    if v[0]>255 or v[1]>255 or v[2]>65535:
        parser.error("Version exceeds Windows Installer limits")
    if opts.version=="1.0.1":
        parser.error("Old version MSI is intentionally not being produced")
    root=opts.payload.resolve(strict=True)
    wix=opts.wix_bin.resolve(strict=True)
    for exe in ("candle.exe","light.exe","WixUIExtension.dll"):
        if not (wix/exe).is_file():
            parser.error(f"Missing WiX component: {exe}")
    target=(opts.output or ((ROOT/"cache"/"msi_work"/"candidates") if opts.preview else ROOT/"Releases"/opts.version)).resolve()
    if opts.preview and (target == ROOT/"Releases" or (ROOT/"Releases") in target.parents):
        parser.error("Preview must not be saved in the final Releases directory")
    target.mkdir(parents=True,exist_ok=True)
    name=f"AppleCast-{opts.version}-x64"+("-host-preview" if opts.preview else "")
    final=target/(name+".msi")
    if final.exists():
        parser.error(f"Refusing to overwrite existing package: {final}")
    files=audit_payload(root,require_native=not opts.preview)
    print(f"Audited {len(files)} program files, {sum(f['bytes'] for f in files.values()):,} bytes; no application data, portable wrapper, profile or credentials.")
    with tempfile.TemporaryDirectory(prefix="applecast-msi-",dir=target) as tmp:
        work=Path(tmp)
        src, obj, msi=work/"AppleCast.wxs",work/"AppleCast.wixobj",work/"AppleCast.msi"
        rtf=work/"License.rtf"
        write_rtf(root/"licenses/AppleCast-LICENSE.txt",rtf)
        uninstall=build_uninstaller(work,opts.version,opts.preview)
        installed_files={**files,"uninstall.exe":{"bytes":uninstall.stat().st_size,"sha256":digest(uninstall)}}
        make_wxs(root,installed_files,opts.version,opts.preview,src,rtf,uninstall)
        subprocess.run([str(wix/"candle.exe"),"-nologo","-arch","x64","-out",str(obj),str(src)],check=True,cwd=work)
        subprocess.run([str(wix/"light.exe"),"-nologo","-ext",str(wix/"WixUIExtension.dll"),
                        # ICE57 treats DesktopFolder and ProgramMenuFolder as per-user
                        # even for this fixed per-machine package. HKMU is HKLM
                        # at ALLUSERS=1. Suppress only this context false-positive;
                        # all other ICE validation remains enabled.
                        "-sice:ICE57","-cultures:en-us","-out",str(msi),str(obj)],check=True,cwd=work)
        # Refuse a changing payload; MSI can be published only from a stable tree.
        if audit_payload(root,require_native=not opts.preview)!=files:
            raise RuntimeError("Payload changed while building")
        if digest(uninstall)!=installed_files["uninstall.exe"]["sha256"]:
            raise RuntimeError("Generated uninstaller changed while building")
        payload_manifest=dict(version=opts.version,preview=opts.preview,data_contract=opts.data_contract,
                              product_code="{"+product_code(opts.version,opts.preview)+"}",
                              msi_sha256=digest(msi),msi_bytes=msi.stat().st_size,files=installed_files)
        manifest=target/(name+".manifest.json")
        manifest_tmp=work/"manifest.json"
        manifest_tmp.write_text(json.dumps(payload_manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        if final.exists() or manifest.exists():
            raise FileExistsError("Output already exists")
        msi.rename(final)
        manifest_tmp.rename(manifest)
        print(f"Built {final} ({final.stat().st_size:,} bytes) SHA256 {digest(final)}")
        print(f"Payload audit: {manifest}")

if __name__=="__main__": main()
