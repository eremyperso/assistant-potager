**ID :** US-398
**Titre :** Rattacher chaque geste à la culture en place qu'il concerne
**Épic :** ÉPIC 24 — Un seul lecteur

**Story :**
En tant que jardinier
Je veux que mes soins, récoltes, pertes et fins de culture aillent à la bonne culture, même quand j'en ai deux semblables
Afin de retrouver chaque geste au bon endroit et d'avoir un carnet juste pour chaque semis

**Contexte fonctionnel :**
L'audit (cause C7) montre qu'un geste visait des mots, pas une culture en place. Étapes touchées : 46, 62, 65, 72, 100, 113, 131. Conséquences constatées :

- un arrosage de tomates, avec deux variétés sur la même planche, est noté sans parcelle ni culture (INC-028) ;
- deux semis de haricots sur une même planche mélangent leurs carnets et leurs récoltes (INC-031) ;
- un lot déjà déplacé est encore proposé à son ancienne place.

L'US-364 rattache déjà les gestes sans ambiguïté. Depuis les US-394 à 396, le modèle voit les cultures en place et peut désigner la bonne. Cette US fait tenir ce lien jusqu'au carnet et aux écrans.

**Critères d'acceptance :**

*Viser la bonne culture*
- [ ] CA1 : Un geste confirmé sur une culture en place est enregistré avec son lien vers cette culture précise, et non seulement avec son nom
- [ ] CA2 : La carte nomme la culture visée de façon reconnaissable quand plusieurs se ressemblent : variété, parcelle et date d'installation (« haricots semés le 18 juillet »)
- [ ] CA3 : Le jardinier peut désigner une culture par son rang, sa date, sa variété ou sa parcelle. C'est le modèle qui fait le lien avec les cultures en place ; aucune règle sur les mots n'est ajoutée
- [ ] CA4 : Une seule culture possible : elle est retenue et montrée comme déduite sur la carte, sans question

*Récoltes, pertes et fins de culture*
- [ ] CA5 : Plusieurs cultures possibles : les cultures réelles sont proposées au choix. Le geste n'est pas écrit sur l'une d'elles d'office
- [ ] CA6 : Le jardinier peut répondre « sans préciser » pour une récolte entre plusieurs variétés d'une même planche. Elle est notée sans variété : le total de la culture est juste et le reste par variété n'est plus donné comme sûr. Quand le total arrive à zéro, toutes ces variétés sont terminées
- [ ] CA7 : Une culture installée après la date du geste n'est ni proposée ni retenue
- [ ] CA8 : Une fin de culture ne clôt que les cultures visées ; les autres cultures de la planche, et l'autre semis de la même culture, restent en place

*Soins et observations*
- [ ] CA9 : Un soin sur une culture présente en plusieurs variétés ou semis sur **une seule** planche est noté une fois, avec la planche, sans question. Il apparaît au carnet de chaque culture concernée
- [ ] CA10 : Si la culture est sur **plusieurs** planches, la question de la planche est posée, avec « toutes » parmi les choix (US-396, CA14)
- [ ] CA11 : Un message qui porte plusieurs cultures rattache chacune à sa planche, avec le même résultat que si elles étaient dites une par une. Aucun geste n'est noté en double (INC-028, étape 62)

*Lots de pépinière*
- [ ] CA12 : Un lot déplacé est proposé à sa nouvelle place. Un déplacement peut viser plusieurs lots en une seule demande
- [ ] CA13 : Une plantation dont la variété n'est pas dite est liée au lot s'il n'y en a qu'un possible, et l'indique sur la carte ; s'il y en a plusieurs, le lot est demandé. Le nombre planté sort du lot

*Retrouver et corriger*
- [ ] CA14 : Le carnet et la carte bilan d'une culture ne montrent que ses propres gestes et récoltes. Deux semis successifs sur la même planche ont deux carnets distincts (INC-031)
- [ ] CA15 : Un geste au sol noté sans parcelle reste visible au Journal et peut recevoir sa parcelle et sa culture par une correction ; il rejoint alors le carnet de cette culture (INC-028)
- [ ] CA16 : Les gestes déjà au carnet ne sont pas réécrits. Sans lien enregistré, ils suivent les règles actuelles ; un geste antérieur à l'installation d'une culture ne lui est jamais attribué

*Cycle de vie*
- [ ] CA17 : **Végétatif** : une récolte comptée retire les pieds de la seule culture visée. **Reproducteur**, semé en place ou planté : première récolte et suivantes s'ajoutent au rendement de la culture visée, dont les pieds restent jusqu'à une perte ou une fin de culture
- [ ] CA18 : Un semis en pleine terre n'est jamais « à repiquer » ni proposé comme lot de pépinière

*Vérifier*
- [ ] CA19 : Des tests sans appel payant couvrent CA1 à CA18, avec des phrases inventées. `rejouer_saison.py --simule` reste à 100 %
- [ ] CA20 : Les fiches `enregistrer-un-geste.md`, `parcelles-et-plan.md`, `journal-et-corrections.md` et `pepiniere-par-lot.md`, l'aide et le guide sont relus et corrigés dans la même livraison
- [ ] CA type : La fiche culture garde sa présentation actuelle et reste lisible à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement, consultation, interaction Telegram
- Migration BDD requise : à confirmer. Un soin qui concerne plusieurs cultures (CA9) peut demander plusieurs liens pour un geste ; le signaler au porteur avant de l'ajouter
- Dépendances : US-397, US-364, US-394, US-396
- **Décisions antérieures précisées** : l'US-364 (CA4) ne posait jamais de question pour un soin ; la question de la planche vient de l'US-396 (CA14), validée le 02/01. Planter sans variété laissait les godets au lot (07/10) ; remplacé par CA13 (audit, § 8)
- CA6 découle du principe de l'US-402 (un reste n'est donné que s'il est sûr) et de l'étape 75, où la fin est déjà acquise
- Répond à INC-028 et INC-031
- Hors périmètre : calcul des quantités (US-397), réponses aux questions (US-399), rattacher en masse les anciens gestes
- Modèle / effort conseillé : **Sonnet 5.6, `high`** ; ni Opus ni Fable requis

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Scenario: un soin sur deux variétés de la même planche
  Given deux variétés de poivrons en place sur la planche sud
  When je note un arrosage des poivrons et je confirme
  Then un seul arrosage est noté, planche sud
  And il apparaît au carnet des deux variétés

Scenario: deux semis de la même culture
  Given des petits pois semés le 1er mars puis le 10 avril sur la planche est
  When je note une récolte de 900 g en désignant le semis d'avril et je confirme
  Then les 900 g s'ajoutent au rendement du semis d'avril
  And le carnet du semis de mars ne change pas
  And aucun nombre de pieds ne change

Scenario: plusieurs cultures possibles
  Given des courges en place sur la planche nord et sur la planche ouest
  When je note une récolte de courges sans dire où
  Then la carte propose les deux cultures
  And rien n'est écrit avant mon choix

Scenario: fin d'un seul semis
  Given deux semis de petits pois en place sur la planche est
  When je note la fin du semis de mars et je confirme
  Then ce semis est terminé
  And celui d'avril reste en place

Scenario: récolte végétative comptée
  Given 10 laitues romaines et 6 laitues pommées sur la même planche
  When je note une récolte de 4 romaines et je confirme
  Then il reste 6 romaines et 6 pommées
```

**Labels :** `us`, `compagnon`, `enregistrement`, `cycle-de-vie`, `bot`, `pwa`
