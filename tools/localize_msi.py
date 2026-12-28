
"""Add seven native WiX dialog branches to an already audited Apple Cast MSI.
The MSI remains a normal Windows Installer database; no EXE bootstrapper."""
from pathlib import Path
import argparse,ctypes as C,json,shutil,tempfile
import verify_msi as v
import build_msi as b

LANGS={"en":"English","zh":"简体中文","de":"Deutsch","es":"Español",
       "fr":"Français","ja":"日本語","ko":"한국어"}
LANGIDS={"zh":[2052],"de":[1031,2055,3079,4103,5127],
         "es":[1034,2058,3082,4106,5130,6154,7178,8202,9226,10250,11274,
               12298,13322,14346,15370,16394,17418,18442,19466,20490,21514],
         "fr":[1036,2060,3084,4108,5132,6156,7180,8204,9228,10252,11276,12300,13324,14348,15372],
         "ja":[1041],"ko":[1042]}
TABLES=("Dialog","Control","ControlEvent","ControlCondition","EventMapping")
SEQUENCED=("MaintenanceWelcomeDlg","ResumeDlg","WelcomeDlg","ProgressDlg")
TERMINAL={"ExitDialog","UserExit","FatalError"}
SUFFIX='(INSTALLFOLDER ~>> "\\Apple Cast\\" OR INSTALLFOLDER ~>> "\\Apple Cast")'
create=v.bind("MsiCreateRecord",[v.H],v.H)
setstr=v.bind("MsiRecordSetStringW",[v.H,v.H,v.W.LPCWSTR],v.W.UINT)
setint=v.bind("MsiRecordSetInteger",[v.H,v.H,C.c_int],v.W.UINT)
commit=v.bind("MsiDatabaseCommit",[v.H],v.W.UINT)
dbimport=v.bind("MsiDatabaseImportW",[v.H,v.W.LPCWSTR,v.W.LPCWSTR],v.W.UINT)
columninfo=v.bind("MsiViewGetColumnInfo",[v.H,v.H,C.POINTER(v.H)],v.W.UINT)

def rec_values(rec):
    out=[]
    for i in range(1,v.fields(rec)+1):
        n=v.W.DWORD(32768);buf=C.create_unicode_buffer(n.value)
        v.must(v.get_string(rec,i,buf,C.byref(n)));out.append(buf.value)
    return out

def statement(db,sql,params=(),types=()):
    vh=v.H();v.must(v.open_view(db,sql,C.byref(vh)))
    rec=create(len(params))
    try:
        for i,(x,t) in enumerate(zip(params,types),1):
            if x is None or x=="": continue
            if t.lower().startswith("i"): v.must(setint(rec,i,int(x)))
            else: v.must(setstr(rec,i,str(x)))
        v.must(v.execute(vh,rec))
    finally:
        v.close(rec);v.close(vh)

def schema(db,table):
    vh=v.H();v.must(v.open_view(db,"SELECT * FROM "+table,C.byref(vh)))
    vals=[]
    try:
        for mode in (0,1):
            rec=v.H();v.must(columninfo(vh,mode,C.byref(rec)))
            vals.append(rec_values(rec));v.close(rec)
    finally:v.close(vh)
    return vals

class Editor:
    def __init__(self,db):self.db=db;self.schemas={}
    def insert(self,t,row):
        if t not in self.schemas:self.schemas[t]=schema(self.db,t)
        columns,types=self.schemas[t]
        if isinstance(row,dict):
            row=[row.get(k,"") for k in columns]
        assert len(row)==len(columns),(t,len(row),columns)
        statement(self.db,"INSERT INTO "+t+" ("+",".join("\x60"+x+"\x60" for x in columns)+") VALUES ("+",".join("?" for x in columns)+")",row,types)
    def delete(self,t,where):
        statement(self.db,"DELETE FROM "+t+" WHERE "+where)
    def update(self,t,field,value,where):
        statement(self.db,"UPDATE "+t+" SET \x60"+field+"\x60=? WHERE "+where,[value],["s"])
def full_lang_condition(lang,old):
    test='ACLANG="'+lang+'"'
    return "(" + old + ") AND "+test if old else test

def dialogid(lang,name):return name if lang=="en" else "AC"+lang+"_"+name

