using System;
using System.Collections.Generic;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: System.Reflection.AssemblyTitle("Apple Cast")]
[assembly: System.Reflection.AssemblyProduct("Apple Cast")]
[assembly: System.Reflection.AssemblyCompany("Clumsy Fawn")]
[assembly: System.Reflection.AssemblyVersion("2.0.2.0")]
[assembly: System.Reflection.AssemblyFileVersion("2.0.2.0")]
[assembly: System.Reflection.AssemblyInformationalVersion("2.0.2")]

namespace AppleCastNative {
    sealed class Worker : IDisposable {
        readonly Process p;
        readonly StreamWriter input;
        readonly object writeLock = new object();
        readonly ConcurrentDictionary<string,TaskCompletionSource<Dictionary<string,object>>> waiting =
            new ConcurrentDictionary<string,TaskCompletionSource<Dictionary<string,object>>>();
        readonly TaskCompletionSource<bool> ready = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        long nextId;
        static JavaScriptSerializer Json() { return new JavaScriptSerializer { MaxJsonLength=16*1024*1024, RecursionLimit=64 }; }
        public Worker(string root, string data, string python, string script) {
            string packaged=Path.Combine(root,"AppleCastBackend.exe");
            var info=new ProcessStartInfo {
                FileName=File.Exists(packaged)?packaged:python,
                Arguments=(File.Exists(packaged)?"":"-u "+Quote(script)+" ")+Quote(root)+" "+Quote(data),
                WorkingDirectory=root, UseShellExecute=false, CreateNoWindow=true,
                RedirectStandardInput=true, RedirectStandardOutput=true, RedirectStandardError=true,
                StandardOutputEncoding=Encoding.UTF8, StandardErrorEncoding=Encoding.UTF8
            };
            info.EnvironmentVariables["PYTHONUTF8"]="1";
            p=new Process{StartInfo=info,EnableRaisingEvents=true};
            p.OutputDataReceived+=OnOutput;
            p.ErrorDataReceived+=(s,e)=>{}; // drain errors; never store private data or raw paths in packaged diagnostics
            p.Exited+=(s,e)=> {
                ready.TrySetException(new IOException("Receiver backend exited"));
                foreach(var item in waiting) item.Value.TrySetException(new IOException("Receiver backend exited"));
            };
            if(!p.Start()) throw new IOException("Unable to launch receiver backend");
            input=new StreamWriter(p.StandardInput.BaseStream,new UTF8Encoding(false)){AutoFlush=true};
            p.BeginOutputReadLine(); p.BeginErrorReadLine();
        }
        static string Quote(string s) { return "\""+s.Replace("\"","\\\"")+"\""; }
        void OnOutput(object s, DataReceivedEventArgs e) {
            if(e.Data==null)return;
            try {
                var m=Json().Deserialize<Dictionary<string,object>>(e.Data);
                if(m.ContainsKey("ready")){ready.TrySetResult(true);return;}
                object key;
                if(!m.TryGetValue("id",out key)||!(key is string))return;
                TaskCompletionSource<Dictionary<string,object>> call;
                if(waiting.TryRemove((string)key,out call))call.TrySetResult(m);
            } catch {}
        }
        public async Task WaitReady(){
            if(await Task.WhenAny(ready.Task,Task.Delay(20000))!=ready.Task)throw new TimeoutException("Receiver backend startup timeout");
            await ready.Task;
        }
        public async Task<Dictionary<string,object>> Call(string method,object[] args){
            string id=Interlocked.Increment(ref nextId).ToString();
            var t=new TaskCompletionSource<Dictionary<string,object>>(TaskCreationOptions.RunContinuationsAsynchronously);
            waiting[id]=t;
            try {
                string payload=Json().Serialize(new {id=id,method=method,args=args});
                lock(writeLock){input.WriteLine(payload);input.Flush();}
                if(await Task.WhenAny(t.Task,Task.Delay(55000))!=t.Task) throw new TimeoutException("Receiver backend timed out");
                return await t.Task;
            } finally {TaskCompletionSource<Dictionary<string,object>> ignored;waiting.TryRemove(id,out ignored);}
        }
        public async Task Shutdown(){
            try{await Call("close_backend",new object[0]);}catch{}
            try{input.Close();}catch{}
        }
        public void Dispose(){
            try{if(!p.HasExited){input.Close();if(!p.WaitForExit(3000))p.Kill();}}catch{}
            p.Dispose();
        }
    }

