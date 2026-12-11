"""
videos/promo-90s/03_voix/generer_voix.py — voix du film promo 1 min 30 (Voxtral et Gradium)
================================================================================
Lit le tableau de `02_dialogues/DIALOGUES.md` (# | chapitre | voix | réplique | écran), fait dire
chaque réplique par la voix de son rôle (`VOIX_ROLES`, Voxtral ou Gradium selon le préfixe), écrit `wav/<#>_<rôle>.wav` et
mesure sa durée dans `journal_generations.csv`.

Usage (depuis la racine du dépôt) :
    .venv/Scripts/python.exe -I videos/promo-90s/03_voix/generer_voix.py [02a 05b ...]
    .venv/Scripts/python.exe -I videos/promo-90s/03_voix/generer_voix.py --essai narrateur voice_589 00

Sans argument : toutes les répliques. Une prise existante est déplacée dans `prises/` (non versionné).
`--essai <rôle> <voix> <#>` écrit une prise d'essai dans `prises/` sans toucher `wav/`.
Une voix préfixée `gradium:` passe par l'API Gradium (`GRADIUM_API_KEY` de `.env.dev`), les autres par l'API
Mistral. Appels directs : hors application, donc hors `conso_tokens`.
"""
import base64
import datetime as dt
import re
import shutil
import subprocess
import sys
from pathlib import Path

import httpx
from dotenv import dotenv_values

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[2]
DIALOGUES = ICI.parent / "02_dialogues" / "DIALOGUES.md"
SORTIE = ICI / "wav"
PRISES = ICI / "prises"
JOURNAL = ICI / "journal_generations.csv"

# Narrateur : Rob (voix américaine, choisie par le porteur le 29/11/2026 après essai en français) ;
# Camille et Gaston : voix françaises (Gaston = voix par défaut de l'app).
# 03/12/2026 : le narrateur passe chez Gradium (Baptiste, voix française d'homme, choisie par le porteur) ;
# Camille et Gaston restent sur Voxtral tant qu'ils n'ont pas de voix Gradium.
VOIX_ROLES = {"narrateur": "gradium:rqqeErpASHVQXHDd", "camille": "voice_3141", "gaston": "voice_592"}
GRADIUM_URL = "https://api.gradium.ai/api/speech/tts"
# Expressivité Voxtral (`expressiveness`, 1,0 à 5,0) par rôle ; None = valeur du service.
EXPRESSIVITE: dict[str, float | None] = {"narrateur": 5.0, "camille": None, "gaston": None}
# Prononciations imposées (`phoneme_hints`) : mot tel qu'écrit dans la réplique → phonèmes API.
# « Telegram » sans prononciation imposée (porteur, 29/11). Mots français lus avec l'accent de Rob (03/12) :
# la casse compte, d'où « Semis » et « semis ».
PHONEMES: dict[str, list[str]] = {
    "Semis": ["s", "e", "m", "i"],
    "semis": ["s", "e", "m", "i"],
    "godets": ["g", "ɔ", "d", "ɛ"],
    "repiquage": ["ʁ", "ə", "p", "i", "k", "a", "ʒ"],
}


def repliques() -> list[tuple[str, str, str]]:
    """(numéro, rôle, texte) du tableau des dialogues ; le chapitre vide reprend le précédent."""
    lignes = []
    for ligne in DIALOGUES.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*(\d{1,2})([a-z]?)\s*\|[^|]*\|\s*(\w+)\s*\|\s*(.+?)\s*\|", ligne)
        if m:
            lignes.append((f"{int(m.group(1)):02d}{m.group(2)}", m.group(3).lower(), m.group(4)))
    return lignes


def duree(chemin: Path) -> float:
    sortie = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(chemin)],
        capture_output=True, text=True, check=True)
    return float(sortie.stdout.strip())


