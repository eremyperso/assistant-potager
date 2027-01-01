# Lance l'interface web du téléchargeur YouTube et l'ouvre dans le navigateur.
#   .\interface_youtube.ps1              -> http://127.0.0.1:8765
#   .\interface_youtube.ps1 --port 9000
$ici = $PSScriptRoot
$venv = Join-Path $ici ".venv"
$python = Join-Path $venv "Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Host "Création de l'environnement Python de l'outil..."
    python -m venv $venv
    & $python -m pip install --quiet --upgrade pip
}
& $python -m pip install --quiet --upgrade -r (Join-Path $ici "requirements.txt")
& $python (Join-Path $ici "serveur_youtube.py") @args
