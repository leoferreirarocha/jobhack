param([string]$Python="python", [string]$Output="dist", [string]$Work="build")
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
& $Python -m unittest discover -s tests -q
if ($LASTEXITCODE -ne 0) { throw "Tests failed" }
& $Python -m PyInstaller --noconfirm --clean --collect-all pypdfium2_raw --collect-all pypdfium2 --onefile --windowed --name JobHack --icon public/app.ico --add-data "public:public" --distpath $Output --workpath $Work --specpath $PSScriptRoot --log-level WARN app.py
if ($LASTEXITCODE -ne 0) { throw "Build failed" }
$extensionFolder = Join-Path $Output "extension"
New-Item -ItemType Directory -Path $extensionFolder -Force | Out-Null
foreach ($asset in "manifest.json","popup.html","popup.css","popup.js","bridge.js","posting.js","form.js","companion.js","memory.js","worker.js") {
    Copy-Item -LiteralPath (Join-Path "extension" $asset) -Destination $extensionFolder -Force
}
$iconFolder = Join-Path $extensionFolder "icons"
New-Item -ItemType Directory -Path $iconFolder -Force | Out-Null
Get-ChildItem -LiteralPath "extension/icons" -File -Filter "icon-*.png" |
    Copy-Item -Destination $iconFolder -Force
Copy-Item -LiteralPath "extension/icons/source.svg" -Destination $iconFolder -Force
