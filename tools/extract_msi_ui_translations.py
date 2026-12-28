
from pathlib import Path
import sys,os,tempfile,subprocess,concurrent.futures,xml.etree.ElementTree as ET,json
import argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_msi as b
import verify_msi as v
import ctypes as C
parser=argparse.ArgumentParser()
parser.add_argument("--wix-bin",required=True,type=Path)
parser.add_argument("--payload",required=True,type=Path,help="Audited clean folder distribution")
parser.add_argument("--work",required=True,type=Path)
args=parser.parse_args()
out=args.work.resolve()
out.mkdir(parents=True,exist_ok=False)
wix=args.wix_bin.resolve(strict=True)
fixture=args.payload.resolve(strict=True)
cultures={"en":("en-us",1252),"zh":("zh-cn",936),"de":("de-de",1252),"es":("es-es",1252),"fr":("fr-fr",1252),"ja":("ja-jp",932),"ko":("ko-kr",949)}
tables=("Dialog","Control","ControlEvent","ControlCondition","EventMapping","RadioButton")
def build(item):
    lang,(culture,codepage)=item
    work=out/lang
    work.mkdir(exist_ok=True)
    src=work/"local.wxs"; obj=work/"local.wixobj"; target=work/"local.msi"; rtf=work/"license.rtf"
    files=b.audit_payload(fixture)
    b.write_rtf(fixture/"licenses/AppleCast-LICENSE.txt",rtf)
    uninstall=b.build_uninstaller(work,"2.0.2",True)
    b.make_wxs(fixture,files,"2.0.2",True,src,rtf,uninstall)
    tree=ET.parse(src)
    prod=tree.find("{"+b.NS+"}Product")
    prod.set("Name","Apple Cast");prod.set("Codepage","65001")
    prod.find("{"+b.NS+"}Package").set("Description","Apple Cast")
    for node in tree.iter():
        for key,value in list(node.attrib.items()):
            if "\u2014" in value: node.set(key,value.replace("\u2014","-"))
    tree.write(src,encoding="utf-8",xml_declaration=True)
    subprocess.run([str(wix/"candle.exe"),"-nologo","-arch","x64","-out",str(obj),str(src)],check=True,cwd=work)
    subprocess.run([str(wix/"light.exe"),"-nologo","-ext",str(wix/"WixUIExtension.dll"),"-sice:ICE57","-cultures:"+culture,"-out",str(target),str(obj)],check=True,cwd=work)
    db=v.H();v.must(v.open_db(str(target),None,C.byref(db)))
    data={t:v.query(db,"SELECT * FROM "+t) for t in tables}
    v.close(db)
    print(lang, "localized tables",[(t,len(rows)) for t,rows in data.items()])
    return lang,data
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    langs=dict(pool.map(build,cultures.items()))
(out/"wix-ui-translations.json").write_text(json.dumps(langs,ensure_ascii=False,indent=2),encoding="utf-8")

