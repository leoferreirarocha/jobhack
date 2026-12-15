param([string]$Python="python", [string]$Output="dist", [string]$Work="build")
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
& $Python -m unittest discover -s tests -q
if ($LASTEXITCODE -ne 0) { throw "Testes falharam" }
& $Python -m PyInstaller --noconfirm --clean --onefile --windowed --name JobPilot --icon public/app.ico --add-data "public:public" --distpath $Output --workpath $Work --specpath $PSScriptRoot --log-level WARN app.py
if ($LASTEXITCODE -ne 0) { throw "Falha ao compilar" }
