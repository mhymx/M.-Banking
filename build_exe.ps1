$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SourceFile = Join-Path $ProjectDir "SYSTEM-POST.py"
$DistDir = Join-Path $ProjectDir "dist"
$BuildDir = Join-Path $ProjectDir "build"

Set-Location -LiteralPath $ProjectDir

if (-not (Test-Path -LiteralPath $SourceFile)) {
    throw "SYSTEM-POST.py was not found in $ProjectDir"
}

Write-Host "Installing/verifying PyInstaller..."
python -m pip install -r (Join-Path $ProjectDir "requirements-build.txt")

Write-Host "Building ClassFundManager.exe..."
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "ClassFundManager" --distpath $DistDir --workpath $BuildDir $SourceFile

$OutputFile = Join-Path $DistDir "ClassFundManager.exe"

if (-not (Test-Path -LiteralPath $OutputFile)) {
    throw "Build finished without creating $OutputFile"
}

Write-Host ""
Write-Host "Build complete:"
Write-Host $OutputFile
