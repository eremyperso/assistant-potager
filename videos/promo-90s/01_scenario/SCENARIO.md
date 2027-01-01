# Scénario — promo 1 min 30 (trame v1, 29/11/2026, à valider)

**Approche** : la découverte de l'application, fonction après fonction, dans l'ordre où un jardinier la
vit, de la première connexion au bilan du soir. À chaque étape, **le compagnon construit l'étape avec
lui** (il propose, le jardinier confirme). Pas de profils débutant / expérimenté.

Format 9:16, 90 s, ≈ 210 mots. Le jardinier dit une phrase courte, Gaston répond et fait ; Gaston porte
l'essentiel de la voix. Style Clino (`../00_brief/REFERENCES_STYLE.md`) : écrans ≥ 70 %, éléments
d'interface qui sortent de l'écran, mots-clés en pilule, enchaînements par formes.

## Trame

| # | Temps | Chapitre | Ce qu'on voit (écrans) | Le compagnon dans l'étape | Preuve dans l'app |
|---|---|---|---|---|---|
| 0 | 0-7 | **Accroche** | écran partagé : en haut un formulaire à remplir case par case ; en bas une phrase dictée qui devient un geste enregistré. « Les autres te demandent. Lui, il t'**écoute**. » | — | `enregistrer-un-geste` |
| 1 | 7-17 | **Première connexion** | le didacticiel « Premier potager » : Votre potager → Première parcelle → Cultures → C'est prêt ; les étapes se cochent | Gaston s'active à la fin et salue | `Onboarding.jsx`, `parcelles-et-plan` (assistant Premier potager) |
| 2 | 17-29 | **Parcelles et plan** | « Crée une planche de 4 mètres sur 1,20 » → carte « Créer une planche… » → Confirmer ; puis **sur l'ordinateur**, l'éditeur du plan : les parcelles « à placer » se posent sur la carte du potager | Gaston propose la parcelle, le jardinier confirme | `parcelles-et-plan` (création par Gaston, éditeur, plan par zones) |
| 3 | 29-45 | **Semis, godets, plantation** | Pépinière : un lot semé en godets, « Noter la levée », repiquage, endurcissement J+3 sur 7, **mise en terre** → la culture apparaît sur le plan | « J'ai semé 12 godets de tomates » → récap → Confirmer ; Mot de Gaston « 2 lots à régler » | `pepiniere-par-lot`, `semis-godet-plantation` |
| 4 | 45-53 | **Suivi et notes** | le plan vu du dessus, les étapes des cultures (semé, levé, en récolte) ; une note « feuilles jaunes sur les courgettes » | Gaston range la note et la retrouvera | `parcelles-et-plan` (étapes), `notes-et-observations` |
| 5 | 53-60 | **Au potager** | Telegram : un vocal, la transcription, le récap, Confirmer | « Arrosé la planche 3, récolté un kilo de radis » | `compagnon-telegram`, `enregistrer-un-geste` |
| 6 | 60-68 | **Le soir, le bilan** | panneau de Gaston : « Qu'est-ce que j'ai fait aujourd'hui ? » ; réponse ; **gros chiffre** qui compte (récoltes de la saison) ; une alerte du lendemain sort du téléphone [?] | Gaston fait le point, et prévient (gel, levée, repiquage) | `statistiques-et-bilans`, `messages-spontanes` |
| 7 | 68-75 | **Rapports depuis ton assistant IA** | une application d'assistant IA (logo seul) : « bilan de la semaine » via le connecteur → rapport en puces, « via Les bons gestes » | le compagnon répond depuis l'assistant | `assistants-ia-mcp` (demandes toutes prêtes, lecture) |
| 8 | 75-80 | **De partout** | éventail : téléphone (PWA), ordinateur, Telegram, assistant IA ; le même geste visible partout | — | PWA, Telegram, MCP |
| 9 | 80-85 | **À plusieurs** | code d'invitation, avatars qui se rejoignent, rôles **Propriétaire / Éditeur / Lecteur** en pilules | chacun note, tout le monde suit | `potager-partage-et-roles` |
| 10 | 85-90 | **Accroche finale** | médaillon de Gaston qui envahit l'écran → logotype, phrase finale, bouton-pilule | — | — |

## Décisions du porteur (29/11)

- Phrase finale : **« Désormais, tu ne jardines plus seul. Cultive autrement, et chaque saison un peu mieux. »**
- **Tutoiement** partout.
- Les **alertes** restent, en une image au chapitre 6.
- L'**éditeur du plan** se montre sur l'écran d'ordinateur (chapitre 2).
- Vérifié : Gaston **n'intervient pas** pendant le didacticiel ; l'écran « Activer le compagnon »
  (Telegram) suit les quatre étapes, puis « Mettre en place le plan » ou « Plus tard ». La voix de Gaston
  commente le didacticiel en voix off.

## À vérifier avant d'écrire les répliques

- [?] Chapitre 2 : l'éditeur du plan n'existe **que sur ordinateur** (« à faire sur ordinateur » sur
  téléphone) : le plan se pose sur l'écran du PC, ce qui sert aussi le chapitre 8.
- [?] Chapitre 6 : « bilan du soir » = question au compagnon (réponse chiffrée) ; le bilan automatique
  est celui du **dimanche soir**. Les alertes ne sont pas dans la demande du porteur : les garder en
  une image ?
