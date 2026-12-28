
import ctypes as C,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_msi as v
from localize_msi import LANGS,LANGIDS,SUFFIX
p=sys.argv[1]
ui=v.bind("MsiSetInternalUI",[v.H,C.c_void_p],v.H)
openpkg=v.bind("MsiOpenPackageExW",[v.W.LPCWSTR,v.W.DWORD,C.POINTER(v.H)],v.W.UINT)
action=v.bind("MsiDoActionW",[v.H,v.W.LPCWSTR],v.W.UINT)
setpath=v.bind("MsiSetTargetPathW",[v.H,v.W.LPCWSTR,v.W.LPCWSTR],v.W.UINT)
getpath=v.bind("MsiGetTargetPathW",[v.H,v.W.LPCWSTR,v.W.LPWSTR,C.POINTER(v.W.DWORD)],v.W.UINT)
getprop=v.bind("MsiGetPropertyW",[v.H,v.W.LPCWSTR,v.W.LPWSTR,C.POINTER(v.W.DWORD)],v.W.UINT)
setprop=v.bind("MsiSetPropertyW",[v.H,v.W.LPCWSTR,v.W.LPCWSTR],v.W.UINT)
evaluate=v.bind("MsiEvaluateConditionW",[v.H,v.W.LPCWSTR],v.H)
def get(fun,handle,prop):
    n=v.W.DWORD(4096);buf=C.create_unicode_buffer(n.value);v.must(fun(handle,prop,buf,C.byref(n)));return buf.value
ui(2,None)
db=v.H(); v.must(v.open_db(p,None,C.byref(db))); 
seq=v.query(db,"SELECT * FROM InstallUISequence")
defaults=[r for r in seq if r[0].startswith("ACSetLang_")]
events=[r for r in v.query(db,"SELECT * FROM ControlEvent") if r[0]=="InstallDirDlg" and r[1]=="Next"]
v.close(db)
assert len(events)==8
pkg=v.H();v.must(openpkg(p,1,C.byref(pkg)))
try:
    # In-memory session only. Costing does not install product files.
    for a in ("CostInitialize","FileCost","CostFinalize"):v.must(action(pkg,a))
    for path in ("C:\\TEMP","C:\\TEMP\\Apple Cast","C:\\TEMP\\APPLE CAST\\","C:\\TEMP\\Apple Cast2","C:\\Program Files\\Apple Cast"):
        v.must(setpath(pkg,"INSTALLFOLDER",path))
        current=get(getprop,pkg,"INSTALLFOLDER")
        assert current.endswith("\\"),repr(current)
        need=evaluate(pkg,"NOT "+SUFFIX)
        assert need in (0,1),need
        if need==1:v.must(setpath(pkg,"INSTALLFOLDER",current+"Apple Cast\\"))
        actual=get(getpath,pkg,"INSTALLFOLDER")
        expected=path.rstrip("\\")
        if not expected.lower().endswith("\\apple cast"):expected+="\\Apple Cast"
        expected+="\\"
        assert actual.lower()==expected.lower(),(path,actual,expected)
        assert evaluate(pkg,"NOT "+SUFFIX)==0
        print("Path normalization:",path,"=>",actual)
    for langid,expected in [(2052,"zh"),(1033,"en"),(1031,"de"),(3082,"es"),(1036,"fr"),(1041,"ja"),(1042,"ko"),(1028,"en"),(1049,"en")]:
        v.must(setprop(pkg,"UserLanguageID",str(langid)))
        selected="en"
        for act,condition,order in defaults:
            if evaluate(pkg,condition)==1:
                v.must(action(pkg,act));selected=get(getprop,pkg,"ACLANG")
        assert selected==expected,(langid,selected,expected)
        print("UserLanguageID",langid,"=>",selected)
    for lang in LANGS:
        v.must(setprop(pkg,"ACLANG",lang))
        progress=[r for r in seq if r[0].endswith("ProgressDlg") and evaluate(pkg,r[1])==1]
        assert len(progress)==1 and progress[0][0]==("ProgressDlg" if lang=="en" else "AC"+lang+"_ProgressDlg")
    print("All 7 language routes via Windows Installer condition evaluator passed.")
finally:v.close(pkg)