def dire(client, base, cle, modele, voix, texte, expressivite=None) -> bytes:
    corps = {"model": modele, "input": texte, "voice_id": voix, "response_format": "wav"}
    if expressivite is not None:
        corps["expressiveness"] = expressivite
    indices = {mot: ph for mot, ph in PHONEMES.items() if mot in texte}
    if indices:
        corps["phoneme_hints"] = indices
    r = client.post(f"{base}/v1/audio/speech", headers={"Authorization": f"Bearer {cle}"}, json=corps)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code} {r.text[:200]}")
    return base64.b64decode(r.json()["audio_data"])


def dire_gradium(client, cle, voix, texte) -> bytes:
    """Gradium : un POST, l'audio brut en réponse (`only_audio`) ; WAV 48 kHz mono 16 bits. Pas de phonèmes imposés :
    le service lit le français avec ses règles de langue (`rewrite_rules`, par défaut celle de la voix)."""
    corps = {"text": texte, "voice_id": voix, "output_format": "wav", "only_audio": True, "model_name": "default"}
    r = client.post(GRADIUM_URL, headers={"x-api-key": cle}, json=corps)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code} {r.text[:200]}")
    return r.content


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    env = dotenv_values(RACINE / ".env.dev")
    cle = env.get("MISTRAL_API_KEY") or ""
    base = (env.get("MISTRAL_BASE_URL") or "https://api.mistral.ai").rstrip("/")
    modele = (env.get("GROQ_MODEL_VOIX") or "mistral/voxtral-mini-tts-3-0").removeprefix("mistral/")
    cle_gradium = env.get("GRADIUM_API_KEY") or ""
    if not cle:
        sys.exit("MISTRAL_API_KEY absente de .env.dev")
    args = sys.argv[1:]
    essai, expr_force = None, None
    if args[:1] == ["--expr"]:
        expr_force, args = float(args[1]), args[2:]
    if args[:1] == ["--essai"]:
        essai, args = (args[1], args[2]), args[3:]
    a_dire = [r for r in repliques() if not args or r[0] in args]
    print(f"{len(a_dire)} répliques, {sum(len(t) for *_, t in a_dire)} caractères, modèle {modele}")

    SORTIE.mkdir(exist_ok=True)
    PRISES.mkdir(exist_ok=True)
    nouveau = not JOURNAL.exists()
    with httpx.Client(timeout=60) as client, JOURNAL.open("a", encoding="utf-8") as journal:
        if nouveau:
            journal.write("date,numero,role,modele,voix,caracteres,duree_s\n")
        for numero, role, texte in a_dire:
            role_v, voix = (essai[0], essai[1]) if essai else (role, VOIX_ROLES[role])
            expr = expr_force if expr_force is not None else EXPRESSIVITE.get(role_v)
            if voix.startswith("gradium:"):
                expr = None  # pas d'expressivité chez Gradium
            try:
                if voix.startswith("gradium:"):
                    if not cle_gradium:
                        sys.exit("GRADIUM_API_KEY absente de .env.dev")
                    audio = dire_gradium(client, cle_gradium, voix.removeprefix("gradium:"), texte)
                else:
                    audio = dire(client, base, cle, modele, voix, texte, expr)
            except RuntimeError as e:
                print(f"❌ {numero} : {e}")
                continue
            if essai:
                suffixe = f"_expr{expr:g}" if expr is not None else ""
                cible = PRISES / f"essai_{numero}_{role_v}_{voix.replace(':', '-')}{suffixe}.wav"
            else:
                cible = SORTIE / f"{numero}_{role}.wav"
                if cible.exists():
                    shutil.move(cible, PRISES / f"{cible.stem}_{dt.datetime.now():%Y%m%d_%H%M%S}.wav")
            cible.write_bytes(audio)
            d = duree(cible)
            modele_v = "gradium-default" if voix.startswith("gradium:") else modele
            journal.write(f"{dt.datetime.now():%Y-%m-%d %H:%M},{numero},{role_v},{modele_v},{voix},{len(texte)},{d:.2f}\n")
            print(f"✅ {cible.name} : {d:.2f} s")


if __name__ == "__main__":
    main()
