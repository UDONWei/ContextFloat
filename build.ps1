param([string]$Python="python",[switch]$Reuse)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if(!$Reuse){
 & $Python -m PyInstaller --noconfirm --windowed --onedir --name ContextFloat --exclude-module numpy --exclude-module matplotlib --exclude-module PIL meter6.py
 if($LASTEXITCODE){throw 'PyInstaller failed'}
}
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /out:dist/ContextFloat/FollowChatGPT.exe FollowChatGPT.cs
if($LASTEXITCODE){throw 'Launcher build failed'}
$prefix=& $Python -c "import sys;print(sys.base_prefix)"
Copy-Item "$prefix/LICENSE.txt" dist/ContextFloat/Python-LICENSE.txt
Copy-Item README.md dist/ContextFloat/README.md
& $Python -c "import shutil;shutil.make_archive('payload','zip','dist/ContextFloat')"
if($LASTEXITCODE){throw 'ZIP failed'}
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /resource:payload.zip,payload /out:ContextFloat-Setup-x64.exe Setup.cs
if($LASTEXITCODE){throw 'C# build failed'}
Get-FileHash ContextFloat-Setup-x64.exe