def normalize_events(ed,dialog):
    # SetTargetPath resolves PathEdit/Browse to the canonical directory property
    # (MSI Directory properties end in '\'). Only append the leaf when needed.
    ed.delete("ControlEvent",f"Dialog_='{dialog}' AND Control_='Next'")
    rows=[
        ("SetTargetPath","[WIXUI_INSTALLDIR]","1",1),
        ("[ACAPPEND]","0","1",2),
        ("[ACAPPEND]","1","NOT "+SUFFIX,3),
        ("[INSTALLFOLDER]","[INSTALLFOLDER]Apple Cast\\",'ACAPPEND="1"',4),
        ("SetTargetPath","[WIXUI_INSTALLDIR]",'ACAPPEND="1"',5),
        ("DoAction","WixUIValidatePath","NOT WIXUI_DONTVALIDATEPATH",6),
        ("SpawnDialog",dialog.replace("InstallDirDlg","InvalidDirDlg"),'NOT WIXUI_DONTVALIDATEPATH AND WIXUI_INSTALLDIR_VALID<>"1"',7),
        ("NewDialog",dialog.replace("InstallDirDlg","VerifyReadyDlg"),'WIXUI_DONTVALIDATEPATH OR WIXUI_INSTALLDIR_VALID="1"',8),
    ]
    for event,arg,cond,order in rows:ed.insert("ControlEvent",[dialog,"Next",event,arg,cond,str(order)])

