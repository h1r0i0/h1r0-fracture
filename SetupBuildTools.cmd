@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "FRACTURE_CHECK_ONLY=0"
if /i "%~1"=="--check" set "FRACTURE_CHECK_ONLY=1"
set "PSModulePath="
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $exe=(Resolve-Path -LiteralPath '.local\vs_BuildTools.exe').Path; $s=Get-AuthenticodeSignature -LiteralPath $exe; if($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notlike 'CN=Microsoft Corporation,*'){throw 'Invalid Microsoft signature'}; Write-Host 'Microsoft signature verified.'; $argsVS='--installPath D:\VS2022BuildTools --add Microsoft.VisualStudio.Workload.VCTools --add Microsoft.VisualStudio.Component.VC.Tools.x86.x64 --add Microsoft.VisualStudio.Component.Windows11SDK.26100 --norestart --wait'; Write-Host $argsVS; if($env:FRACTURE_CHECK_ONLY -eq '1'){exit 0}; if(Test-Path 'D:\VS2022BuildTools\VC\Tools\MSVC\14.44.*\bin\Hostx64\x64\cl.exe'){Write-Host 'Compiler already present. Run Tools/Check.ps1 to check SDK.'; exit 0}; $p=Start-Process -FilePath $exe -ArgumentList $argsVS -Wait -PassThru; exit $p.ExitCode"
set "result=%errorlevel%"
popd
echo Exit code: %result%
if "%FRACTURE_CHECK_ONLY%"=="0" pause
exit /b %result%
