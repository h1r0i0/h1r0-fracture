param(
    [ValidateSet('Import','Package')][string]$Action='Import',
    [string]$UE='Z:/Epic Games/UE_5.7',
    [switch]$Plan
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/..").Path
$project=(Resolve-Path "$root/Fracture.uproject").Path
if($Action -eq 'Import'){
    $exe="$UE/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    $script=(Resolve-Path "$PSScriptRoot/ImportP1.py").Path
    $params=@($project,'-run=pythonscript',"-script=$script",'-unattended','-nop4','-nosplash')
} else {
    $exe="$UE/Engine/Build/BatchFiles/RunUAT.bat"
    $output=Join-Path $root ('Artifacts/Win64/'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
    $params=@('BuildCookRun',"-project=$project",'-platform=Win64','-clientconfig=Development',
        '-map=/Game/Maps/Range','-build','-cook','-stage','-pak','-archive',
        "-archivedirectory=$output",'-unattended','-nop4')
}
if($Plan){@($exe)+$params; exit 0}
if($Action -eq 'Package' -and !(Test-Path "$root/Content/Maps/Range.umap")){
    throw 'Missing /Game/Maps/Range. Finish and test the editor map before packaging.'
}
& "$PSScriptRoot/BuildEditor.ps1" -UE $UE
if($LASTEXITCODE -ne 0){throw 'Editor build failed'}
& $exe @params
if($LASTEXITCODE -ne 0){throw "$Action failed ($LASTEXITCODE)"}
if($Action -eq 'Package' -and !(Get-ChildItem $output -Recurse -Filter Fracture.exe -File)){
    throw 'Staged executable not found'
}
