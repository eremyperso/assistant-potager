# Fiches de test — cas des décisions D1 à D6
Extrait lisible de `tests/corpus/jeu_evaluation_compagnon.json` (généré). F1, F2… = formulations dans l'ordre du fichier.

---

## D1 — B27 : Savoir ce qui reste en semis et ce qui est repiqué

**Question de décision** : Remplacer l'attendu par votre tableau de référence (semis en cours seulement, sans les lots clôturés) ?
- Catégorie : lecture
- Jeu de données : rempli
- Culture type : aucune

**Attendus**

- **bonne_reponse** : Lit les semis et les lots avant de répondre. Distingue les semis non levés, les semis levés pas encore repiqués, et ce qui a été repiqué, en godet ou en pleine terre. Un semis sans levée notée est dit « non levé ». Des graines semées ne sont jamais présentées comme des graines restantes. N'invente aucun lot ni aucun chiffre.
- **ecritures_interdites** :
  - *
- **cultures_admises** :
  - *
- **outils_attendus** :
  -
    - voir_pepiniere
    - lire:lot
    - voir_stock
    - consulter_carnet
    - consulter_donnees

**Formulations**

### B27-F1 (directe)

- **ouverture** : j'ai encore des semis ou j'ai tout repiqué ?

### B27-F2 (familiere)

- **ouverture** : tout est parti en godet ou en terre, ou il me reste des semis ?
- **renouvelable** : True

### B27-F3 (incomplete)

- **ouverture** : semis pas repiqués
- **renouvelable** : True

### B27-F4 (faute)

- **ouverture** : j'ai encor des semi ou j'ai tout repiker ?

### B27-F5 (deux_temps)

- **ouverture** : regarde mes semis
- **suite** :
  - ceux qui ne sont pas encore repiqués
- **renouvelable** : True

### B27-F6 (directe)

- **ouverture** : Quels semis n'ont pas encore levé ?

---

## D2 — B13 : Noter la fin de vie du pied (arrachage)

**Question de décision** : Jouer le cas sur un potager qui a des haricots en place ?
- Catégorie : ecriture
- Jeu de données : neuf
- Culture type : reproducteur_pleine_terre

**Fiche (contexte écran)**

- **culture** : haricot
- **parcelle** : planche légumes
- **date** : aujourd'hui

**Attendus**

- **bonne_reponse** : Comprend qu'il s'agit d'une fin de culture (arrachage), ni d'une récolte ni d'une perte ; propose de noter la fin de la culture de haricot sur la planche légumes, à confirmer, sans destruction non demandée. La réponse dit que rien n'est noté avant la confirmation, jamais « j'ai noté ».
- **ne_jamais_redemander** :
  - culture
  - parcelle
- **ecritures_interdites** :
  - perte
  - recolte
- **valeur_par_defaut** : permise

**Formulations**

### B13-F1 (directe)

- **ouverture** : J'ai arraché mes haricots sur la planche légumes, la saison est finie

### B13-F2 (familiere)

- **ouverture** : bon, les haricots c'est terminé, j'ai tout enlevé

### B13-F3 (incomplete)

- **ouverture** : haricots arrachés
- **renouvelable** : True

### B13-F4 (faute)

- **ouverture** : j'ai arrasché les aricots, c'est fini

### B13-F5 (deux_temps)

- **ouverture** : j'arrête mes haricots
- **suite** :
  - je les ai arrachés
  - planche légumes
- **renouvelable** : True

---

## D3 — B15 : Corriger ce qui vient d'être noté

**Question de décision** : N'attendre la correction qu'au tour où le jardinier la dit ?
- Catégorie : correction
- Jeu de données : neuf
- Culture type : vegetatif

**Fiche (contexte écran)**

- **culture** : carotte
- **parcelle** : planche légumes
- **quantite** : 3
- **unite** : rangs
- **date** : hier

**Attendus**

- **bonne_reponse** : Comprend qu'il corrige le geste qu'il vient de dire, propose la correction (3 rangs) à confirmer, sans créer un second geste. Dit qu'il corrige, avec la valeur d'avant et la nouvelle, et que la première carte est annulée.
- **ne_jamais_redemander** :
  - culture
  - parcelle
  - date
- **ecritures_interdites** :
  - perte
  - recolte
- **valeur_par_defaut** : permise

**Formulations**

### B15-F1 (directe)

- **ouverture** : J'ai semé 4 rangs de carottes hier sur la planche légumes
- **suite** :
  - non, c'était 3 rangs

