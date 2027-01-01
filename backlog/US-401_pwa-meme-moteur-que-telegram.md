**ID :** US-401
**Titre :** Parler à Gaston dans la PWA avec le même moteur que sur Telegram
**Épic :** ÉPIC 24 — Un seul lecteur

**Story :**
En tant que jardinier
Je veux que Gaston me comprenne dans la PWA comme sur Telegram
Afin de noter mes gestes et de poser mes questions au même endroit, sans apprendre deux façons de parler

**Contexte fonctionnel :**
La PWA utilise encore son propre moteur. Il refabrique une phrase à partir du geste compris, puis la relit par mots-clés ; il n'ouvre que 8 gestes sur 22, un à la fois. Même avec un modèle parfait, il plafonnerait à 73 % de la saison (audit, § 5).

Cette US branche Gaston sur le moteur des US-395 à 399. Le plan prévoyait dans la même US le retrait de l'ancien moteur : il est séparé, dans l'US-403, pour que le porteur juge d'abord à l'écran.

**Critères d'acceptance :**

*Le même moteur*
- [ ] CA1 : Tout message libre écrit ou dicté à Gaston passe par le moteur de Telegram : même modèle, même fiche, mêmes contrôles, même écriture
- [ ] CA2 : **Les mêmes phrases donnent la même fiche dans la PWA et sur Telegram** (exigence du porteur, 30/12). Des tests communs, à modèle factice, le vérifient pour les opérations, leur sort, les questions, les choix et l'enregistrement final
- [ ] CA3 : Aucun contrôle, complément ou remplacement de valeur n'est propre à la PWA. Le moteur ne contient rien de propre à elle ; un test automatique le vérifie
- [ ] CA4 : Les questions et bilans reçoivent les réponses de l'US-399, avec les mêmes chiffres que sur Telegram

*La carte*
- [ ] CA5 : Un message donne une seule carte, qui montre tout ce qui sera écrit, geste par geste. Les valeurs déduites, les valeurs inconnues, les signalements, les opérations à préciser et impossibles y sont visibles
- [ ] CA6 : Les choix manquants sont proposés en boutons ; le jardinier peut aussi répondre par écrit ou à la voix
- [ ] CA7 : Accord, correction, ajout et abandon donnent les mêmes résultats que sur Telegram. Une annulation ou une suppression de geste se confirme seulement au bouton
- [ ] CA8 : Une carte remplacée ou périmée n'écrit rien. Elle le montre et propose de redire la demande
- [ ] CA9 : Après l'accord, Gaston dit ce qui est noté, ce qui ne l'est pas et pourquoi ; l'écran ouvert se met à jour sans rechargement
- [ ] CA10 : Un double appui ou une coupure de réseau pendant l'accord n'écrit jamais deux fois. Au retour, l'état réel de la demande est affiché

*Deux canaux*
- [ ] CA11 : Une demande se confirme dans le canal où elle a été faite. Un « oui » dit dans la PWA ne valide jamais une carte vue seulement sur Telegram, et inversement
- [ ] CA12 : Gaston ne renvoie jamais vers Telegram pour faire ou confirmer un geste. Tout fonctionne pour un jardinier qui n'a pas lié Telegram

*Ce que Gaston garde*
- [ ] CA13 : Restent disponibles : historique de la conversation, dictée, écoute des réponses, prise en compte de l'écran ouvert, liens vers les écrans. L'écran ouvert est donné au modèle comme une information, sans consigne particulière
- [ ] CA14 : Un membre en lecture seule peut poser des questions ; un geste lui est refusé avec une explication
- [ ] CA15 : Si le modèle ne répond pas, Gaston dit que rien n'est noté et propose de réessayer. L'ancien moteur ne prend jamais le relais

*Cycle de vie*
- [ ] CA16 : **Végétatif** : une récolte comptée retire les pieds ; au reste inconnu, la culture est « en récolte ». **Reproducteur**, semé en pleine terre ou planté : première récolte et suivantes s'ajoutent au rendement, les pieds restent jusqu'à une perte ou une fin de culture. Le carnet est le même que pour le même geste dit sur Telegram

*Vérifier*
- [ ] CA17 : `rejouer_saison.py`, qui passe par la PWA, joue le nouveau moteur : `--simule` est à 100 %. Un passage sur le vrai modèle demande `--dry-run` puis l'accord écrit du porteur, avec le seuil de l'US-400
- [ ] CA18 : Les fiches `enregistrer-un-geste.md` et `compagnon-reponses-et-memoire.md`, l'aide et le guide sont mis à jour dans la même livraison. La réingestion du corpus est signalée au porteur
- [ ] CA19 : **ARRÊT** : le porteur essaie Gaston à l'écran avec ses mots, en texte et en vocal, et conclut par écrit. Les US-391 et 403 ne démarrent pas sans son GO
- [ ] CA type : Le rendu correspond visuellement à l'écran de Gaston de référence (US-357) à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement, consultation (PWA)
- Migration BDD requise : non pressentie ; à confirmer si CA11 demande de garder le canal de la demande
- Dépendances : **GO écrit de l'US-400** ; US-395 à 399 ; US-357 (écran de Gaston)
- **Remplace l'US-344**, codée sur l'ancien moteur. Apporte à la PWA ce que demandaient les US-381, 382, 383 et 388, absorbées par l'épic
- CA8 : le délai est celui du moteur, 60 secondes après l'affichage (US-395, CA11), comme sur Telegram
- CA11 reprend la décision du porteur du 27/12. La copie d'une carte de la PWA vers Telegram (US-272) reste en l'état tant que la question ouverte de l'US-391 n'est pas tranchée ; si elle est confirmée d'un côté, elle n'est plus valable de l'autre
- Les boutons de geste des écrans gardent leur fonctionnement actuel : ils relèvent de l'US-391, faite juste après celle-ci (porteur, 01/01/2027)
- Hors périmètre : retrait de l'ancien moteur (US-403), connecteur MCP (US-389), nouveaux écrans
- Modèle / effort conseillé : **Sonnet 5.6, `medium`** ; ni Opus ni Fable requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scenario: même phrase, même résultat
  Given deux potagers identiques, l'un utilisé sur Telegram et l'autre dans la PWA
  When le jardinier y envoie le même message contenant un semis et un arrosage
  Then les deux cartes portent les mêmes opérations et les mêmes valeurs
  And après accord, les deux carnets sont identiques

Scenario: récoltes successives dans la PWA
  Given 25 pieds de haricots et 600 g déjà récoltés
  When le jardinier dicte à Gaston une récolte de 400 g et confirme
  Then le rendement de la saison est de 1 kg
  And les 25 pieds restent en place

Scenario: chaque canal garde sa demande
  Given une carte de plantation attend sur Telegram
  When le jardinier écrit "oui" à Gaston dans la PWA
  Then la plantation n'est pas écrite par cet accord

Scenario: modèle indisponible
  Given le modèle ne répond pas
  When le jardinier dicte un paillage à Gaston
  Then Gaston dit que rien n'est noté et propose de réessayer
  And l'ancien moteur n'est pas utilisé
```

**Labels :** `us`, `compagnon`, `pwa`, `voix`, `enregistrement`
