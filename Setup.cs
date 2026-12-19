using System;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Diagnostics;
using System.Reflection;
using Microsoft.Win32;
using System.Threading;
[assembly:AssemblyVersion("1.0.0.0")]
[assembly:AssemblyProduct("ContextFloat")]
class Setup {
 static string self=Assembly.GetExecutingAssembly().Location;
 static string name="ContextFloat";
 static string dir,exe,key,link,copy;
 static bool test;
 static void Stop(){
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
   Stop();
   using(var z=new ZipArchive(Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"),ZipArchiveMode.Read)){
    if(remove){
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
    r.SetValue("DisplayName",id);r.SetValue("DisplayVersion","1.0.0");
    r.SetValue("DisplayIcon",exe);r.SetValue("UninstallString","\""+copy+"\""+(test?" /test":""));
   }
   if(test){var p=Process.Start(exe,"--check");if(!p.WaitForExit(15000))return 3;return p.ExitCode;}
   Process.Start(exe);
   MessageBox.Show("安装完成，已创建桌面快捷方式。\n请先打开 ChatGPT，再启动 ContextFloat。","ContextFloat");
   return 0;
  }catch(Exception e){if(test)Console.Error.WriteLine(e.Message);else MessageBox.Show(e.Message,"ContextFloat");return 1;}
 }
}
