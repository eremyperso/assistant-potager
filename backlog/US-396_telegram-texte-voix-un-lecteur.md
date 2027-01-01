**ID :** US-396
**Titre :** Noter ses gestes sur Telegram, en texte ou en vocal, avec ses propres mots
**Épic :** ÉPIC 24 — Un seul lecteur

**Story :**
En tant que jardinier
Je veux dicter ou écrire mes gestes sur Telegram comme ils me viennent
Afin qu'ils soient notés sans avoir à chercher la formule qui marche

**Contexte fonctionnel :**
Aujourd'hui, un mot de geste parmi les quatre premiers décide du chemin suivi par la phrase. Sur ce chemin, 40 gestes sur 47 passent ; sur l'autre, 14 sur 66 (audit, § 3).

Cette US fait passer tous les messages libres de Telegram par le moteur de l'US-395. Le porteur juge ensuite sur pièces, en rejouant les étapes 11 à 41 avec ses mots.

Référence sur ces 31 étapes au 3e passage : 16 réussies, 4 après reformulation (16, 25, 27, 28), 11 échecs (11, 17, 20, 21, 26, 29, 30, 33, 34, 37, 41).

**Critères d'acceptance :**

*Un seul chemin*
- [ ] CA1 : Tout message libre, écrit ou vocal, passe par le moteur de l'US-395. La place ou la présence d'un mot dans la phrase ne change pas le chemin
- [ ] CA2 : Un vocal transcrit suit exactement le chemin du texte. Le texte compris est montré au jardinier avec la proposition
- [ ] CA3 : Les `/commandes` et les boutons existants fonctionnent comme avant
- [ ] CA4 : Une question reconnue par le moteur reçoit la réponse actuelle du bot, sans régression. Sa refonte relève de l'US-399
- [ ] CA5 : Le nouveau chemin est le seul : ni réglage, ni retour à l'ancien lecteur (porteur, 31/12). L'ancien lecteur ne relit jamais un geste

*La carte*
- [ ] CA6 : Un message donne une seule carte, qui montre **tout ce qui sera écrit** : geste, culture, variété, quantité et unité, parcelle ou lot, date, note
- [ ] CA7 : Une valeur déduite est signalée comme telle. Une valeur inconnue est affichée comme inconnue, jamais remplacée par un nombre
- [ ] CA8 : Les opérations à préciser et impossibles figurent sur la carte, avec la question ou le fait qui bloque
- [ ] CA9 : Une récolte au-delà du stock connu est proposée avec un signalement, sans refus ni question sur le nombre de pieds (US-402)
- [ ] CA10 : La carte porte « Confirmer » et « Annuler ». Quand un choix manque, les choix réels du potager sont proposés en boutons ; le jardinier peut aussi répondre en texte ou en vocal
- [ ] CA11 : Confirmer au bouton, par écrit ou à la voix donne le même résultat. Une annulation ou une suppression de geste noté se confirme seulement au bouton
- [ ] CA12 : Quand la demande change, une nouvelle carte remplace l'ancienne. Un appui sur l'ancienne n'écrit rien et le dit
- [ ] CA13 : Après l'accord, le bot dit ce qui a été noté, ce qui ne l'a pas été et pourquoi
- [ ] CA14 : Un geste sans parcelle, dans un potager qui en compte plusieurs, donne lieu à une question avant l'écriture, y compris quand le message porte plusieurs cultures (INC-028)
- [ ] CA15 : Si le modèle ne répond pas, le bot dit que rien n'est noté et propose de réessayer

*Aide*
- [ ] CA16 : `/help`, le guide utilisateur et les fiches d'aide concernées (`enregistrer-un-geste.md`, `parcelles-et-plan.md`) décrivent le nouveau comportement dans la même livraison. La réingestion du corpus est signalée au porteur

*Recette par le porteur*
- [x] CA17 : Verdict du porteur après l'exécution de divers tests sur ces choix. S'il est favorable, le porteur valide *(02/01/2027 : favorable ; 5 essais joués sur Telegram et relevés en base ; le porteur valide les trois choix : « Confirmer » masqué si rien n'est écrivable, parcelle devinée sans ambiguïté et proposée s'il y a plusieurs endroits, boutons des messages spontanés laissés à l'ancien lecteur)*

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : interaction Telegram
- Migration BDD requise : non
- Dépendances : US-395, US-394, US-402
- **Coût indicatif de la recette** : environ 0,006 $ par message d'après l'estimation de l'US-394 (275 appels, 1,76 $), soit près de 0,20 $ pour 31 messages, hors réponses, seconds appels et transcription. À confirmer par `--dry-run`
- **Végétatif**, semé en pleine terre (radis, étape 33) : la récolte en bottes est notée et la culture passe « en récolte », sans nombre de pieds inventé. **Reproducteur** : les étapes 11 à 41 n'en contiennent aucune récolte. Les phrases libres du porteur (CA18) devraient donc comporter une première récolte de haricots ou de petits pois, une suivante, puis la fin des pieds
- Répond à l'INC-030 et, pour la question de la parcelle seulement, à l'INC-028. Retrouver et déplacer un geste déjà noté sans parcelle reste à traiter
- Remplace la partie Telegram de l'US-346 (épic 20), absorbée d'après l'audit § 8. Le fil commun avec la PWA et les messages spontanés n'est pas repris ici
- Hors périmètre : PWA et retrait de l'ancien chemin (US-401), questions et bilans (US-399), calcul du stock (US-397), rattachement des soins aux cultures (US-398)
- Modèle / effort conseillé : **Sonnet 5.6, `medium`**

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Scenario: la tournure ne change pas le résultat
  Given le potager compte une planche nord avec des poireaux en place
  When le jardinier écrit un arrosage des poireaux en plaçant le geste à la fin de sa phrase
  Then la carte propose le même arrosage que si le geste était en tête
  And rien n'est noté avant son accord

Scenario: confirmer à la voix
  Given une carte propose la plantation de 6 poireaux planche nord
  When le jardinier envoie un vocal pour donner son accord
  Then la plantation est notée une seule fois
  And le bot dit ce qui a été noté

Scenario: parcelle manquante
  Given le potager compte plusieurs planches
  When le jardinier dicte un semis de navets sans dire où
  Then la carte demande la planche et propose celles du potager
  And le semis n'est pas noté sans parcelle en silence

Scenario: ancienne carte
  Given le jardinier a corrigé une quantité et une nouvelle carte est affichée
  When il appuie sur « Confirmer » de l'ancienne carte
  Then rien n'est écrit
  And le bot indique que cette carte n'est plus valable

Scenario: arrêt avant la suite
  Given le porteur a rejoué les étapes 11 à 41 avec ses mots
  When les verdicts et le contenu de la base sont relevés
  Then aucune US suivante ne démarre sans sa conclusion écrite
```

**Labels :** `us`, `compagnon`, `telegram`, `voix`
