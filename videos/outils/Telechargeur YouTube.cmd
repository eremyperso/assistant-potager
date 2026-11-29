@echo off
rem Double-clic : lance l'interface web du téléchargeur YouTube dans le navigateur.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0interface_youtube.ps1" %*
