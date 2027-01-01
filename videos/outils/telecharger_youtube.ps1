# Lanceur du téléchargeur YouTube : crée son environnement Python au premier appel,
# met yt-dlp à jour (YouTube change souvent), puis passe les arguments au script.
#   .\telecharger_youtube.ps1                       -> mode interactif
#   .\telecharger_youtube.ps1 <lien> --audio mp3
$ici = $PSScriptRoot
$venv = Join-Path $ici ".venv"
$python = Join-Path $venv "Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Host "Création de l'environnement Python de l'outil..."
    python -m venv $venv
    & $python -m pip install --quiet --upgrade pip
}
& $python -m pip install --quiet --upgrade -r (Join-Path $ici "requirements.txt")
& $python (Join-Path $ici "telecharger_youtube.py") @args
