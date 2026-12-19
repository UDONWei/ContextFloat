using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

class FollowChatGPT {
    [DllImport("user32.dll",CharSet=CharSet.Unicode)]
    static extern IntPtr FindWindowEx(IntPtr parent,IntPtr after,string cls,string title);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
    static readonly string Dir=AppDomain.CurrentDomain.BaseDirectory;
    static readonly bool Test=Path.GetFileName(Dir.TrimEnd('\\'))=="ContextFloat-InstallTest";
    static readonly string Link=Path.Combine(Test?Dir:Environment.GetFolderPath(Environment.SpecialFolder.Startup),"ContextFloat - Follow ChatGPT.lnk");
    static readonly string Self=Path.Combine(Dir,"FollowChatGPT.exe");
    static IntPtr Host(){
        IntPtr h=IntPtr.Zero;
        while((h=FindWindowEx(IntPtr.Zero,h,"Chrome_WidgetWin_1","ChatGPT"))!=IntPtr.Zero)
            if(IsWindowVisible(h))return h;
        return IntPtr.Zero;
    }
    static bool Enabled(){
        if(!File.Exists(Link))return false;
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        return String.Equals((string)shell.CreateShortcut(Link).TargetPath,Self,StringComparison.OrdinalIgnoreCase);
    }
    [STAThread] static int Main(string[] args){
        try{
            string mode=args.Length==0?"":args[0];
            if(mode=="/status")return Enabled()?0:1;
            if(mode=="/disable"){
                if(Enabled())File.Delete(Link);
                return 0;
            }
            if(mode=="/enable"){
                dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                dynamic shortcut=shell.CreateShortcut(Link);
                shortcut.TargetPath=Self;
                shortcut.WorkingDirectory=Dir;
                shortcut.Arguments=args.Length==3?"\""+args[1]+"\" \""+args[2]+"\"":"";
                shortcut.Save();
                return Enabled()?0:2;
            }
            bool first;
            using(var guard=new Mutex(true,@"Local\ContextFloat.Watch12"+(Test?".Test":""),out first)){
                if(!first || !Enabled())return 0;
                var stamp=File.GetLastWriteTimeUtc(Link);
                IntPtr previous=IntPtr.Zero;
                uint last=0;
                while(File.Exists(Link)){
                    var now=File.GetLastWriteTimeUtc(Link);
                    if(now!=stamp){if(!Enabled())break;stamp=now;}
                    IntPtr host=Host();
                    uint pid=0;
                    if(host!=IntPtr.Zero)GetWindowThreadProcessId(host,out pid);
                    if(host!=IntPtr.Zero && (host!=previous || pid!=last)){
                        var start=args.Length==2?new ProcessStartInfo(args[0],"-B \""+args[1]+"\""):
                            new ProcessStartInfo(Path.Combine(Dir,"ContextFloat.exe"));
                        start.UseShellExecute=false;
                        start.CreateNoWindow=true;
                        start.WorkingDirectory=Dir;
                        using(var child=Process.Start(start)){}
                    }
                    previous=host;last=pid;
                    Thread.Sleep(1000);
                }
            }
            return 0;
        }catch(Exception){return 2;}
    }
}
