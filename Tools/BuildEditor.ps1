param($UE='Z:/Epic Games/UE_5.7',$VS='D:/VS2022BuildTools')
$ErrorActionPreference='Stop'
& "$PSScriptRoot/Check.ps1" -UE $UE -VS $VS
if($LASTEXITCODE -ne 0){exit 1}
$project=(Resolve-Path "$PSScriptRoot/../Fracture.uproject").Path
& "$UE/Engine/Build/BatchFiles/Build.bat" FractureEditor Win64 Development "-Project=$project" -WaitMutex -MaxParallelActions=2
exit $LASTEXITCODE
