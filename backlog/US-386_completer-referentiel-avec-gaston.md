**ID :** US-386
**Titre :** Compléter le référentiel de mon potager avec Gaston
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier
Je veux dire à Gaston les périodes, durées, familles, associations et ravageurs propres à mon potager
Afin que ses conseils suivent mon expérience, sans taper de commande sur Telegram

**Contexte fonctionnel :**
Lignes du tableau de parité (US-380) : **F1 à F4**. Ces quatre commandes Telegram n'apparaissaient pas dans le relevé initial ; elles viennent des fiches de domaine et leurs sous-commandes sont à revérifier :

| Commande | Ce qu'elle permet |
|---|---|
| `/calendrier` | Lire une culture ; régler la zone climatique, les périodes, les durées ; reprendre la nouvelle version du référentiel (`maj`) |
| `/culture` | Lire les attributs ; corriger famille, délai de retour, exposition, eau, profondeur de semis, rusticité |
| `/association` | Lister ; saisir deux cultures, l'effet, le niveau de preuve et le motif |
| `/bioagresseur` | Lister ; déclarer ; rattacher à une culture ; voir ceux qui ne sont rattachés à rien |

Aujourd'hui, Gaston renvoie vers la commande `/calendrier` de Telegram pour compléter une culture.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : Chaque lecture et chaque écriture du tableau ci-dessus se fait par Gaston, avec le même résultat que sur Telegram
- [ ] CA2 : La carte montre l'avant et l'après, avec l'unité relue en clair (cm, jours, années, °C, mois)
- [ ] CA3 : Une valeur prise dans une liste (exposition, besoin en eau, effet d'une association, type de ravageur, fréquence, zone) est proposée en boutons. Une valeur inconnue est redemandée, jamais remplacée
- [ ] CA4 : La valeur enregistrée vient du jardinier. Gaston ne propose jamais un chiffre agronomique de son cru
- [ ] CA5 : La portée de la modification est celle de Telegram et la carte la dit : pour ce potager, ou pour toutes les cultures d'une famille dans le cas du délai de retour
- [ ] CA6 : La reprise du référentiel (`maj`) montre l'avant et l'après, et offre « remplacer » ou « garder ma version », comme sur Telegram
- [ ] CA7 : Une culture inconnue est refusée ou acceptée dans les mêmes cas que sur Telegram, avec une explication. Aucune voie nouvelle d'ajout de culture n'est créée
- [ ] CA8 : Ces réglages ne changent ni les pieds, ni les lots, ni les récoltes, pour une culture végétative comme reproductrice
- [ ] CA9 : Aucune réponse de Gaston ne renvoie plus vers `/calendrier`, `/culture`, `/association` ou `/bioagresseur`
- [ ] CA10 : Corpus `doc_app`, aide et guide mis à jour, en particulier `calendrier-et-zone-climatique.md` et `cultures-familles-et-rotation.md`
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : non
- Dépendances : US-380, US-344 ; US-289 (CA7, repris ici pour ces commandes) ; US-279 (reprise du référentiel)
- Certains attendus de l'évaluation du compagnon citent la commande `/calendrier` de Telegram : à réviser avec le porteur au moment de cette US, jamais en cours de mesure
- Modèle / effort conseillé : **Sonnet 5.5, `medium`** — nombreuses petites écritures à sortir du bot

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scénario: Compléter une période de plantation
  Given la période de plantation de la tomate n'est pas renseignée
  When je dis à Gaston "je plante les tomates de mai à juin"
  Then la carte indique "Tomate · plantation : non renseignée → mai à juin"
  When je confirme
  Then le calendrier de la tomate porte cette période

Scénario: Saisir une association
  When je dis "tomate et basilic vont bien ensemble"
  Then Gaston demande ce qui manque, avec les choix de Telegram
  And rien n'est enregistré avant ma confirmation
```

**Labels :** `us`, `compagnon`, `pwa`, `referentiel`, `calendrier`
