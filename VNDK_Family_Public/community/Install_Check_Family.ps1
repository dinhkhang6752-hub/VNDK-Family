# VNDK Family (Community Edition) - 1-Click Installer for Check Family QA
$ErrorActionPreference = "Stop"

Write-Host "===============================================" -ForegroundColor Green
Write-Host "   VNDK FAMILY — CHECK FAMILY (FREE EDITION)" -ForegroundColor Green
Write-Host "===============================================" -ForegroundColor Green

$ScriptDir = if ($MyInvocation.MyCommand.Path) { Split-Path -Parent $MyInvocation.MyCommand.Path } else { (Get-Location).Path }
$SrcBtn = Join-Path $ScriptDir "CheckFamily.pushbutton"
if (-not (Test-Path $SrcBtn)) {
    throw "Khong tim thay thu muc CheckFamily.pushbutton tai: $ScriptDir"
}

$TargetExt = $null
foreach ($root in @("$env:APPDATA\pyRevit\Extensions", "D:\03_TOOLS_ADDINS", "C:\VNDK", "D:\VNDK")) {
    if (Test-Path $root) {
        $found = Get-ChildItem -Path $root -Directory -Filter "01_VNDK.extension" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) { $TargetExt = $found.FullName; break }
    }
}
if (-not $TargetExt) {
    $DefaultExt = Join-Path $env:APPDATA "pyRevit\Extensions\01_VNDK.extension"
    Write-Host "Chua thay 01_VNDK.extension -> Tao moi tai: $DefaultExt" -ForegroundColor Yellow
    $TargetExt = $DefaultExt
}

$TargetPanel = Join-Path $TargetExt "VNDK.tab\FamilyTools.panel"
$DstBtn = Join-Path $TargetPanel "CheckFamily.pushbutton"
New-Item -ItemType Directory -Path $TargetPanel -Force | Out-Null

if (Test-Path $DstBtn) {
    $ts = Get-Date -Format "yyyyMMdd_HHmmss"
    Copy-Item -Path $DstBtn -Destination "$DstBtn.bak_$ts" -Recurse -Force
    Remove-Item -Path $DstBtn -Recurse -Force
}
Copy-Item -Path $SrcBtn -Destination $TargetPanel -Recurse -Force

Write-Host "[OK] Da cai dat Check Family -> $DstBtn" -ForegroundColor Green
Write-Host "Mo Revit -> tab pyRevit -> bam Reload de su dung nut Check Family!" -ForegroundColor Cyan
