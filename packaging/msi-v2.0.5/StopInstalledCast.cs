using System;
using System.Text;
using System.IO;
using System.Diagnostics;
using System.Collections.Generic;
using System.Threading;
using System.Runtime.InteropServices;
using System.ServiceProcess;
using Microsoft.Win32;
internal static class StopInstalledCast {
    const string Upgrade = "{66CB4F43-8B8E-57B7-9F8C-EB8049F3B3B9}";
    const string Component = "{10B2CA80-2F21-5C3E-9115-1F08A8F90749}";
    [DllImport("msi.dll",CharSet=CharSet.Unicode)] static extern uint MsiEnumRelatedProducts(string guid,uint reserved,uint index,StringBuilder product);
    [DllImport("msi.dll",CharSet=CharSet.Unicode)] static extern int MsiGetComponentPath(string product,string component,StringBuilder path,ref uint size);
    static readonly string[] Names = {"AppleCast","AppleCastBackend","uxplay-animated","uxplay","uxplay-frameless","nekodrop-engine"};
    static readonly string[] Files = {"AppleCast.exe","AppleCastBackend.exe", @"runtime\msys64\ucrt64\bin\uxplay-animated.exe",@"runtime\msys64\ucrt64\bin\uxplay.exe",@"runtime\msys64\ucrt64\bin\uxplay-frameless.exe",@"runtime\airdrop\nekodrop-engine.exe"};
    static HashSet<string> Products() {
        var paths=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        for(uint i=0;i<100;i++) {
            var product=new StringBuilder(39); uint status=MsiEnumRelatedProducts(Upgrade,0,i,product);
            if(status==259) return paths;
            if(status!=0) throw new Exception("Could not enumerate registered Apple Cast versions.");
            var path=new StringBuilder(32768); uint length=(uint)path.Capacity;
            int state=MsiGetComponentPath(product.ToString(),Component,path,ref length);
            if(state!=3) continue;
            string exe=Path.GetFullPath(path.ToString());
            if(!String.Equals(Path.GetFileName(exe),"AppleCast.exe",StringComparison.OrdinalIgnoreCase)) throw new Exception("Unexpected Apple Cast installer component.");
            paths.Add(Path.GetDirectoryName(exe));
        }
        throw new Exception("Too many registered Apple Cast products.");
    }
    static HashSet<string> Paths(HashSet<string> roots) {
        var allowed=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach(string root in roots) foreach(string rel in Files) allowed.Add(Path.GetFullPath(Path.Combine(root,rel)));
        return allowed;
    }
    static List<Process> Find(HashSet<string> allowed) {
        var found=new List<Process>();
        foreach(string name in Names) foreach(Process p in Process.GetProcessesByName(name)) {
            try {
                if(p.HasExited) {p.Dispose();continue;}
                string image=Path.GetFullPath(p.MainModule.FileName);
                if(allowed.Contains(image)) found.Add(p); else p.Dispose();
            } catch(System.ComponentModel.Win32Exception) {p.Dispose();}
              catch(InvalidOperationException) {p.Dispose();}
        }
        return found;
    }
    static void Stop(HashSet<string> allowed) {
        for(int round=0;round<3;round++) {
            var procs=Find(allowed);
            if(procs.Count==0) return;
            // Close the application first, allowing it to stop its own engine
            // and service; then end only stubborn exact installed-path processes.
            foreach(Process p in procs) {
                try {if(!p.HasExited) p.CloseMainWindow();}
                catch(InvalidOperationException) {}
            }
            Thread.Sleep(1800);
            foreach(Process p in procs) using(p) {
                try {
                    if(p.HasExited) continue;
                    if(!allowed.Contains(Path.GetFullPath(p.MainModule.FileName))) continue;
                    p.Kill(); if(!p.WaitForExit(5000)) throw new Exception("Apple Cast process did not stop.");
                } catch(InvalidOperationException) {if(!p.HasExited) throw;}
            }
        }
        var remaining=Find(allowed); foreach(var p in remaining)p.Dispose();
        if(remaining.Count!=0) throw new Exception("Apple Cast processes still running.");
    }
    static void Service() {
        using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\NekoDropService")) {
            if(key==null) return;
            string expected="\""+Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),@"Apple Cast AirDrop\nekodrop-engine.exe")+"\" service";
            string image=Convert.ToString(key.GetValue("ImagePath",""));
            if(!String.Equals(image,expected,StringComparison.OrdinalIgnoreCase)) throw new Exception("The NekoDrop service name is owned by a different service; refusing to stop it.");
        }
        using(var svc=new ServiceController("NekoDropService")) {
            if(svc.Status==ServiceControllerStatus.Stopped) return;
            try {if(svc.Status!=ServiceControllerStatus.StopPending)svc.Stop();svc.WaitForStatus(ServiceControllerStatus.Stopped,TimeSpan.FromSeconds(45));}
            catch(InvalidOperationException) {
                // MSI elevated StopServices handles a service whose stop ACL
                // is not granted to this interactive user.
            }
        }
    }
    static int Main(string[] args) {
        try {
#if TEST
            if(args.Length==2 && args[0]=="--fixture") {Stop(Paths(new HashSet<string>(StringComparer.OrdinalIgnoreCase){Path.GetFullPath(args[1])}));return 0;}
#endif
            if(args.Length!=0) return 2;
            var roots=Products();
            if(roots.Count==0) return 0;
            Stop(Paths(roots));Service();return 0;
        } catch(Exception e) {Console.Error.WriteLine(e.Message);return 1;}
    }
}
