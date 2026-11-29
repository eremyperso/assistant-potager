# Téléchargeur YouTube

Télécharge une vidéo YouTube dans le format voulu, ou seulement sa bande son.
Il utilise yt-dlp et FFmpeg. FFmpeg doit être dans le PATH : il est installé par winget sur ce poste.

## Interface web

Double-clique sur **`Telechargeur YouTube.cmd`**, ou lance `.\interface_youtube.ps1`. La page s'ouvre sur
http://127.0.0.1:8765. Elle n'écoute que ce poste et refuse les requêtes venant d'un autre site.

1. Colle le lien : l'analyse se lance seule et affiche la miniature, la durée et les qualités réelles.
2. Choisis **Vidéo** ou **Bande son seule**, puis le format, la qualité ou le débit, et un extrait si besoin.
3. Clique sur **Télécharger**. Tu peux lancer plusieurs téléchargements, ils avancent en parallèle.
   Le fichier est écrit dans le dossier indiqué. **Enregistrer** en télécharge une copie par le navigateur.

Ferme la fenêtre de console pour arrêter le serveur. Pour changer de port : `.\interface_youtube.ps1 --port 9000`.

## Ligne de commande

```powershell
.\telecharger_youtube.ps1                 # mode interactif : lien, puis menus
.\telecharger_youtube.ps1 <lien> [options]
```

Au premier appel, le lanceur crée un `.venv` propre à l'outil. Ensuite, il met yt-dlp à jour à chaque appel, car YouTube change souvent.
Les fichiers sont enregistrés par défaut dans `~\Downloads\YouTube`, sous la forme `Titre [id].ext`.

## Formats

| Vidéo `-f` | | Audio seul `--audio` | |
|---|---|---|---|
| `mp4` (défaut) | H.264 + AAC, lisible partout | `mp3` | débit `--debit 320/256/192/128` |
| `mkv` | flux d'origine sans réencodage | `m4a` | AAC, souvent sans réencodage |
| `webm` | VP9/AV1 + Opus | `opus` | flux d'origine, le plus léger |
| `mov` | pour le montage | `wav` | non compressé |
| | | `flac` | sans perte |

Qualité vidéo maximale : `-q max|2160|1440|1080|720|480|360|240|144`.

## Exemples

```powershell
.\telecharger_youtube.ps1 <lien> --infos                    # titre, durée, qualités disponibles
.\telecharger_youtube.ps1 <lien> -f mkv -q 1080
.\telecharger_youtube.ps1 <lien> --audio mp3
.\telecharger_youtube.ps1 <lien> --audio wav --debut 0:30 --fin 1:15   # extrait
.\telecharger_youtube.ps1 <lien> --audio m4a --playlist -o D:\Musique
```

Ne télécharger que des contenus dont on a le droit de se servir : les siens, ceux sous licence libre, ou avec l'accord de l'auteur.
