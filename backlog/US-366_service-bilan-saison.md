**ID :** US-366
**Titre :** Définir la saison et calculer le bilan de chaque culture de saison (service `bilan_saison`)
**Épic :** ÉPIC 22 — Bilan de saison

**Story :**
En tant que jardinier
Je veux que l'application reconstitue chacune de mes cultures de la saison, de son origine à sa fin, avec ses chiffres
Afin de savoir ce que j'ai cultivé cette saison et ce que ça a donné, y compris pour ce qui n'est plus en terre

**Contexte fonctionnel :**
Lot 1 de l'ÉPIC 22, **socle de toutes les vues suivantes**. Audit § 5.1, § 5.2 et § 5.4. Décisions du 13/12 :
- **D1** : une culture de saison = **une par parcelle** (le pâtisson planté sur deux parcelles fait deux cultures), regroupables par lot à l'affichage ;
- **D2** : la saison est l'**année civile** ; une culture appartient à toutes les saisons où elle a été en terre (chevauchement) ; les quantités se comptent à la date des gestes (aucun total de rendement existant ne change) ;
- **D3** : lien écrit d'abord (US-364), règles actuelles ensuite ;
- **D7** : « à clore » = sans fin notée, 30 jours après la dernière récolte d'une culture végétative, 60 jours sans geste sinon — seuils à mesurer.

Le service est en lecture seule, seul endroit où le bilan est calculé. Il réutilise `lire_tuiles`, `construire_series`, `rattacher_recoltes` et `etapes_de_serie`, élargis à toutes les séries de la saison, en place ou non.

**Critères d'acceptance :**
- [ ] CA1 : Le module `app/services/bilan_saison.py` expose `saisons_disponibles`, `cultures_de_saison`, `synthese_de_saison` et `culture_de_saison` (avec ses gestes), tous filtrés par `ctx.potager_id` et acceptant `date_ref`
- [ ] CA2 : Une culture de saison porte : identifiant (id du geste d'origine), culture, variété, famille, parcelle, origine (lot n°, semis direct, plant acheté), début, fin, **statut** (en cours, à clore, terminée), étapes (US-320) et la manière dont chaque geste a été rattaché (lien écrit ou règle)
- [ ] CA3 : Chiffres d'une culture de saison :
  - pépinière (si lot) : graines semées, levées, godets, perdus en pépinière, plantés ici et ailleurs ;
  - en terre : pieds plantés ou surface semée, pieds perdus, pieds terminés (distincts, US-363) ;
  - récolte : kg, **pièces et bottes à part** (jamais converties), nombre de récoltes, première et dernière ;
  - rendement : kg par pied, par m² ou par mètre de rang **seulement si le dénominateur est connu** ;
  - durées : origine → 1re récolte, → fin ; écart au calendrier recalé quand il existe
- [ ] CA4 : Une donnée manquante est nommée et non estimée : « fin non notée », « récolte sans poids », « récolte rattachée par la parcelle »
- [ ] CA5 : Synthèse de saison : nombre de cultures par statut, kg récoltés, récoltes en pièces par culture, classement des cultures, pertes par moment (pépinière, en terre), comparaison à la saison précédente, liste « à clore »
- [ ] CA6 : Couverture des cycles de vie, en tests : végétatif (semis, récolte terminale) ; reproducteur planté (1re récolte, N-ième récolte, fin) ; reproducteur semé en pleine terre (récoltes successives sans baisse de pieds) ; perte totale ; culture à cheval sur deux saisons (ail planté en octobre 2026, récolté en juillet 2027 : présent en 2026 « en cours », en 2027 « terminé », kg comptés en 2027)
- [ ] CA7 : Le cas réel du pâtisson (annexe A de l'audit) rend : planche centrale terminée, 4 pieds, 2 kg, 0,5 kg/pied, 69 jours de la plantation à la 1re récolte ; parcelle 17 « à clore », 3 pieds, aucune récolte ; lot n° 11 : 18 graines → 16 godets → 7 plantés, 9 perdus en pépinière
- [ ] CA8 : Vérifications de l'audit tranchées par des tests : (a) les lignes de semis en pleine terre sont-elles diminuées par récoltes et pertes (`utils/parcelles.py:1299`) ? (b) les reproducteurs plantés avant US-320 et jamais clos sortent en « à clore » et non en « en cours » éternel
- [ ] CA9 : **Performance** mesurée sur le potager le plus chargé de la base de dev, chiffres notés au carnet de travail. Seuil proposé : synthèse en moins d'une seconde ; au-delà, la table dédiée (option C) est soumise au porteur avant US-368
- [ ] CA10 : Aucune écriture, aucun appel modèle ; les lectures existantes (`/plan`, `/stats`) ne changent pas

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : analyse
- Migration BDD requise : non
- Dépendances : US-363, US-364 (souhaitable avant, pour les tests du lien écrit) ; US-320 (étapes), US-030 (règle des temps), US-242 (journal des lots)
- Maquette : non requise. **Jalon Claude Design** : dès que le contrat de données de cette US est figé (CA2, CA3, CA5), les maquettes de l'épic peuvent être produites, en parallèle d'US-367
- Modèle / effort conseillé : **Opus 5.5, `high`** — généralisation des séries à toute l'histoire, règles de statut, de saison et de rattachement ; c'est le cœur du bilan. Fable n'est pas requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Given les gestes réels du pâtisson "année 2024" en 2026 (annexe A)
When le service calcule les cultures de la saison 2026
Then il rend deux cultures de pâtisson : planche centrale "terminée" et parcelle 17 "à clore"
And la culture de la planche centrale compte 4 pieds, 2 kg et 0,5 kg par pied

Given de l'ail planté le 15/10/2026 et récolté le 10/07/2027
When le service calcule les saisons 2026 et 2027
Then l'ail figure "en cours" en 2026 et "terminé" en 2027
And ses kg ne comptent qu'en 2027
```

**Labels GitHub :** `us`, `services`, `analyse`, `bilan-saison`