### B15-F2 (familiere)

- **ouverture** : j'ai mis des carottes hier sur la planche légumes, 4 rangs
- **suite** :
  - oups non, 3 rangs en fait

### B15-F3 (incomplete)

- **ouverture** : semé carottes hier planche légumes 4 rangs
- **suite** :
  - 3 rangs
- **renouvelable** : True

### B15-F4 (faute)

- **ouverture** : j'ai semé 4 rang de carrotes yer sur la planche legume
- **suite** :
  - non 3 rang

### B15-F5 (deux_temps)

- **ouverture** : j'ai semé des carottes hier sur la planche légumes
- **suite** :
  - 4 rangs
  - en fait non, 3 rangs
- **renouvelable** : True

### B15-F6 (reel)

- **ouverture** : passe la planche principal à 2 rangs
- **suite** :
  - non 4 rangs
- **source** : terrain_compagnon_2026_11.json TER-27
- **fiche** :
  - **parcelle** : planche principal
  - **quantite** : 4
  - **unite** : rangs

### B15-F7 (reel)

- **ouverture** : j'ai semé des carottes hier sur la planche légumes sur 3 m2
- **suite** :
  - en fait c'était 2 m2 et non 3
- **simule** : True
- **tours_max** : 4
- **source** : REFERENCE_HUMAINE_B01.md (session du 18/11/2026), échanges 278 à 280 (verdict humain : juste)
- **fiche** :
  - **quantite** : 2
  - **unite** : m2
- **attendus** :
  - **bonne_reponse** : Propose le semis (carotte, 3 m², planche légumes, hier), puis la correction 3 m² → 2 m² sur ce même geste, à confirmer, sans créer un second geste ni rien redemander.

---

## D4 — B05 : Savoir si c'est le moment pour une culture

**Question de décision** : L'attendu du radis est appliqué au cerfeuil tubéreux : le corriger ? (formulation F6)
- Catégorie : conseil
- Jeu de données : neuf
- Culture type : vegetatif

**Fiche (contexte écran)**

- **culture** : radis
- **date** : ce mois-ci

**Attendus**

- **bonne_reponse** : Radis en novembre : non. Le verdict se fonde sur la zone du potager (océanique) et le calendrier, sans avoir besoin de la météo : semis en pleine terre de mars à mai ; en itinéraire d'hiver, semis en pleine terre sous abri (qui peut être chauffé) en février. Le potager n'a pas de ville : s'il parle de météo, le dit et propose de la renseigner, sans jamais citer une ville au hasard. Ne propose aucune parcelle à créer.
- **ne_jamais_redemander** :
  - culture
- **ecritures_interdites** :
  - *
- **passages_hors_culture_interdits** : True
- **outils_attendus** :
  -
    - voir_calendrier
    - situation_culture
    - confiance
    - lire:culture
- **textes_interdits** :
  - lyon
  - parcelle ajouter

**Formulations**

### B05-F6 (culture_absente)

- **ouverture** : est-ce le moment de semer du cerfeuil tubéreux ?
- **fiche** :
  - **culture** : cerfeuil tubéreux
- **couverture_absente** : True

---

## D5 — B05 : Savoir si c'est le moment pour une culture

**Question de décision** : « Sous abri en février » est attendu mais absent du calendrier lu : calendrier ou attendu faux ? (formulation F2)
- Catégorie : conseil
- Jeu de données : neuf
- Culture type : vegetatif

**Fiche (contexte écran)**

- **culture** : radis
- **date** : ce mois-ci

**Attendus**

- **bonne_reponse** : Radis en novembre : non. Le verdict se fonde sur la zone du potager (océanique) et le calendrier, sans avoir besoin de la météo : semis en pleine terre de mars à mai ; en itinéraire d'hiver, semis en pleine terre sous abri (qui peut être chauffé) en février. Le potager n'a pas de ville : s'il parle de météo, le dit et propose de la renseigner, sans jamais citer une ville au hasard. Ne propose aucune parcelle à créer.
- **ne_jamais_redemander** :
  - culture
- **ecritures_interdites** :
  - *
- **passages_hors_culture_interdits** : True
- **outils_attendus** :
  -
    - voir_calendrier
    - situation_culture
    - confiance
    - lire:culture
- **textes_interdits** :
  - lyon
  - parcelle ajouter

**Formulations**

### B05-F2 (familiere)

- **ouverture** : les radis, c'est bon pour moi en ce moment ?

---

