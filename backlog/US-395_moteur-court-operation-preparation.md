**ID :** US-395
**Titre :** Préparer, préciser et confirmer une demande dans une seule conversation suivie
**Épic :** ÉPIC 24 — Un seul lecteur

**Story :**
En tant que jardinier
Je veux que « oui », « plutôt 3 » ou « non, rien » s'appliquent à ce que je viens de demander
Afin de noter mes gestes comme dans une vraie conversation, sans tout redire

**Contexte fonctionnel :**
Au 3e passage de la saison, 18 « oui » sur 18 envoyés à l'agent n'ont rien enregistré : le « oui » partait seul, sans la demande à laquelle il répondait (audit, cause C3).

L'US-394 fournit la fiche des opérations, leur contrôle et leur écriture après accord. Il manque ce qui les relie : un moteur court qui lit le message **avec** l'état du potager et la conversation, garde la demande en préparation, puis la complète, la corrige, l'écrit ou l'abandonne.

Cette US livre ce moteur et ses tests, sans appel payant. Aucun canal ne s'en sert encore : le branchement sur Telegram est l'US-396.

**Critères d'acceptance :**

*Lire*
- [ ] CA1 : Un seul modèle lit le message et remplit la fiche de l'US-394. Il reçoit la date, les parcelles et pépinières, les cultures en place, les lots, les derniers gestes, les messages récents et la demande en préparation
- [ ] CA2 : Quand un contrôle trouve une opération impossible ou à préciser, le fait est rendu au modèle, qui corrige sa fiche ou pose la question. Un seul retour par message : ensuite, la demande est présentée telle quelle, avec ce qui manque
- [ ] CA3 : Le message du jardinier n'est transmis à aucun contrôle ni à aucune écriture. Aucune valeur lue par le modèle n'est complétée ou remplacée par le code (US-394, CA9 et CA10)

*Garder la demande en préparation*
- [ ] CA4 : Il existe au plus une demande en préparation par jardinier et par potager. Elle est gardée en base et survit à un redémarrage
- [ ] CA5 : « Oui » écrit les opérations prêtes, une seule fois, même si l'accord est envoyé deux fois
- [ ] CA6 : Une correction (« plutôt 3 ») modifie l'opération visée ; les autres restent identiques. La demande corrigée est montrée de nouveau avant tout accord
- [ ] CA7 : Un abandon (« non, rien ») vide la demande. Rien n'est écrit et la réponse le dit
- [ ] CA8 : Un nouveau geste dicté avant l'accord s'ajoute à la demande. Il n'efface jamais ce qui attend
- [ ] CA9 : Une réponse à une question complète l'opération concernée, sans redemander ce qui est déjà connu
- [ ] CA10 : Si certaines opérations sont prêtes et d'autres à préciser, l'accord écrit les premières ; les autres restent en préparation et la réponse le dit
- [ ] CA11 : Une demande sans réponse 60 secondes après son affichage est périmée, comme les boutons de Telegram (porteur, 31/12). Un accord tardif n'écrit rien, le dit et invite à redire le geste
- [ ] CA12 : Une annulation ou une suppression n'est jamais exécutée par un « oui » écrit : elle attend le bouton (US-394, CA12)
- [ ] CA13 : Si le potager a changé entre la proposition et l'accord (lot vidé, parcelle supprimée), l'opération touchée est revérifiée : elle repasse « à préciser » ou « impossible » au lieu d'être écrite

*Dire ce qui se passe*
- [ ] CA14 : Le moteur rend un résultat structuré : opérations et leur sort, valeurs déduites, signalements, question éventuelle, choix possibles, opérations écrites. Chaque canal le met en forme
- [ ] CA15 : La réponse ne laisse jamais croire qu'un geste est noté ou préparé quand il ne l'est pas : tout geste annoncé figure dans la demande en préparation, et « noté » n'est dit que pour une opération réellement écrite
- [ ] CA16 : Un message qui n'est pas un geste (question, bavardage) est reconnu comme tel par le modèle et rendu au canal, sans toucher à la demande en préparation
- [ ] CA17 : Si le modèle est indisponible ou rend une fiche illisible, rien n'est écrit, la demande en préparation est conservée et le jardinier est averti. Aucun autre lecteur ne prend le relais

*Prouver*
- [ ] CA18 : **Le moteur ne contient rien de propre à Telegram** (exigence du porteur, 30/12). Un test automatique le vérifie : aucune dépendance au bot, aucun bouton ni mise en forme Telegram
- [ ] CA19 : Un test automatique vérifie que le moteur n'utilise ni expression régulière, ni routeur, ni normalisation par mots-clés
- [ ] CA20 : Des tests à modèle factice, sans appel payant, couvrent les CA2 et CA4 à CA17. Leurs phrases sont inventées : aucune ne vient du scénario de saison, des reformulations ni du jeu d'évaluation
- [ ] CA21 : La réponse brute du modèle est conservée pour chaque message, afin qu'un échec puisse être expliqué

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement
- Migration BDD requise : à confirmer au développement ; la table des opérations proposées (migration v85) existe déjà
- Dépendances : US-394, dont la migration v85 est à jouer sur la base de dev
- **CA5 à CA9** : c'est le modèle qui reconnaît un accord, une correction, un abandon ou un ajout, d'après la conversation. Aucune liste de mots
- **Végétatif** : une récolte confirmée retire le nombre de pieds dit. **Reproducteur, semé en place ou planté** : chaque récolte s'ajoute au rendement, le nombre de pieds ne change qu'à une perte ou une fin de culture. Le moteur ne recalcule rien : il transmet la fiche
- Modèle de lecture retenu : Mistral Large 4, réflexion basse, demandée explicitement
- Hors périmètre : Telegram (US-396), PWA (US-401), réponses aux questions et bilans (US-399), calcul du stock (US-397)
- Modèle / effort conseillé : **Sonnet 5.6, `high`**

**Estimation :** 8 points

**Scénario Gherkin :**
```gherkin
Scenario: le « oui » porte sur la demande en préparation
  Given une plantation de 6 poireaux est en préparation et prête
  When le jardinier donne son accord
  Then la plantation de 6 poireaux est écrite une seule fois
  And plus aucune demande n'est en préparation

Scenario: une correction ne touche que l'opération visée
  Given une demande contient un arrosage et une perte de 5 choux
  When le jardinier précise qu'il n'y en avait que 3
  Then la perte passe à 3 choux et l'arrosage ne change pas
  And rien n'est écrit avant un nouvel accord

Scenario: une opération à préciser n'en bloque pas une autre
  Given une demande contient un désherbage prêt et un semis sans parcelle
  When le jardinier donne son accord
  Then le désherbage est écrit
  And le semis reste en préparation, avec la question de la parcelle

Scenario: récolte suivante d'une culture reproductrice semée en pleine terre
  Given des petits pois déjà récoltés une fois et une récolte de 1 kg en préparation
  When le jardinier donne son accord
  Then le rendement de la saison augmente de 1 kg
  And le nombre de pieds en place ne change pas

Scenario: accord trop tardif
  Given une demande est en préparation depuis plus de 60 secondes
  When le jardinier donne son accord
  Then rien n'est écrit
  And la réponse dit que la demande est périmée
```

**Labels :** `us`, `compagnon`, `enregistrement`
