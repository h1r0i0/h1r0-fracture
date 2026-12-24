param($UE='Z:/Epic Games/UE_5.7',$VS='D:/VS2022BuildTools',$SDK='C:/Program Files (x86)/Windows Kits/10')
$missing=0
$paths=@(
"$UE/Engine/Binaries/Win64/UnrealEditor.exe",
"$UE/Engine/Binaries/Win64/UnrealEditor-Cmd.exe",
"$UE/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll",
"$UE/Engine/Build/BatchFiles/RunUAT.bat",
"$UE/Engine/Build/BatchFiles/Build.bat",
"$VS/VC/Tools/MSVC/14.44.*/bin/Hostx64/x64/cl.exe",
"$VS/VC/Tools/MSVC/14.44.*/bin/Hostx64/x64/link.exe",
"$SDK/Include/10.0.26100.0/um/Windows.h",
"$SDK/Lib/10.0.26100.0/um/x64/kernel32.lib",
"$PSScriptRoot/../.local/blender-4.5.6-windows-x64/blender.exe")
foreach($p in $paths){
 if(Test-Path -Path $p -PathType Leaf){"OK $p"}else{"MISSING $p";$missing++}
}
if(Test-Path "$UE/Engine/Build/Build.version"){
 $v=Get-Content "$UE/Engine/Build/Build.version" -Raw | ConvertFrom-Json
 "Engine $($v.MajorVersion).$($v.MinorVersion).$($v.PatchVersion)"
 if($v.MajorVersion -ne 5 -or $v.MinorVersion -ne 7){$missing++}
}else{$missing++;'MISSING Build.version'}
if($missing){exit 1}
exit 0
