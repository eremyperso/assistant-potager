# Voix — promo 1 min 30

## Choix des voix

Le compte Mistral n'a que **quatre voix françaises, toutes féminines** (Marie voice_592, Manon voice_3137,
Léa voice_589, Camille voice_3141) ; aucune voix d'homme ne parle français (29/11/2026).

| Rôle | Voix | Pourquoi |
|---|---|---|
| Narrateur | **Rob** (voice_485, voix américaine qui parle français) | choisi par le porteur le 29/11 sur l'essai de l'accroche ; Manon (voice_3137) en prise 1 |
| Camille | **Camille** (voice_3141) | le prénom du personnage |
| Gaston | **Marie** (voice_592) | la voix de Gaston dans l'app : on la reconnaît |

Une voix de narrateur masculine demanderait un autre fournisseur (compatible OpenAI, `FOURNISSEURS_COMPATIBLES`)
ou un enregistrement humain.

## Script

`generer_voix.py` lit le tableau de `02_dialogues/DIALOGUES.md`, appelle l'API Mistral (modèle et clé de
`.env.dev`), écrit `wav/<#>_<rôle>.wav` (24 kHz, mono) et journalise la durée.

```
.venv/Scripts/python.exe -I videos/promo-90s/03_voix/generer_voix.py              # tout
.venv/Scripts/python.exe -I videos/promo-90s/03_voix/generer_voix.py 05b 10       # reprises
.venv/Scripts/python.exe -I videos/promo-90s/03_voix/generer_voix.py --essai narrateur voice_589 00
```

## Journal

- 29/11/2026, prise 1 : 15 répliques, 1 287 caractères (≈ 0,02 $), `voxtral-mini-tts-3-0`.
  **75,1 s** de parole (narrateur 66,9 s, Camille 5,4 s, Gaston 2,7 s) pour 90 s de film : il reste
  ≈ 15 s pour les respirations, les titres et la carte finale. **Pas encore écoutée par le porteur.**
- Essais de narrateur sur 00 et 10 : Léa 8,40 s / 5,60 s (≈ 15 % plus rapide que Manon), Marie 8,80 s /
  6,64 s ; Manon 9,44 s / 7,20 s.
- 29/11/2026, essais voix d'homme : James (voice_3150) 11,6 s / 8,7 s, trop lent ; **Rob (voice_485) 9,5 s /
  7,0 s, retenu par le porteur**.
- 29/11/2026, réglages de l'API vérifiés à l'essai (Rob, accroche 00) : `expressiveness` **accepté**
  (doc : 1,0 à 5,0) → 1,5 : 9,20 s ; 2,5 : 9,12 s ; **4 : 19,36 s, longs silences, inutilisable**.
  `phoneme_hints` **accepté** : « Telegram » à la française (`t e l e g ʁ a m`), essai 08 avec et sans.
  Autres réglages documentés : balises dans le texte `[emotion=…]`, `[pace=…]`, `[breath]` ;
  `conversation_history` (contexte audio) ; **pas d'horodatage des mots** dans la réponse de l'API
  (la « synchronisation des mots » de la console n'est pas exposée) → transcription locale.
- 29/11/2026, **prise 2 du narrateur** (décisions porteur : Rob, expressivité **au maximum (5)**, « Telegram »
  sans prononciation imposée) : 11 répliques, 1 143 caractères, **73,8 s** (+10 % sur Manon). Avec Camille
  et Gaston : **81,9 s** de parole pour 90 s, il reste ≈ 8 s de respirations et de carte finale.
  Silences internes ≤ 1,4 s (le plus long dans 00, après « à la main ») ; 06 a cinq pauses de 0,7-0,95 s.
  L'expressivité 5 est instable d'une génération à l'autre (essai à 4 : 19 s) : contrôler la durée à
  chaque reprise. Prises de Manon déplacées dans `prises/`. **Pas encore écoutée par le porteur.**
