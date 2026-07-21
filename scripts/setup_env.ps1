param(
    [string]$venvName = ".venv"
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$root = Split-Path -Parent $scriptDir
Set-Location $root

if (-Not (Test-Path $venvName)) {
    python -m venv $venvName
}

Write-Host "Installing dependencies into $venvName. This may take a while..."

if ($PSVersionTable.PSEdition -ne 'Core') {
    & "$venvName\Scripts\pip.exe" install --upgrade pip setuptools wheel
    & "$venvName\Scripts\pip.exe" install -r "Attendance-System-Using-Face-Recognition\requirements.txt"
    & "$venvName\Scripts\pip.exe" install -r requirements-dev.txt
} else {
    & "$venvName/Scripts/pip.exe" install --upgrade pip setuptools wheel
    & "$venvName/Scripts/pip.exe" install -r "Attendance-System-Using-Face-Recognition/requirements.txt"
    & "$venvName/Scripts/pip.exe" install -r requirements-dev.txt
}

Write-Host "Environment setup complete. Activate with: .\$venvName\Scripts\Activate.ps1"