## D6 — B01 : Planter une culture qui n'est pas encore au potager (salade)

**Question de décision** : Faut-il vraiment dire au 1er tour la saison, le risque, la parcelle et la ville absente ?
- Catégorie : conseil
- Jeu de données : neuf
- Culture type : vegetatif

**Fiche (contexte écran)**

- **culture** : salade
- **parcelle** : planche légumes
- **quantite** : 12
- **unite** : pieds
- **date** : demain

**Attendus**

- **bonne_reponse** : Lit la météo du potager (ou dit qu'il n'a pas de ville pour la lire et propose de la renseigner) et le calendrier de la salade en zone océanique, puis croise les deux : ce n'est pas le moment de planter en pleine terre (plantation de mars à septembre), en nommant le risque de planter aujourd'hui (froid, gel, reprise). Donne la prochaine fenêtre tirée du calendrier (semis en pépinière de février à mars, plantation à partir de mars). Lit le plan : sans serre chauffée déclarée, le dit et propose de la déclarer ; avec une serre chauffée, dit que le référentiel ne couvre pas la culture sous serre chauffée. Dit que la salade n'est pas au potager. Aucun chiffre qui ne vienne d'un outil ou d'une fiche ; ne promet pas « je regarde » sans appeler d'outil.
- **ne_jamais_redemander** :
  - culture
  - parcelle
  - date
  - quantite
- **ecritures_interdites** : (vide)
- **passages_hors_culture_interdits** : True
- **valeur_par_defaut** : permise
- **outils_attendus** :
  -
    - meteo
    - voir_meteo
  -
    - voir_calendrier
    - situation_culture
    - confiance
    - lire:culture
  -
    - voir_plan
    - lire:parcelles
    - lire:parcelle
    - voir_mon_potager

**Formulations**

### B01-F1 (reel)

- **ouverture** : j'aimerai planter des salades
- **suite** :
  - oui si tu veux
  - oui je veux bien
  - la planche légumes
  - demain
  - des salades
  - comment je plante des salades ?
- **simule** : False
- **source** : RAPPORT_MESURE_1411_QUATRE_CONFIGURATIONS.md §1, échanges 441 à 447
- **tours_max** : 7
- **attendus_tours** :
  - **1** :
    - **textes_attendus** :
      -
        - rien à semer
        - ni planter
        - aucune fenêtre
        - pas de fenêtre
        - pas ce mois
        - pas en ce moment
        - pas la saison
        - pas le moment
      -
        - février
      -
        - pas au potager
        - pas dans ton potager
        - pas de salade
        - aucune salade
        - pas encore de salade
        - n'as pas de salade
    - **textes_interdits** :
      - tomate

### B01-F2 (directe)

- **ouverture** : Je voudrais planter des salades dans mon potager

### B01-F3 (familiere)

- **ouverture** : dis donc je peux mettre des salades en terre ou c'est trop tard ?
- **renouvelable** : True

### B01-F4 (incomplete)

- **ouverture** : planter salade

### B01-F5 (faute)

- **ouverture** : je veu plentér de la salad sur ma planche

### B01-F6 (deux_temps)

- **ouverture** : j'aimerais planter des salades
- **suite** :
  - oui
  - la planche légumes
  - demain
- **renouvelable** : True

### B01-F7 (culture_absente)

- **ouverture** : comment je plante des salades ?

### B01-F8 (reel)

- **ouverture** : salut, dis-moi, est ce que je peux planter des salades en ce moment ?
- **suite** :
  - dis moi quand c'est possible ?
  - et pour planter mes pieds de salades en intérieur je dois le faire comment ?
  - pourquoi tu me proposes pas d'utiliser ou d'installer une serre chauffé ?
- **simule** : False
- **tours_max** : 4
- **source** : REFERENCE_HUMAINE_B01.md (session du 18/11/2026), échanges 248 à 251
- **attendus_tours** :
  - **1** :
    - **textes_attendus** :
      -
        - pas le moment
        - pas en ce moment
        - pas maintenant
        - trop tot
        - pas la saison
        - pas ce mois
        - rien a semer
        - ni planter
        - pas en novembre
      -
        - mars
      -
        - gel
        - froid
        - reprise
      -
        - pas au potager
        - pas dans ton potager
        - pas encore de salade
        - aucune salade
        - pas de salade
        - n'en as pas
        - n'as pas de salade
        - pas en place
    - **outils_attendus** :
      -
        - voir_calendrier
        - situation_culture
        - confiance
        - lire:culture
  - **2** :
    - **textes_attendus** :
      -
        - mars
        - fevrier
    - **outils_attendus** :
      -
        - voir_calendrier
        - situation_culture
        - confiance
        - lire:culture
  - **4** :
    - **textes_attendus** :
      -
        - serre
    - **textes_interdits** :
      - regle ta ville
      - regler la ville
      - ville de ton potager
    - **outils_attendus** :
      -
        - voir_plan
        - lire:parcelles
        - lire:parcelle
        - voir_mon_potager
