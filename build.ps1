param([string]$Python="python", [string]$Output="dist", [string]$Work="build", [switch]$InstallerOnly)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot

function Assert-JobHackReleaseTarget {
    $target = Join-Path $Output "JobHack.exe"
    if (Test-Path -LiteralPath $target -PathType Leaf) {
        try {
            $file = [System.IO.File]::Open($target, 'Open', 'ReadWrite', 'None')
            $file.Dispose()
        } catch {
            throw "The destination is in use or read-only. Quit JobHack before upgrading, or build to another folder. Do not rename a running executable."
        }
    }
}
function New-JobHackInstaller {
    $iscc = @(
        (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source,
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    ) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
    if (-not $iscc -and $env:CI) {
        choco install innosetup --no-progress -y | Out-Null
        $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    }
    if (-not $iscc) {
        Write-Host "Inno Setup 6 not found: the app is ready, without the installer."
        return
    }
    $version = & $Python -c "from jobpilot.version import VERSION; print(VERSION)"
    & $iscc /Qp "/DVersion=$version" "/DDist=$Output" installer.iss
    if ($LASTEXITCODE -ne 0) { throw "Installer failed" }
}
if ($InstallerOnly) { New-JobHackInstaller; return }
Assert-JobHackReleaseTarget
& $Python -m unittest discover -s tests -q
if ($LASTEXITCODE -ne 0) { throw "Tests failed" }
Assert-JobHackReleaseTarget
$details = [IO.Path]::Combine($PSScriptRoot, $Work, "binary-info.txt")
& $Python binary_info.py $details
if ($LASTEXITCODE -ne 0) { throw "File details failed" }
& $Python -m PyInstaller --noconfirm --clean --collect-all pypdfium2_raw --collect-all pypdfium2 --collect-all playwright --onefile --windowed --name JobHack --icon public/app.ico --version-file $details --add-data "public:public" --distpath $Output --workpath $Work --specpath $PSScriptRoot --log-level WARN app.py
if ($LASTEXITCODE -ne 0) { throw "Build failed" }
$extensionFolder = Join-Path $Output "extension"
New-Item -ItemType Directory -Path $extensionFolder -Force | Out-Null
foreach ($asset in "manifest.json","popup.html","popup.css","popup.js","bridge.js","posting.js","companion.js","engine.js","worker.js") {
    Copy-Item -LiteralPath (Join-Path "extension" $asset) -Destination $extensionFolder -Force
}
$iconFolder = Join-Path $extensionFolder "icons"
New-Item -ItemType Directory -Path $iconFolder -Force | Out-Null
Get-ChildItem -LiteralPath "extension/icons" -File -Filter "icon-*.png" |
    Copy-Item -Destination $iconFolder -Force
Copy-Item -LiteralPath "extension/icons/source.svg" -Destination $iconFolder -Force
if (-not $env:CI) { New-JobHackInstaller }