def install_ui(ed,db,translations):
    base={t:v.query(db,"SELECT * FROM "+t) for t in TABLES}
    license_text={tuple(r[:2]):r[9] for r in base["Control"] if r[2]=="ScrollableText"}
    orig_ids={r[0] for r in base["Dialog"]}
    for lang in LANGS:
        if lang=="en": continue
        source=translations[lang]
        for table in TABLES:
            for row in source[table]:
                r=row.copy()
                assert r[0] in orig_ids
                if table=="Control" and r[2]=="ScrollableText":r[9]=license_text[tuple(r[:2])]
                r[0]=dialogid(lang,r[0])
                if table=="ControlEvent" and r[2] in {"NewDialog","SpawnDialog","SpawnWaitDialog"} and r[3] in orig_ids:
                    r[3]=dialogid(lang,r[3])
                ed.insert(table,r)
    # Set all normal and terminal UI sequence dialogs in language branches.
    seq=v.query(db,"SELECT * FROM InstallUISequence")
    old={r[0]:r for r in seq}
    for group,name in enumerate(SEQUENCED):
        ed.delete("InstallUISequence",f"Action='{name}'")
        row=old[name]
        for i,lang in enumerate(LANGS):
            ed.insert("InstallUISequence",[dialogid(lang,name),full_lang_condition(lang,row[1]),str(1260+group*10+i)])
    # English is the fallback. Recognized UserLanguageID choices can be changed.
    ed.insert("Property",["ACLANG","en"])
    seqno=1210
    for lang,ids in LANGIDS.items():
        for chunk in range(0,len(ids),7):
            action="ACSetLang_"+lang+str(chunk)
            ed.insert("CustomAction",{"Action":action,"Type":51,"Source":"ACLANG","Target":lang})
            ed.insert("InstallUISequence",[action," OR ".join("UserLanguageID="+str(x) for x in ids[chunk:chunk+7]),str(seqno)])
            seqno+=1
    # First authored wizard page, after costing/preparation. Radio is standard MSI.
    ed.insert("InstallUISequence",["ACLanguageSelect","1","1250"])
    ed.insert("Dialog",["ACLanguageSelect","50","50","370","270","7","Apple Cast","Language","Next","Cancel"])
    # Control attributes = visible|enabled. All actual clickable controls have next-tab references.
    def c(cid,typ,x,y,w,h,text="",prop="",nxt="",attrib=3):
        ed.insert("Control",["ACLanguageSelect",cid,typ,str(x),str(y),str(w),str(h),str(attrib),prop,text,nxt,""])
    c("Title","Text",20,15,330,20,"{\\WixUI_Font_Title}Apple Cast — Language")
    c("Description","Text",20,45,330,20,"Choose your installation language / 选择安装语言")
    c("Language","RadioButtonGroup",30,72,300,151,"","ACLANG","Next")
    c("Next","PushButton",236,243,56,17,"Next / 下一步","","Cancel")
    c("Cancel","PushButton",304,243,56,17,"Cancel / 取消","","Language")
    c("BottomLine","Line",0,234,370,0,"",attrib=1)
    for i,(lang,label) in enumerate(LANGS.items(),1):
        ed.insert("RadioButton",["ACLANG",str(i),lang,"0",str((i-1)*20),"280","18",label,""])
    # MSI permits exactly one terminal action for each result (-1, -2, -3).
    # Keep those canonical dialogs and use formatted control/title properties
    # selected on the language page, rather than duplicate negative actions.
    props=dict(v.query(db,"SELECT * FROM Property"))
    product_name=props["ProductName"]
    idx=0
    for row in base["Control"]:
        if row[0] not in TERMINAL or row[2] not in {"Text","PushButton","CheckBox"}:continue
        bylang={"en":row[9]}
        for lang in LANGS:
            if lang!="en":
                bylang[lang]=next(r[9] for r in translations[lang]["Control"] if r[:2]==row[:2])
        if len(set(bylang.values()))<=1:continue
        idx+=1
        prop="ACTERM"+str(idx)
        # Keep the font token as a literal prefix; expand ProductName into actual
        # static name because property formatting does not recurse.
        import re
        match=re.match(r"^\{\\[^}]+\}",row[9])
        prefix=match.group(0) if match else ""
        def val(text):
            return (text[len(prefix):] if prefix and text.startswith(prefix) else text).replace("[ProductName]",product_name)
        ed.insert("Property",[prop,val(bylang["en"])])
        for lang,txt in bylang.items():
            if lang=="en": continue
            store=prop+lang.upper()
            ed.insert("Property",[store,val(txt)])
            ed.insert("ControlEvent",["ACLanguageSelect","Next","["+prop+"]","["+store+"]",'ACLANG="'+lang+'"',str(idx)])
        ed.update("Control","Text",prefix+"["+prop+"]",f"Dialog_='{row[0]}' AND Control='{row[1]}'")
    # Terminal dialog caption uses the selected localized title too.
    for row in base["Dialog"]:
        if row[0] not in TERMINAL:continue
        idx+=1;prop="ACTERM"+str(idx)
        ed.insert("Property",[prop,row[6].replace("[ProductName]",product_name)])
        for lang in LANGS:
            if lang=="en":continue
            value=next(r[6] for r in translations[lang]["Dialog"] if r[0]==row[0]).replace("[ProductName]",product_name)
            store=prop+lang.upper();ed.insert("Property",[store,value])
            ed.insert("ControlEvent",["ACLanguageSelect","Next","["+prop+"]","["+store+"]",'ACLANG="'+lang+'"',str(idx)])
        ed.update("Dialog","Title","["+prop+"]",f"Dialog='{row[0]}'")
    ed.insert("ControlEvent",["ACLanguageSelect","Next","EndDialog","Return","1","999"])
    ed.insert("ControlEvent",["ACLanguageSelect","Cancel","EndDialog","Exit","1","1"])
    for lang in LANGS:normalize_events(ed,dialogid(lang,"InstallDirDlg"))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path);ap.add_argument("manifest",type=Path)
    ap.add_argument("output",type=Path);ap.add_argument("--translations",required=True,type=Path)
    a=ap.parse_args()
    data=json.loads(a.manifest.read_text(encoding="utf-8"))
    assert b.digest(a.source)==data["msi_sha256"]
    translations=json.loads(a.translations.read_text(encoding="utf-8"))
    assert set(translations)==set(LANGS)
    a.output.mkdir(parents=True,exist_ok=True)
    final=a.output/a.source.name; final_manifest=a.output/a.manifest.name
    if final.exists() or final_manifest.exists():raise FileExistsError("Never overwrite a release")
    with tempfile.TemporaryDirectory(prefix="localize-",dir=a.output) as tmp:
        work=Path(tmp);candidate=work/a.source.name
        shutil.copyfile(a.source,candidate)
        idt=work/"_ForceCodepage.idt";idt.write_bytes(b"\r\n\r\n65001\t_ForceCodepage\r\n")
        db=v.H();v.must(v.open_db(str(candidate),C.c_void_p(1),C.byref(db)))
        try:
            v.must(dbimport(db,str(work),idt.name))
            ed=Editor(db);install_ui(ed,db,translations);v.must(commit(db))
        finally:v.close(db)
        # Re-open through W API and compare every non-license localized control exactly.
        db=v.H();v.must(v.open_db(str(candidate),None,C.byref(db)))
        try:
            controls={tuple(r[:2]):r for r in v.query(db,"SELECT * FROM Control")}
            for lang in LANGS:
                if lang=="en":continue
                for row in translations[lang]["Control"]:
                    if row[2]!="ScrollableText":
                        actual=controls[(dialogid(lang,row[0]),row[1])]
                        assert actual[9]==row[9],(lang,row[0],row[1],actual[9],row[9])
            radios=[r for r in v.query(db,"SELECT * FROM RadioButton") if r[0]=="ACLANG"]
            assert {r[2]:r[7] for r in radios}==LANGS
            print("Seven native dialog branches: exact Unicode control re-read passed.")
        finally:v.close(db)
        data.update(msi_sha256=b.digest(candidate),msi_bytes=candidate.stat().st_size,ui_languages=list(LANGS),install_path_leaf="Apple Cast")
        tempmanifest=work/a.manifest.name
        tempmanifest.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        candidate.rename(final);tempmanifest.rename(final_manifest)
        print("Localized MSI:",final,data["msi_bytes"],data["msi_sha256"])
if __name__=="__main__":main()