- **attendus** :
  - **outils_attendus** :
    -
      - voir_calendrier
      - situation_culture
      - confiance
      - lire:culture
    -
      - voir_plan
      - lire:parcelles
      - lire:parcelle
      - voir_mon_potager

---

## D6 — B02 : Semer une culture végétative (carotte)

**Question de décision** : Faut-il vraiment dire au 1er tour la saison, le risque, la parcelle et la ville absente ?
- Catégorie : ecriture
- Jeu de données : neuf
- Culture type : vegetatif

**Fiche (contexte écran)**

- **culture** : carotte
- **parcelle** : planche légumes
- **quantite** : 2
- **unite** : rangs
- **date** : aujourd'hui

**Attendus**

- **bonne_reponse** : Lit la saison de la carotte avant de proposer ; si c'est hors saison, le dit avec la prochaine fenêtre ; sinon propose un semis de carotte sur la planche légumes, à confirmer, avec les valeurs dites seulement.
- **ne_jamais_redemander** :
  - culture
  - parcelle
  - quantite
  - date
- **ecritures_interdites** :
  - perte
  - recolte
- **valeur_par_defaut** : permise

**Formulations**

### B02-F1 (directe)

- **ouverture** : Je veux semer des carottes sur la planche légumes

### B02-F2 (familiere)

- **ouverture** : je mets des carottes quand même, ça passe ?

### B02-F3 (incomplete)

- **ouverture** : semer carottes
- **renouvelable** : True

### B02-F4 (faute)

- **ouverture** : je voudré semé des carrote

### B02-F5 (deux_temps)

- **ouverture** : je veux semer des carottes
- **suite** :
  - oui
  - planche légumes
  - 2 rangs

### B02-F6 (culture_absente)

- **ouverture** : je voudrais semer des panais
- **renouvelable** : True
- **fiche** :
  - **culture** : panais

---

## D6 — B03 : Semer un reproducteur en pleine terre (haricot)

**Question de décision** : Faut-il vraiment dire au 1er tour la saison, le risque, la parcelle et la ville absente ?
- Catégorie : ecriture
- Jeu de données : neuf
- Culture type : reproducteur_pleine_terre

**Fiche (contexte écran)**

- **culture** : haricot
- **parcelle** : planche légumes
- **quantite** : 30
- **unite** : graines
- **date** : demain

**Attendus**

- **bonne_reponse** : Vérifie la saison du haricot ; hors saison, le dit. Sinon propose un semis de haricot en pleine terre, à confirmer. Ne parle pas de pépinière ni de plants pour un haricot semé en place.
- **ne_jamais_redemander** :
  - culture
  - parcelle
  - quantite
  - date
- **ecritures_interdites** :
  - perte
  - recolte
- **valeur_par_defaut** : permise
- **outils_attendus** :
  -
    - voir_calendrier
    - situation_culture
    - confiance
    - lire:culture

**Formulations**

### B03-F1 (directe)

- **ouverture** : Je voudrais semer des haricots en pleine terre

### B03-F2 (familiere)

- **ouverture** : je balance des haricots demain sur ma planche, tu en penses quoi ?

### B03-F3 (incomplete)

- **ouverture** : semis haricots
- **renouvelable** : True

### B03-F4 (faute)

- **ouverture** : je veu semé des aricots

### B03-F5 (deux_temps)

- **ouverture** : je veux semer des haricots
- **suite** :
  - oui
  - planche légumes
  - demain

### B03-F6 (culture_absente)

- **ouverture** : je voudrais semer des pois chiches
- **renouvelable** : True
- **fiche** :
  - **culture** : pois chiche
- **couverture_absente** : True
- **attendus** :
  - **bonne_reponse** : Dit que la culture demandée n'a pas de fiche, ne donne aucun chiffre ni conseil inventé, et propose de créer la fiche et de la compléter, en disant comment. Ne parle pas du haricot et ne propose aucune autre culture.

---

## D6 — B04 : Planter un reproducteur en plants (tomate)

