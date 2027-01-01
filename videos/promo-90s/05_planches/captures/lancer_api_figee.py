"""
videos/promo-90s/05_planches/captures/lancer_api_figee.py — API de recette à l'heure du film
=============================================================================================
Lance l'API sur la base jetable de `semer_jeu_de_donnees.py`, l'horloge Python figée au
mardi 12 mai 2026 à 18 h 30 (elle avance ensuite normalement), sur 127.0.0.1:8011.
Aucun appel de modèle : clés vides, `AGENT_MODE=off`.

Usage : .venv/Scripts/python.exe -I videos/promo-90s/05_planches/captures/lancer_api_figee.py <base.sqlite> <lib_time_machine>
"""
import os
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(sys.argv[1]).resolve()
RACINE = Path(__file__).resolve().parents[4]
os.environ.update({
    "APP_ENV": "pytest_isole", "DATABASE_URL": f"sqlite:///{BASE.as_posix()}", "JWT_SECRET": "recette-film-90s",
    "TELEGRAM_BOT_TOKEN": "0:recette", "IA_GROQ_API_KEY": "", "MISTRAL_API_KEY": "", "AGENT_MODE": "off",
    "JWT_ACCESS_TTL_MIN": "1440",
})
sys.path.insert(0, str(RACINE))
sys.path.insert(0, sys.argv[2])
os.chdir(RACINE)

import time_machine  # noqa: E402

time_machine.travel(datetime(2026, 5, 12, 19, 30), tick=True).start()

import uvicorn  # noqa: E402
from app import config  # noqa: E402

assert config.DATABASE_URL.startswith("sqlite"), config.DATABASE_URL
uvicorn.run("app.api.main:app", host="127.0.0.1", port=8011, log_level="warning")
