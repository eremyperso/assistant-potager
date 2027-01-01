"""Essai de voix de narrateur masculines chez un fournisseur compatible OpenAI (promo 1 min 30).

Lit FOURNISSEUR_OAI_BASE_URL / FOURNISSEUR_OAI_API_KEY dans `.env.dev`, génère la réplique demandée avec
plusieurs voix, écrit `prises/essai_oai_<réplique>_<voix>.wav` et affiche la durée. N'écrase rien du film.

    .venv/Scripts/python.exe -I videos/promo-90s/03_voix/essai_openai.py 03 --dry-run
    .venv/Scripts/python.exe -I videos/promo-90s/03_voix/essai_openai.py 03 onyx ash echo ballad
"""
from __future__ import annotations

import sys
from pathlib import Path

import httpx
from dotenv import dotenv_values

sys.path.insert(0, str(Path(__file__).parent))
import generer_voix as g  # noqa: E402

MODELE = "gpt-4o-mini-tts"  # seul modèle OpenAI qui accepte `instructions` (accent, ton)
VOIX_PAR_DEFAUT = ["onyx", "ash", "echo", "ballad"]
CONSIGNES = (
    "Voix d'homme française, accent français natif de France, sans accent anglais ni américain. "
    "Ton chaleureux et posé de narrateur de film promotionnel. Prononce 'semis' comme 'sémi' "
    "(le s final est muet), 'godets' comme 'godé' et 'repiquage' à la française."
)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    sec = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]
    numero = args[0] if args else "03"
    voix = args[1:] or VOIX_PAR_DEFAUT
    texte = next((t for n, _, t in g.repliques() if n == numero), None)
    if texte is None:
        sys.exit(f"Réplique {numero} introuvable dans DIALOGUES.md")
    total = len(texte) * len(voix)
    print(f"réplique {numero} : {len(texte)} caractères × {len(voix)} voix = {total} caractères, modèle {MODELE}")
    if sec:
        print("--dry-run : aucun appel.")
        return

    env = dotenv_values(g.RACINE / ".env.dev")
    cle = env.get("FOURNISSEUR_OAI_API_KEY") or ""
    base = (env.get("FOURNISSEUR_OAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    if not cle:
        sys.exit("FOURNISSEUR_OAI_API_KEY absente de .env.dev")

    g.PRISES.mkdir(exist_ok=True)
    with httpx.Client(timeout=90) as client:
        for v in voix:
            r = client.post(f"{base}/audio/speech", headers={"Authorization": f"Bearer {cle}"},
                            json={"model": MODELE, "voice": v, "input": texte,
                                  "instructions": CONSIGNES, "response_format": "wav"})
            if r.status_code != 200:
                print(f"❌ {v} : HTTP {r.status_code} {r.text[:200]}")
                continue
            cible = g.PRISES / f"essai_oai_{numero}_{v}.wav"
            cible.write_bytes(r.content)
            print(f"✅ {cible.name} : {g.duree(cible):.2f} s")


if __name__ == "__main__":
    main()