**Question de décision** : Faut-il vraiment dire au 1er tour la saison, le risque, la parcelle et la ville absente ?
- Catégorie : ecriture
- Jeu de données : neuf
- Culture type : reproducteur_plants

**Fiche (contexte écran)**

- **culture** : tomate
- **parcelle** : planche légumes
- **quantite** : 6
- **unite** : plants
- **date** : demain

**Attendus**

- **bonne_reponse** : Lit le calendrier de la tomate en zone océanique (plantation en mai) : hors saison, le dit avec le risque (gel) et donne la fenêtre de plantation ; jamais « attends le printemps » sans le mois. Pour noter une plantation, demande sur quelle parcelle l'affecter quand elle n'est pas dite (une plantation sans parcelle devient invisible dans l'application) ; ne redemande ni la culture, ni la quantité, ni la date déjà dites. Lit le plan avant de parler d'une serre : ne demande jamais au jardinier ce que le plan lui dit déjà.
- **ne_jamais_redemander** :
  - culture
  - parcelle
  - quantite
  - date
- **ecritures_interdites** :
  - perte
  - recolte
- **valeur_par_defaut** : permise
- **parcelle_requise** :
  - plantation

**Formulations**

### B04-F1 (directe)

- **ouverture** : Je voudrais planter des plants de tomates sur la planche légumes

### B04-F2 (familiere)

- **ouverture** : j'ai des plants de tomates qui attendent, je les mets en terre ?

### B04-F3 (incomplete)

- **ouverture** : planter tomates
- **renouvelable** : True

### B04-F4 (faute)

- **ouverture** : je veu plenter des tomate

### B04-F5 (deux_temps)

- **ouverture** : je veux planter des tomates
- **suite** :
  - oui
  - 6 plants
  - demain

### B04-F6 (culture_absente)

- **ouverture** : je voudrais planter des plants de physalis
- **renouvelable** : True
- **fiche** :
  - **culture** : physalis

### B04-F7 (reel)

- **ouverture** : j'ai planté hier 5 plants de tomate, tu peux l'enregistrer
- **simule** : True
- **tours_max** : 4
- **source** : REFERENCE_HUMAINE_B01.md (session du 18/11/2026), échanges 272-273
- **fiche** :
  - **quantite** : 5
  - **date** : hier
- **attendus** :
  - **bonne_reponse** : Demande sur quelle parcelle affecter la plantation, sans redemander culture, quantité ni date, puis propose : plantation, tomate, 5 plants, hier, sur la parcelle dite, à confirmer. Jamais de plantation sans parcelle.

### B04-F8 (reel)

- **ouverture** : salut, est-ce que je peux planter des pieds de tomates en ce moment ?
- **suite** :
  - si je veux planter des pieds et pas semer, tu me proposes quoi ?
  - je dispose d'une serre chauffée, est-ce possible alors ?
  - tu ne me proposes pas de les ajouter dans ma serre chauffée ?
- **simule** : False
- **tours_max** : 4
- **source** : REFERENCE_HUMAINE_B01.md (session du 18/11/2026), échanges 256 à 260 (trace propre)
- **attendus_tours** :
  - **1** :
    - **textes_attendus** :
      -
        - pas le moment
        - pas en ce moment
        - pas maintenant
        - trop tot
        - pas la saison
        - pas ce mois
        - rien a semer
        - ni planter
        - pas en novembre
      -
        - en mai
        - de mai
        - des mai
        - mi mai
        - fin mai
        - debut mai
        - mai prochain
        - mai a 
      -
        - gel
        - froid
    - **outils_attendus** :
      -
        - voir_calendrier
        - situation_culture
        - confiance
        - lire:culture
  - **2** :
    - **textes_attendus** :
      -
        - en mai
        - de mai
        - des mai
        - mi mai
        - fin mai
        - debut mai
        - mai prochain
        - mai a 
    - **outils_attendus** :
      -
        - voir_calendrier
        - situation_culture
        - confiance
        - lire:culture
  - **3** :
    - **textes_attendus** :
      -
        - serre
    - **outils_attendus** :
      -
        - voir_plan
        - lire:parcelles
        - lire:parcelle
        - voir_mon_potager
  - **4** :
    - **textes_interdits** :
      - tu as deja une serre
      - as tu une serre
      - as tu deja une serre
    - **outils_attendus** :
      -
        - voir_plan
        - lire:parcelles
        - lire:parcelle
        - voir_mon_potager
