**ID :** US-389
**Titre :** Étendre les écritures du connecteur MCP aux assistants externes
**Épic :** ÉPIC 23 — Gaston autonome *(nom à valider)*

**Story :**
En tant que jardinier `editor` ou `owner` qui a autorisé l'écriture pour son assistant
Je veux faire depuis Claude, ChatGPT ou Le Chat les mêmes créations et corrections qu'avec Gaston
Afin de tenir mon potager depuis l'outil de mon choix, avec les mêmes contrôles

**Contexte fonctionnel :**
Le porteur demande d'étendre le MCP en même temps que Gaston. Les écritures livrées par US-381 à US-386 sont écrites une seule fois (règle R3 d'US-380) ; cette US les ouvre au connecteur et vérifie que les deux font la même chose.

**Hypothèse H3, à valider par le porteur :** les créations et corrections sont ouvertes, les suppressions restent confirmées au bouton dans la PWA. Un assistant externe réglé sur « toujours autoriser » peut en effet proposer puis confirmer sans que le jardinier ait dit oui. C'est la limite L7 de l'étude MCP ; la gestion du compte (L5) reste elle aussi fermée.

Les règles communes R1 à R8 d'US-380 s'appliquent.

**Critères d'acceptance :**
- [ ] CA1 : Les 22 types de gestes sont proposables depuis un assistant externe
- [ ] CA2 : Créer, modifier et renommer une parcelle, créer une pépinière chaude ou froide, corriger tout geste du carnet, rattacher des plantations à une autre parcelle et compléter le référentiel sont proposables
- [ ] CA3 : Quand une information manque, l'assistant reçoit la même question et les mêmes choix que Gaston ; aucune valeur n'est complétée à sa place
- [ ] CA4 : *(H3)* Une suppression ou une annulation n'est jamais exécutée ni confirmée par l'assistant : il reçoit le lien vers la carte dans la PWA, où le bouton décide
- [ ] CA5 : Le récapitulatif dit ce que deviennent les pieds et le rendement. **Végétatif** : la récolte retire les pieds. **Reproducteur** : la première et la N-ième récolte s'ajoutent au cumul, sans changer les pieds ; seule une perte ou une fin de culture les réduit
- [ ] CA6 : Une proposition confirmée dans une fenêtre (assistant, PWA, Telegram) ne peut pas l'être une seconde fois ailleurs
- [ ] CA7 : Une connexion en lecture seule, un membre lecteur, un potager archivé ou un potager interdit aux assistants ne permettent aucune écriture
- [ ] CA8 : Membres, invitations, rôles, clés, compte et profil restent fermés aux assistants externes ; le changement de potager suit la règle déjà en place du connecteur
- [ ] CA9 : Un contrôle automatique compare ce que Gaston et le connecteur savent faire ; tout écart non déclaré le fait échouer
- [ ] CA10 : Le geste garde la trace de l'assistant qui l'a proposé
- [ ] CA11 : Corpus `doc_app` (`assistants-ia-mcp.md`), guide de connexion, aide et guide utilisateur mis à jour, avec les limites restantes

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement (canal des assistants externes)
- Migration BDD requise : non
- Dépendances : US-380 à US-386 ; US-292 et US-293 (écritures existantes du connecteur)
- Prolonge US-293, dont le périmètre était prévu pour grandir avec les commandes exécutables hors du bot
- Modèle / effort conseillé : **Sonnet 5.5, `high`** — sécurité des écritures d'un modèle externe ; Opus non requis, le mécanisme existe

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scénario: Créer une pépinière depuis un assistant externe
  Given mon assistant est connecté avec l'écriture autorisée
  When je lui demande de créer une pépinière froide "châssis"
  Then il me présente le récapitulatif
  And rien n'est créé avant ma confirmation

Scénario: Une suppression reste dans l'application
  When je demande à mon assistant de supprimer mon dernier semis
  Then il me donne le lien vers la carte dans l'application
  And le semis reste au carnet tant que je n'ai pas touché le bouton
```

**Labels :** `us`, `mcp`, `enregistrement`, `securite`
