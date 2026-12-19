using System;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Diagnostics;
using System.Reflection;
using Microsoft.Win32;
using System.Threading;
[assembly:AssemblyVersion("1.2.0.0")]
[assembly:AssemblyProduct("ContextFloat")]
class Setup {
 static string self=Assembly.GetExecutingAssembly().Location;
 static string name="ContextFloat";
 static string dir,exe,key,link,copy;
 static bool test;
 static int Option(string arg){
  using(var p=Process.Start(Path.Combine(dir,"FollowChatGPT.exe"),arg)){
   if(!p.WaitForExit(6000)||p.ExitCode>1)throw new Exception("无法更新联动启动项");
   return p.ExitCode;
  }
 }
 static void Stop(string name,string exe){
  foreach(var p in Process.GetProcessesByName(name)){
   try{
    if(!String.Equals(p.MainModule.FileName,exe,StringComparison.OrdinalIgnoreCase))continue;
    p.CloseMainWindow();
    if(!p.WaitForExit(1600)){p.Kill();p.WaitForExit();}
   }catch(InvalidOperationException){}
  }
 }
 [STAThread] static int Main(string[] args){
  try{
   test=Array.IndexOf(args,"/test")>=0;
   string id=test?"ContextFloat-InstallTest":name;
   dir=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs",id);
   exe=Path.Combine(dir,name+".exe");
   copy=Path.Combine(dir,"Uninstall.exe");
   link=Path.Combine(Environment.GetFolderPath(test?Environment.SpecialFolder.Programs:Environment.SpecialFolder.DesktopDirectory),id+".lnk");
   key=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\"+id;
   bool remove=Array.IndexOf(args,"/remove")>=0;
   if(String.Equals(self,copy,StringComparison.OrdinalIgnoreCase)){
    if(!test && MessageBox.Show("卸载 ContextFloat？保留窗口位置和容量设置。","ContextFloat",MessageBoxButtons.YesNo)!=DialogResult.Yes)return 0;
    string temp=Path.Combine(Path.GetTempPath(),"ContextFloat-"+Guid.NewGuid()+".exe");
    File.Copy(self,temp);
    Process.Start(temp,"/remove"+(test?" /test":""));
    return 0;
   }
   string watcher=Path.Combine(dir,"FollowChatGPT.exe");
   string startup=Path.Combine(test?dir:Environment.GetFolderPath(Environment.SpecialFolder.Startup),"ContextFloat - Follow ChatGPT.lnk");
   bool enabled=File.Exists(startup);
   if(!remove && !File.Exists(watcher) && !enabled && !test)
    enabled=MessageBox.Show("随 ChatGPT 启动悬浮窗吗？\n开启后，登录 Windows 时启动后台监听程序。可随时在悬浮窗右键菜单中关闭。","ContextFloat",MessageBoxButtons.YesNo,MessageBoxIcon.Question)==DialogResult.Yes;
   if(test && Array.IndexOf(args,"/enable")>=0)enabled=true;
   Stop("FollowChatGPT",watcher);
   Stop(name,exe);
   using(var z=new ZipArchive(Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"),ZipArchiveMode.Read)){
    if(remove){
     if(File.Exists(watcher))Option("/disable");
     Thread.Sleep(500);
     foreach(var e in z.Entries)if(e.Name!="")File.Delete(Path.Combine(dir,e.FullName));
     File.Delete(link);File.Delete(copy);
     Registry.CurrentUser.DeleteSubKeyTree(key,false);
     foreach(var e in z.Entries){
      string d=Path.GetDirectoryName(Path.Combine(dir,e.FullName));
      while(d.StartsWith(dir+Path.DirectorySeparatorChar) && Directory.Exists(d) && Directory.GetFileSystemEntries(d).Length==0){Directory.Delete(d);d=Path.GetDirectoryName(d);}
     }
     if(Directory.Exists(dir)&&Directory.GetFileSystemEntries(dir).Length==0)Directory.Delete(dir);
     return 0;
    }
    Directory.CreateDirectory(dir);
    foreach(var e in z.Entries){
     if(e.Name=="")continue;
     string dst=Path.Combine(dir,e.FullName);
     Directory.CreateDirectory(Path.GetDirectoryName(dst));
     e.ExtractToFile(dst,true);
    }
   }
   File.Copy(self,copy,true);
   dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
   dynamic shortcut=shell.CreateShortcut(link);
   shortcut.TargetPath=exe;shortcut.WorkingDirectory=dir;shortcut.Save();
   using(var r=Registry.CurrentUser.CreateSubKey(key)){
    r.SetValue("DisplayName",id);r.SetValue("DisplayVersion","1.2.0");
    r.SetValue("DisplayIcon",exe);r.SetValue("UninstallString","\""+copy+"\""+(test?" /test":""));
   }
   if(enabled && Option("/enable")!=0)throw new Exception("无法创建联动启动项");
   if(test){var p=Process.Start(exe,"--check");if(!p.WaitForExit(15000))return 3;return p.ExitCode;}
   if(enabled)Process.Start(watcher);else Process.Start(exe);
   MessageBox.Show(enabled?"安装完成，已开启随 ChatGPT 启动。":"安装完成。打开 ChatGPT 后可用桌面快捷方式启动悬浮窗。","ContextFloat");
   return 0;
  }catch(Exception e){if(test)Console.Error.WriteLine(e.Message);else MessageBox.Show(e.Message,"ContextFloat");return 1;}
 }
}
