"""Interface web locale du téléchargeur YouTube.

Serveur HTTP de la bibliothèque standard, écoutant sur 127.0.0.1 uniquement : la
page (interface_youtube.html) dialogue avec lui en JSON, chaque téléchargement
tourne dans un fil séparé et la page interroge sa progression.

    python serveur_youtube.py            # ouvre http://127.0.0.1:8765
    python serveur_youtube.py --port 9000 --sans-navigateur
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import telecharger_youtube as moteur

PAGE = Path(__file__).with_name("interface_youtube.html")
taches: dict[str, dict] = {}
verrou = threading.Lock()


def _maj(id_tache: str, **champs) -> None:
    with verrou:
        taches[id_tache].update(champs)


def _executer(id_tache: str, demande: dict) -> None:
    """Fil d'exécution d'un téléchargement : traduit les événements yt-dlp en état de tâche."""
    passes = {"n": 0}

    def suivi(d: dict) -> None:
        statut = d.get("status")
        if statut == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            fait = d.get("downloaded_bytes", 0)
            info = d.get("info_dict") or {}
            _maj(id_tache, etat="telechargement",
                 pourcentage=round(fait / total * 100, 1) if total else None,
                 vitesse=f"{moteur._taille(d.get('speed'))}/s" if d.get("speed") else "",
                 restant=moteur._duree(d.get("eta")) if d.get("eta") else "",
                 message=f"Piste {passes['n'] + 1} — {info.get('title', '')}")
        elif statut == "finished":
            passes["n"] += 1
        elif statut == "traitement":
            _maj(id_tache, etat="traitement", pourcentage=None, vitesse="", restant="",
                 message="Conversion avec FFmpeg…")

    try:
        est_audio = demande.get("type") == "audio"
        fichiers = moteur.telecharger(
            demande["url"],
            Path(demande.get("dossier") or moteur.DOSSIER_DEFAUT).expanduser(),
            video=demande.get("format_video", "mp4"),
            qualite=str(demande.get("qualite", "max")),
            audio=demande.get("format_audio", "mp3") if est_audio else None,
            debit=str(demande.get("debit", "320")),
            debut=demande.get("debut") or None,
            fin=demande.get("fin") or None,
            playlist=bool(demande.get("playlist")),
            suivi=suivi,
        )
        fichiers = [f for f in fichiers if os.path.exists(f)]
        _maj(id_tache, etat="termine", pourcentage=100, vitesse="", restant="",
             message=f"{len(fichiers)} fichier(s) prêt(s)",
             fichiers=[{"nom": Path(f).name, "chemin": f, "taille": moteur._taille(os.path.getsize(f))}
                       for f in fichiers])
    except Exception as e:  # noqa: BLE001 — toute erreur doit remonter à la page
        message = str(e).replace("ERROR: ", "").strip()
        _maj(id_tache, etat="erreur", pourcentage=None, message=message or type(e).__name__)


def _ouvrir_dossier(chemin: Path) -> None:
    if sys.platform == "win32":
        os.startfile(chemin)  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(chemin)])
    else:
        subprocess.Popen(["xdg-open", str(chemin)])


class Gestionnaire(BaseHTTPRequestHandler):
    server_version = "TelechargeurYouTube/1.0"

    def log_message(self, *_):  # journal HTTP muet : la console reste lisible
        pass

    def _json(self, donnees: dict | list, code: int = 200) -> None:
        corps = json.dumps(donnees, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def _lire_corps(self) -> dict:
        longueur = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(longueur) or b"{}")

    def _origine_locale(self) -> bool:
        """Refuse les requêtes envoyées par un autre site ouvert dans le navigateur."""
        origine = self.headers.get("Origin")
        hote = self.headers.get("Host", "")
        return (origine is None or urlparse(origine).netloc == hote) and hote.split(":")[0] in ("127.0.0.1", "localhost")

    def do_GET(self) -> None:
        if not self._origine_locale():
            return self._json({"erreur": "origine refusée"}, 403)
        url = urlparse(self.path)
        if url.path == "/":
            corps = PAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)
        elif url.path == "/api/config":
            self._json({"dossier": str(moteur.DOSSIER_DEFAUT),
                        "formats_video": moteur.FORMATS_VIDEO, "formats_audio": moteur.FORMATS_AUDIO,
                        "qualites": moteur.QUALITES, "debits": moteur.DEBITS_MP3})
        elif url.path.startswith("/api/taches/"):
            with verrou:
                tache = taches.get(url.path.rsplit("/", 1)[-1])
                tache = dict(tache) if tache else None
            if not tache:
                return self._json({"erreur": "tâche inconnue"}, 404)
            tache["fichiers"] = [{k: v for k, v in f.items() if k != "chemin"} for f in tache.get("fichiers", [])]
            self._json(tache)
        elif url.path == "/api/fichier":
            self._envoyer_fichier(parse_qs(url.query))
        else:
            self._json({"erreur": "introuvable"}, 404)

    def _envoyer_fichier(self, params: dict) -> None:
        """Ne sert que les fichiers produits par une tâche de cette session."""
        with verrou:
            tache = taches.get((params.get("tache") or [""])[0]) or {}
            fichiers = tache.get("fichiers", [])
        try:
            chemin = Path(fichiers[int((params.get("n") or ["0"])[0])]["chemin"])
        except (IndexError, ValueError):
            return self._json({"erreur": "fichier inconnu"}, 404)
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(chemin.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(chemin.stat().st_size))
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(chemin.name)}")
        self.end_headers()
        with chemin.open("rb") as f:
            while bloc := f.read(1 << 20):
                self.wfile.write(bloc)

    def do_POST(self) -> None:
        if not self._origine_locale():
            return self._json({"erreur": "origine refusée"}, 403)
        try:
            demande = self._lire_corps()
        except json.JSONDecodeError:
            return self._json({"erreur": "JSON invalide"}, 400)

        if self.path == "/api/infos":
            try:
                infos = moteur.lire_infos(demande.get("url", ""), bool(demande.get("playlist")))
                self._json(moteur.resumer_infos(infos))
            except Exception as e:  # noqa: BLE001
                self._json({"erreur": str(e).replace("ERROR: ", "")}, 400)
        elif self.path == "/api/telecharger":
            if not demande.get("url"):
                return self._json({"erreur": "lien manquant"}, 400)
            id_tache = uuid.uuid4().hex[:12]
            with verrou:
                taches[id_tache] = {"id": id_tache, "etat": "attente", "pourcentage": 0, "message": "Démarrage…",
                                    "fichiers": [], "cree": time.time(), "dossier": str(
                                        Path(demande.get("dossier") or moteur.DOSSIER_DEFAUT).expanduser())}
            threading.Thread(target=_executer, args=(id_tache, demande), daemon=True).start()
            self._json({"id": id_tache})
        elif self.path == "/api/ouvrir-dossier":
            chemin = Path(demande.get("dossier") or moteur.DOSSIER_DEFAUT).expanduser()
            chemin.mkdir(parents=True, exist_ok=True)
            _ouvrir_dossier(chemin)
            self._json({"ok": True})
        else:
            self._json({"erreur": "introuvable"}, 404)


def main() -> None:
    p = argparse.ArgumentParser(description="Interface web du téléchargeur YouTube.")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--sans-navigateur", action="store_true", help="ne pas ouvrir le navigateur")
    args = p.parse_args()

    serveur = ThreadingHTTPServer(("127.0.0.1", args.port), Gestionnaire)
    adresse = f"http://127.0.0.1:{args.port}"
    print(f"Téléchargeur YouTube : {adresse}   (Ctrl+C pour arrêter)")
    if not args.sans_navigateur:
        threading.Timer(0.6, webbrowser.open, args=(adresse,)).start()
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt.")


if __name__ == "__main__":
    main()
