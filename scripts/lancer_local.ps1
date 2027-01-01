<#
.SYNOPSIS
    Lance le potager en local : 3 onglets Windows Terminal (bot, API, PWA).

.DESCRIPTION
    Onglet 1 : bot Telegram      (python -m app.bot)
    Onglet 2 : API FastAPI       (uvicorn, port 8000, --reload)
    Onglet 3 : PWA (Vite)        (npm run dev, port 3000)

    Sans Windows Terminal (wt.exe), ouvre 3 fenêtres PowerShell.

.EXAMPLE
    .\scripts\lancer_local.ps1
    .\scripts\lancer_local.ps1 -Env dev -SansBot
#>
param(
    [string]$Env = "dev",
    [switch]$SansBot,
    [switch]$SansApi,
    [switch]$SansPwa
)

$racine = Split-Path -Parent $PSScriptRoot
$python = Join-Path $racine ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "venv introuvable : $python" }

$onglets = @()
if (-not $SansBot) {
    $onglets += @{ Titre = "Bot"; Dossier = $racine
        Cmd = "`$env:APP_ENV='$Env'; & '$python' -m app.bot" }
}
if (-not $SansApi) {
    $onglets += @{ Titre = "API"; Dossier = $racine
        Cmd = "`$env:APP_ENV='$Env'; & '$python' -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload" }
}
if (-not $SansPwa) {
    $onglets += @{ Titre = "PWA"; Dossier = (Join-Path $racine "frontend")
        Cmd = "npm run dev" }
}
if ($onglets.Count -eq 0) { throw "Rien à lancer." }

if (Get-Command wt.exe -ErrorAction SilentlyContinue) {
    $morceaux = foreach ($o in $onglets) {
        # Commande encodée : un `;` dans l'argument serait lu par wt comme séparateur.
        $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($o.Cmd))
        "new-tab --title `"$($o.Titre)`" -d `"$($o.Dossier)`" pwsh -NoExit -EncodedCommand $enc"
    }
    # `;` est le séparateur de wt ; on passe par une seule chaîne d'arguments.
    Start-Process wt.exe -ArgumentList ($morceaux -join ' ; ')
} else {
    foreach ($o in $onglets) {
        Start-Process pwsh -WorkingDirectory $o.Dossier -ArgumentList "-NoExit", "-Command", $o.Cmd
    }
}
Write-Host "Lancé : $($onglets.Titre -join ', ')  (API :8000, PWA :3000)"
