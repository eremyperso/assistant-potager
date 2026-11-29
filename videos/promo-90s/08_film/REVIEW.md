# REVIEW — v1 du film 9:16 (29/11/2026)

- 94,0 s, 1080 × 1920, 19 plans construits depuis `05_planches/generer_planches.py` par `outils/construire.py` :
  chaque élément de premier niveau d'une planche = un calque animé, entrée calée sur un mot de la voix
  (`REPERES`) ; cadre en lente poussée (×1,035), sortie floutée 0,25 s, coupe sèche sur l'alerte (S06_P02).
- Zone sûre des plateformes (y 288-1248, x 120-888, 780 sous 840) respectée : `check` 0 erreur, 0 hors zone ;
  première image = l'accroche « Les autres te demandent. » (plus de logo d'ouverture).
- Avertissements gardés : `text_below_floor` = texte de l'intérieur des téléphones (décor ; l'information lue
  passe par les cartes agrandies) ; `contrast_aa_failure` = textes secondaires de l'app ; `line_unread`.
- Son : 15 voix (narrateur Rob, Camille, Gaston), musique « A Quiet Night in the Realm of Magic » (-25 dB,
  baissée à 25 % pendant l'alerte, fondu final 2 s), 10 bruitages (crédit CC BY du swish). **Mesuré, pas écouté.**
  Niveau final à -14 LUFS après rendu.
- Non vérifié : lecture complète en mouvement, rythme réel des entrées ; rendu MP4 pas fait.
