"""Télécharge une vidéo YouTube dans le format choisi, ou seulement sa bande son.

Repose sur yt-dlp (téléchargement) et FFmpeg (fusion et conversion).

Exemples :
    python telecharger_youtube.py                      # mode interactif
    python telecharger_youtube.py URL                  # vidéo MP4, meilleure qualité
    python telecharger_youtube.py URL -f mkv -q 720
    python telecharger_youtube.py URL --audio mp3
    python telecharger_youtube.py URL --audio flac -o D:\\Musique
    python telecharger_youtube.py URL --infos          # titre, durée, qualités disponibles
    python telecharger_youtube.py URL --debut 0:30 --fin 1:15 --audio wav
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Callable

try:
    import yt_dlp
except ImportError:
    sys.exit("yt-dlp est absent : lancer telecharger_youtube.ps1, ou « pip install -r requirements.txt ».")

FORMATS_VIDEO = {
    "mp4": "MP4 (H.264 + AAC) — lisible partout",
    "mkv": "MKV — garde les flux d'origine sans réencodage",
    "webm": "WebM (VP9/AV1 + Opus) — format natif YouTube",
    "mov": "MOV — pratique pour le montage (Final Cut, Premiere)",
}
FORMATS_AUDIO = {
    "mp3": "MP3 — universel, avec perte",
    "m4a": "M4A (AAC) — souvent sans réencodage depuis YouTube",
    "opus": "Opus — le flux d'origine YouTube, le plus léger",
    "wav": "WAV — non compressé, pour le montage",
    "flac": "FLAC — sans perte, compressé",
}
QUALITES = ["max", "2160", "1440", "1080", "720", "480", "360", "240", "144"]
DEBITS_MP3 = ["320", "256", "192", "128"]
DOSSIER_DEFAUT = Path.home() / "Downloads" / "YouTube"


def _secondes(horodatage: str | None) -> float | None:
    """Convertit « 1:02:03 », « 2:30 » ou « 45 » en secondes."""
    if not horodatage:
        return None
    total = 0.0
    for morceau in horodatage.strip().split(":"):
        total = total * 60 + float(morceau)
    return total


def _duree(secondes: float | None) -> str:
    if not secondes:
        return "?"
    s = int(secondes)
    h, reste = divmod(s, 3600)
    m, s = divmod(reste, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _taille(octets: float | None) -> str:
    if not octets:
        return "?"
    for unite in ("o", "Ko", "Mo", "Go"):
        if octets < 1024:
            return f"{octets:.0f} {unite}"
        octets /= 1024
    return f"{octets:.1f} To"


def lire_infos(url: str, playlist: bool = False) -> dict:
    """Lit les métadonnées sans rien télécharger (playlist : liste plate, rapide)."""
    options = {"quiet": True, "no_warnings": True, "noplaylist": not playlist,
               "extract_flat": "in_playlist"}
    with yt_dlp.YoutubeDL(options) as ydl:
        return ydl.extract_info(url, download=False)


def resumer_infos(infos: dict) -> dict:
    """Réduit les métadonnées yt-dlp à ce qu'affichent le terminal et l'interface web."""
    if infos.get("_type") == "playlist":
        entrees = list(infos.get("entries") or [])
        return {"playlist": True, "titre": infos.get("title"), "chaine": infos.get("uploader"),
                "nb_videos": len(entrees), "miniature": (infos.get("thumbnails") or [{}])[-1].get("url"),
                "qualites": [], "audio": None, "duree": None}

    hauteurs: dict[int, float] = {}
    for f in infos.get("formats", []):
        h = f.get("height")
        if f.get("vcodec") not in (None, "none") and h:
            taille = f.get("filesize") or f.get("filesize_approx") or 0
            hauteurs[h] = max(hauteurs.get(h, 0), taille)

    audios = [f for f in infos.get("formats", [])
              if f.get("vcodec") == "none" and f.get("acodec") not in (None, "none")]
    meilleur = max(audios, key=lambda f: f.get("abr") or 0) if audios else None
    return {
        "playlist": False,
        "titre": infos.get("title"),
        "chaine": infos.get("uploader"),
        "duree": _duree(infos.get("duration")),
        "miniature": infos.get("thumbnail"),
        "qualites": [{"hauteur": h, "taille": _taille(hauteurs[h])} for h in sorted(hauteurs, reverse=True)],
        "audio": {"codec": meilleur.get("acodec"), "debit": round(meilleur.get("abr") or 0)} if meilleur else None,
    }


def afficher_infos(infos: dict) -> None:
    r = resumer_infos(infos)
    print(f"\n  {r['titre']}")
    if r["playlist"]:
        print(f"  Playlist de {r['nb_videos']} vidéos — utiliser --playlist\n")
        return
    print(f"  Chaîne : {r['chaine']}   Durée : {r['duree']}")
    if r["qualites"]:
        print("  Qualités vidéo disponibles :")
        for q in r["qualites"]:
            print(f"    {q['hauteur']}p   (~{q['taille']} pour l'image seule)")
    if r["audio"]:
        print(f"  Meilleure piste audio : {r['audio']['codec']} ~{r['audio']['debit']} kb/s")
    print()


def _selecteur_video(conteneur: str, qualite: str) -> str:
    """Construit la chaîne de sélection yt-dlp pour la vidéo."""
    borne = "" if qualite == "max" else f"[height<={qualite}]"
    if conteneur in ("mp4", "mov"):
        # Préférer H.264 + AAC : évite un réencodage et reste compatible partout.
        return (f"bv*{borne}[vcodec^=avc1]+ba[acodec^=mp4a]/"
                f"bv*{borne}[ext=mp4]+ba[ext=m4a]/bv*{borne}+ba/b{borne}")
    if conteneur == "webm":
        return f"bv*{borne}[ext=webm]+ba[ext=webm]/bv*{borne}+ba/b{borne}"
    return f"bv*{borne}+ba/b{borne}"


def _progression(d: dict) -> None:
    if d["status"] == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        fait = d.get("downloaded_bytes", 0)
        pct = f"{fait / total * 100:5.1f} %" if total else "  ... "
        vitesse = d.get("speed")
        vitesse = f"{_taille(vitesse)}/s" if vitesse else ""
        print(f"\r  Téléchargement {pct}  {_taille(fait)} / {_taille(total)}  {vitesse}      ",
              end="", flush=True)
    elif d["status"] == "finished":
        print("\r  Téléchargement terminé, traitement FFmpeg…" + " " * 30)


def telecharger(url: str, dossier: Path, *, video: str | None = "mp4", qualite: str = "max",
                audio: str | None = None, debit: str = "320", debut: str | None = None,
                fin: str | None = None, playlist: bool = False,
                suivi: Callable[[dict], None] | None = None) -> list[str]:
    """Télécharge la vidéo (format `video`) ou la seule bande son (format `audio`).

    `suivi` reçoit les événements de progression de yt-dlp (téléchargement, puis
    `{"status": "traitement"}` pendant FFmpeg) ; sans lui, la progression s'affiche
    dans le terminal. Renvoie les chemins des fichiers finaux.
    """
    if not shutil.which("ffmpeg"):
        print("  ⚠ FFmpeg introuvable : fusion et conversion impossibles, résultat dégradé.")

    dossier.mkdir(parents=True, exist_ok=True)
    fichiers: list[str] = []

    def _traitement(d: dict) -> None:
        if suivi and d.get("status") == "started":
            suivi({"status": "traitement", "etape": d.get("postprocessor")})

    options: dict = {
        "outtmpl": str(dossier / "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": not playlist,
        "progress_hooks": [suivi or _progression],
        "postprocessor_hooks": [_traitement],
        "post_hooks": [fichiers.append],
        "quiet": True,
        "no_warnings": True,
        "windowsfilenames": True,
        "postprocessors": [],
    }

    if audio:
        options["format"] = "ba[ext=m4a]/ba" if audio == "m4a" else "ba/b"
        extraction = {"key": "FFmpegExtractAudio", "preferredcodec": audio}
        if audio == "mp3":
            extraction["preferredquality"] = debit
        options["postprocessors"].append(extraction)
    else:
        options["format"] = _selecteur_video(video, qualite)
        options["merge_output_format"] = "mov" if video == "mov" else video
        if video == "mov":
            options["postprocessors"].append({"key": "FFmpegVideoRemuxer", "preferedformat": "mov"})

    options["postprocessors"].append({"key": "FFmpegMetadata", "add_metadata": True})

    if debut or fin:
        from yt_dlp.utils import download_range_func
        options["download_ranges"] = download_range_func(
            None, [(_secondes(debut) or 0, _secondes(fin) or float("inf"))])
        options["force_keyframes_at_cuts"] = True

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])
    if not suivi:
        print(f"  ✔ Fichier enregistré dans {dossier}\n")
    return fichiers


def _choisir(question: str, choix: dict[str, str] | list[str], defaut: str) -> str:
    cles = list(choix)
    print(question)
    for i, cle in enumerate(cles, 1):
        libelle = choix[cle] if isinstance(choix, dict) else cle
        marque = "  (défaut)" if cle == defaut else ""
        print(f"   {i}. {libelle}{marque}")
    reponse = input("  > ").strip().lower()
    if reponse.isdigit() and 1 <= int(reponse) <= len(cles):
        return cles[int(reponse) - 1]
    return reponse if reponse in cles else defaut


def mode_interactif() -> None:
    print("=== Téléchargeur YouTube ===")
    url = input("Lien YouTube : ").strip()
    if not url:
        return
    try:
        afficher_infos(lire_infos(url))
    except yt_dlp.utils.DownloadError as e:
        sys.exit(f"  Lien illisible : {e}")

    type_ = _choisir("Que veux-tu récupérer ?",
                     {"video": "La vidéo", "audio": "Uniquement la bande son"}, "video")
    kwargs: dict = {}
    if type_ == "audio":
        kwargs["audio"] = _choisir("Format audio :", FORMATS_AUDIO, "mp3")
        if kwargs["audio"] == "mp3":
            kwargs["debit"] = _choisir("Débit MP3 (kb/s) :", DEBITS_MP3, "320")
    else:
        kwargs["video"] = _choisir("Format vidéo :", FORMATS_VIDEO, "mp4")
        kwargs["qualite"] = _choisir("Qualité maximale :", QUALITES, "max")

    extrait = input("Extrait seulement ? début-fin (ex. 0:30-1:15), Entrée pour tout : ").strip()
    if "-" in extrait:
        kwargs["debut"], kwargs["fin"] = (p.strip() or None for p in extrait.split("-", 1))

    dossier = input(f"Dossier de sortie [{DOSSIER_DEFAUT}] : ").strip()
    telecharger(url, Path(dossier) if dossier else DOSSIER_DEFAUT, **kwargs)


def main() -> None:
    if len(sys.argv) == 1:
        mode_interactif()
        return

    p = argparse.ArgumentParser(description="Télécharge une vidéo YouTube ou sa bande son.")
    p.add_argument("url", help="lien YouTube (vidéo, Short ou playlist avec --playlist)")
    p.add_argument("-f", "--format", choices=FORMATS_VIDEO, default="mp4", help="format vidéo (défaut mp4)")
    p.add_argument("-q", "--qualite", choices=QUALITES, default="max", help="hauteur maximale (défaut max)")
    p.add_argument("-a", "--audio", choices=FORMATS_AUDIO, help="n'exporter que la bande son, dans ce format")
    p.add_argument("--debit", choices=DEBITS_MP3, default="320", help="débit MP3 en kb/s (défaut 320)")
    p.add_argument("--debut", help="début de l'extrait (ex. 1:30)")
    p.add_argument("--fin", help="fin de l'extrait (ex. 2:45)")
    p.add_argument("-o", "--sortie", type=Path, default=DOSSIER_DEFAUT, help=f"dossier (défaut {DOSSIER_DEFAUT})")
    p.add_argument("--playlist", action="store_true", help="télécharger toute la playlist")
    p.add_argument("--infos", action="store_true", help="afficher titre, durée et qualités, sans télécharger")
    args = p.parse_args()

    try:
        if args.infos:
            afficher_infos(lire_infos(args.url, args.playlist))
            return
        telecharger(args.url, args.sortie, video=args.format, qualite=args.qualite,
                    audio=args.audio, debit=args.debit, debut=args.debut, fin=args.fin,
                    playlist=args.playlist)
    except yt_dlp.utils.DownloadError as e:
        sys.exit(f"  Échec : {e}")
    except KeyboardInterrupt:
        sys.exit("\n  Interrompu.")


if __name__ == "__main__":
    main()