    sealed class Host : Form {
        static readonly HashSet<string> Backend = new HashSet<string>(new[]{
            "status","refresh_devices","open_airdrop_setup","set_airdrop","airdrop_panel",
            "look_airdrop","refresh_airdrop","forget_airdrop","remember_airdrop","answer_airdrop",
            "cancel_airdrop_send","discard_airdrop_files","send_airdrop","open_airdrop_folder",
            "save_settings","start","stop","set_window_corners","play_next_session_notice",
            "copy_logs","copy_author_email","feed_markup","repair_feed","feed_codes"
        },StringComparer.Ordinal);
        static readonly HashSet<string> Local = new HashSet<string>(new[]{
            "focus_airdrop","confirm_app_exit","dismiss_duplicate_notice","set_interface_title",
            "set_interface_theme","pick_airdrop_folder","pick_airdrop_files"
        },StringComparer.Ordinal);
        const string Origin="https://applecast.local";
        readonly string root,data,web,bridge,python,script;
        readonly bool qa;
        readonly WebView2 view=new WebView2();
        readonly EventWaitHandle signal;
        Worker worker;
        bool closing,closeAllowed,noticeReady,shownDuplicate;
        bool previousTopMost;
        RegisteredWaitHandle signalWait;
        readonly JavaScriptSerializer json=new JavaScriptSerializer{MaxJsonLength=16*1024*1024,RecursionLimit=64};
        [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr handle,int attribute,ref int value,int size);
        [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr handle,int attribute,out RECT value,int size);
        [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr hWnd);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern bool SetProp(IntPtr hWnd,string name,IntPtr data);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr RemoveProp(IntPtr hWnd,string name);
        [StructLayout(LayoutKind.Sequential)] struct RECT{public int Left,Top,Right,Bottom;}
        public Host(string root,string data,string web,string bridge,string python,string script,bool qa,EventWaitHandle signal){
            this.root=root;this.data=data;this.web=web;this.bridge=bridge;this.python=python;this.script=script;this.qa=qa;this.signal=signal;
            Text="苹果投屏";
            // Match the original pywebview Windows backend: width/height are
            // logical units; WinForms Size and MinimumSize are physical pixels.
            // The single WebView2 child is docked; no automatic second layout scale.
            AutoScaleMode=AutoScaleMode.None;
            StartPosition=FormStartPosition.CenterScreen;
            BackColor=Color.FromArgb(242,245,240);view.DefaultBackgroundColor=BackColor;view.Dock=DockStyle.Fill;Controls.Add(view);
            try{Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);}catch{}
            // Create the handle on the default screen before moving a QA window
            // offscreen. At 150% this restores the original 1800 x 1080 size.
            int dpi=96;
            try{dpi=(int)GetDpiForWindow(Handle);if(dpi<96)dpi=96;}catch{}
            Size=new Size(1200*dpi/96,720*dpi/96);
            MinimumSize=new Size(460*dpi/96,560*dpi/96);
            if(qa){ShowInTaskbar=false;StartPosition=FormStartPosition.Manual;Location=new Point(-2500,-1000);}
            Shown+=async (s,e)=>await Initialize();
            FormClosing+=OnClosing;
            FormClosed+=(s,e)=>{if(signalWait!=null)signalWait.Unregister(null);if(worker!=null)worker.Dispose();};
        }
        async Task Initialize(){
            try {
                Directory.CreateDirectory(data);
                worker=new Worker(root,data,python,script);await worker.WaitReady();
                var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(data,"webview"));
                await view.EnsureCoreWebView2Async(env);
                var core=view.CoreWebView2;
                core.Settings.AreDevToolsEnabled=qa;core.Settings.AreDefaultContextMenusEnabled=false;
                core.Settings.IsWebMessageEnabled=true;
                core.Settings.AreHostObjectsAllowed=false;
                core.SetVirtualHostNameToFolderMapping("applecast.local",web,CoreWebView2HostResourceAccessKind.DenyCors);
                core.NavigationStarting+=(s,e)=>{ if(!IsLocal(e.Uri)) e.Cancel=true;};
                core.NewWindowRequested+=(s,e)=>{e.Handled=true;if(e.Uri=="https://x.com/svip1321"||e.Uri=="https://x.com/svip1321/")try{Process.Start(new ProcessStartInfo(e.Uri){UseShellExecute=true});}catch{}};
                core.WebMessageReceived+=OnMessage;
                core.NavigationCompleted+=async (s,e)=> {
                    if(!e.IsSuccess)return;
                    noticeReady=true;
                    if(qa)await RunSmoke();
                };
                await core.AddScriptToExecuteOnDocumentCreatedAsync(File.ReadAllText(bridge,Encoding.UTF8));
                RECT bounds;int height=Height;
                try{if(DwmGetWindowAttribute(Handle,9,out bounds,Marshal.SizeOf(typeof(RECT)))==0)height=bounds.Bottom-bounds.Top;}catch{}
                await worker.Call("native_window_height",new object[]{height});
                SetProp(Handle,qa?"AppleCast.NativeQA.Window":"AppleCast.Controller.Window",new IntPtr(1));
                signalWait=ThreadPool.RegisterWaitForSingleObject(signal,(state,timedOut)=> {
                    if(IsDisposed)return;
                    try {BeginInvoke(new Action(async()=>await DuplicateNotice()));}catch{}
                },null,Timeout.Infinite,false);
                core.Navigate(Origin+"/index.html");
            } catch(Exception e) {
                if(qa){File.WriteAllText(Path.Combine(data,"native-smoke-result.json"),json.Serialize(new {ok=false,error=e.Message}));closeAllowed=true;Close();}
                else MessageBox.Show(this,"无法启动 Apple Cast。请确认 WebView2 和完整程序组件已安装。\n"+e.Message,"Apple Cast",MessageBoxButtons.OK,MessageBoxIcon.Error);
            }
        }
        static bool IsLocal(string source){
            Uri u;return Uri.TryCreate(source,UriKind.Absolute,out u)&&u.Scheme=="https"&&u.Host=="applecast.local"&&u.Port==443;
        }
        async void OnMessage(object s,CoreWebView2WebMessageReceivedEventArgs e){
            if(!IsLocal(e.Source)||closing||worker==null)return;
            try{
                if(e.WebMessageAsJson=="\"FilesDropped\""){
                    // Only native file objects supplied by WebView2 are accepted, never a JS path.
                    var paths=new List<string>();
                    foreach(var obj in e.AdditionalObjects){
                        if(obj==null||obj.GetType().Name!="CoreWebView2File"){paths.Clear();break;}
                        var prop=obj.GetType().GetProperty("Path");
                        var path=prop==null?null:prop.GetValue(obj,null) as string;
                        if(String.IsNullOrEmpty(path)){paths.Clear();break;}
                        paths.Add(path);
                    }
                    var reply=await worker.Call("native_stage_files",new object[]{paths.ToArray()});
                    if(ReadOk(reply)) await view.CoreWebView2.ExecuteScriptAsync("window.appleDropFiles("+json.Serialize(reply["result"])+")");
                    return;
                }
                var m=json.Deserialize<Dictionary<string,object>>(e.WebMessageAsJson);
                if(!m.ContainsKey("type")||!Object.Equals(m["type"],"call"))return;
                string id=m["id"] as string,method=m["method"] as string;
                var values=m["args"] as object[];
                if(values==null){var list=m["args"] as System.Collections.IList;values=list==null?new object[0]:list.Cast<object>().ToArray();}
                if(id==null||method==null||(!Backend.Contains(method)&&!Local.Contains(method)))return;
                if(Local.Contains(method)){
                    // Defer dialog creation until WebMessageReceived returns.
                    BeginInvoke(new Action(async()=>await HandleLocal(id,method,values)));
                    return;
                }
                var result=await worker.Call(method,values);
                object clip;
                if(result.TryGetValue("clipboard",out clip)&&clip is string){
                    try{Clipboard.SetText((string)clip);}catch{
                        result["result"]=method=="copy_author_email"?(object)false:new {error="Clipboard unavailable"};
                    }
                    result.Remove("clipboard");
                }
                result["id"]=id;Reply(result);
            }catch(Exception e2){
                try{var m=json.Deserialize<Dictionary<string,object>>(e.WebMessageAsJson);Reply(new {id=m["id"],ok=false,error=e2.Message});}catch{}
            }
        }
        static bool ReadOk(Dictionary<string,object> x){object v;return x.TryGetValue("ok",out v)&&Object.Equals(v,true);}
        void Reply(object value){if(!IsDisposed&&view.CoreWebView2!=null)view.CoreWebView2.PostWebMessageAsJson(json.Serialize(value));}
        async Task HandleLocal(string id,string method,object[] args){
            try{
                object result=null;
                switch(method){
                    case "set_interface_title":
                        if(args.Length>0&&args[0] is string&&((string)args[0]=="苹果投屏"||(string)args[0]=="Apple Cast"))Text=(string)args[0];break;
                    case "set_interface_theme":
                        if(args.Length>0&&args[0] is bool)ApplyTheme((bool)args[0]);break;
                    case "focus_airdrop":ActivateWindow();break;
                    case "dismiss_duplicate_notice":if(shownDuplicate){TopMost=previousTopMost;shownDuplicate=false;}break;
                    case "pick_airdrop_folder":
                        using(var dlg=new FolderBrowserDialog()){if(dlg.ShowDialog(this)==DialogResult.OK){var r=await worker.Call("native_choose_folder",new object[]{dlg.SelectedPath});result=ReadOk(r)?r["result"]:false;}}break;
                    case "pick_airdrop_files":
                        using(var dlg=new OpenFileDialog{Multiselect=true,CheckFileExists=true,CheckPathExists=true,Filter="All files|*.*"}){
                            if(dlg.ShowDialog(this)==DialogResult.OK){var r=await worker.Call("native_stage_files",new object[]{dlg.FileNames});result=ReadOk(r)?r["result"]:null;}
                        }break;
                    case "confirm_app_exit":
                        Reply(new {id=id,ok=true,result=true});await CloseBackend();return;
                }
                Reply(new {id=id,ok=true,result=result});
            }catch(Exception ex){Reply(new {id=id,ok=false,error=ex.Message});}
        }
        void ApplyTheme(bool dark){
            int d=dark?1:0,corners=2,caption=dark?0x000000:0xF0F5F2,text=dark?0xEFF5ED:0x202818;
            view.DefaultBackgroundColor=dark?Color.Black:Color.FromArgb(242,245,240);
            try{DwmSetWindowAttribute(Handle,20,ref d,4);DwmSetWindowAttribute(Handle,33,ref corners,4);DwmSetWindowAttribute(Handle,35,ref caption,4);DwmSetWindowAttribute(Handle,36,ref text,4);}catch{}
        }
        void ActivateWindow(){if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;bool was=TopMost;TopMost=true;Activate();TopMost=was;}
        async Task DuplicateNotice(){
            if(!noticeReady||closing)return;
            if(!shownDuplicate){previousTopMost=TopMost;shownDuplicate=true;}
            if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
            TopMost=true;Activate();
            string r=await view.CoreWebView2.ExecuteScriptAsync("window.showAppleCastNotice('duplicate')");
            if(r!="true"){TopMost=previousTopMost;shownDuplicate=false;}
            else System.Media.SystemSounds.Exclamation.Play();
        }
        async void OnClosing(object sender,FormClosingEventArgs e){
            if(closeAllowed)return;
            e.Cancel=true;
            if(closing)return;
            if(noticeReady){
                try{await view.CoreWebView2.ExecuteScriptAsync("window.showAppleCastNotice('exit')");return;}catch{}
            }
            if(MessageBox.Show(this,"确定关闭苹果投屏并停止接收吗？","Apple Cast",MessageBoxButtons.YesNo)==DialogResult.Yes)await CloseBackend();
        }
        async Task CloseBackend(){
            if(closing)return;closing=true;
            try{if(worker!=null)await worker.Shutdown();}finally{closeAllowed=true;Close();}
        }
        async Task RunSmoke(){
            try{
                // Actual UI and live bridge; no AirPlay start or driver installation.
                await Task.Delay(1800);
                await view.CoreWebView2.ExecuteScriptAsync("(async()=>{try{const a=window.pywebview.api;const s=await a.status();const q=await a.airdrop_panel();const devices=await a.refresh_devices('');const d=document.querySelector('details');d.open=true;const lang=document.querySelector('#interface-language');lang.value='en';lang.dispatchEvent(new Event('change'));const theme=document.querySelector('#interface-theme');theme.value='dark';theme.dispatchEvent(new Event('change'));const next=await a.status();document.documentElement.dataset.nativeSmoke=JSON.stringify({ok:!!s.settings&&typeof q.folder==='string'&&Array.isArray(devices.gpus)&&d.open&&lang.value==='en'&&theme.value==='dark'&&next.state==='idle',state:s.state,lang:lang.options.length,theme:theme.options.length,details:d.open,language:lang.value,palette:theme.value,drop:!!document.querySelector('#drop-setup')});}catch(e){document.documentElement.dataset.nativeSmoke=JSON.stringify({ok:false,error:String(e)});}})()");
                string outcome="";
                for(int i=0;i<100;i++){await Task.Delay(150);string val=await view.CoreWebView2.ExecuteScriptAsync("document.documentElement.dataset.nativeSmoke || ''");outcome=json.Deserialize<string>(val);if(!String.IsNullOrEmpty(outcome))break;}
                if(String.IsNullOrEmpty(outcome))throw new TimeoutException("Smoke result timed out");
                var smoke=json.Deserialize<Dictionary<string,object>>(outcome);
                RECT frame;int rc=DwmGetWindowAttribute(Handle,9,out frame,Marshal.SizeOf(typeof(RECT)));
                smoke["window"]=new {dpi=GetDpiForWindow(Handle),outerWidth=Width,outerHeight=Height,clientWidth=ClientSize.Width,clientHeight=ClientSize.Height,minWidth=MinimumSize.Width,minHeight=MinimumSize.Height,visibleWidth=rc==0?frame.Right-frame.Left:0,visibleHeight=rc==0?frame.Bottom-frame.Top:0};
                File.WriteAllText(Path.Combine(data,"native-smoke-result.json"),json.Serialize(smoke),new UTF8Encoding(false));
            }catch(Exception ex){File.WriteAllText(Path.Combine(data,"native-smoke-result.json"),json.Serialize(new {ok=false,error=ex.Message}),new UTF8Encoding(false));}
            await CloseBackend();
        }
    }

    static class Program{
        delegate bool EnumProc(IntPtr hwnd,IntPtr data);
        [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc callback,IntPtr data);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr GetProp(IntPtr hwnd,string name);
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
        [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(uint pid);
        static void AllowExistingWindow(bool qa){
            EnumWindows((hwnd,data)=>{if(GetProp(hwnd,qa?"AppleCast.NativeQA.Window":"AppleCast.Controller.Window")!=IntPtr.Zero){uint pid;GetWindowThreadProcessId(hwnd,out pid);if(pid!=0)AllowSetForegroundWindow(pid);return false;}return true;},IntPtr.Zero);
        }

        [STAThread] static void Main(string[] args){
            bool qa=args.Contains("--qa-preview");
            string baseDir=AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar);
            string root=baseDir;string python="python.exe";string script=null;
            for(int i=0;i+1<args.Length;i++){
                if(args[i]=="--root")root=Path.GetFullPath(args[i+1]);
                if(args[i]=="--python")python=args[i+1];
                if(args[i]=="--backend")script=args[i+1];
            }
            if(script==null)script=Path.Combine(root,"native_host","backend.py");
            string data=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),qa?"Apple Cast Native QA":"Apple Cast","data");
            string web=Path.Combine(root,"components","apple_cast","web");
            if(!Directory.Exists(web))web=Path.Combine(root,"apple_cast","web");
            string bridge=Path.Combine(baseDir,"bridge.js");
            if(!File.Exists(bridge))bridge=Path.Combine(root,"components","apple_cast","native_bridge.js");
            if(!File.Exists(bridge))bridge=Path.Combine(root,"native_host","bridge.js");
            bool created;
            using(var signal=new EventWaitHandle(false,EventResetMode.AutoReset,qa?@"Local\AppleCastNativeQA_AlreadyRunning":@"Local\AppleCast_AlreadyRunning"))
            using(var mutex=new Mutex(false,qa?@"Local\AppleCastNativeQA_Controller":@"Local\AppleCast_Controller",out created)){
                if(!created){AllowExistingWindow(qa);signal.Set();return;}
                Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new Host(root,data,web,bridge,python,script,qa,signal));
            }
        }
    }
}
