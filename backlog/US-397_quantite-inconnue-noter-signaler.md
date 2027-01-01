**ID :** US-397
**Titre :** Garder une quantité inconnue comme inconnue dans tous les comptes du potager
**Épic :** ÉPIC 24 — Un seul lecteur

**Story :**
En tant que jardinier
Je veux qu'un sachet, des mètres de rang ou une perte non comptée ne deviennent jamais un nombre de pieds
Afin que chaque nombre affiché soit vrai, sans rien avoir à compter de plus

**Contexte fonctionnel :**
L'audit (cause C6) montre qu'une quantité inconnue devenait un nombre de pieds : 1 sachet, 1 graine ou 4 mètres de rang étaient comptés 1 ou 4 pieds. Étapes touchées : 33, 47, 66, 74, 90, 110, 112, 123.

L'US-402 a déjà réglé les récoltes : plus de question sur les pieds, plus de refus, « en récolte » quand le reste n'est pas sûr. **Cette US ne la refait pas.** Elle traite ce qui reste :

| Ce qui reste | Source |
|---|---|
| Perte sur un semis en graines jamais récolté : encore plafonnée par un faux stock | limite relevée à l'US-402 (son CA9) |
| Mètres, surface ou sachet pris pour des pieds hors des récoltes | étapes 47 et 110 |
| Nombre de plants faux dans un choix proposé au jardinier | INC-029, en partie réglé |
| Unité remplacée par une autre (8 poireaux comptés en « poquets ») | relevé du `/bilan` du 29/12 |

**Critères d'acceptance :**

*Constater avant de corriger*
- [ ] CA1 : Avant tout développement, les 8 étapes et les 4 lignes du tableau sont rejouées sans appel payant. Le relevé dit, pour chacune, « déjà réglé » ou « encore faux ». Seul ce qui est encore faux est développé

*Ce qui est compté*
- [ ] CA2 : Un nombre de pieds vient uniquement d'un nombre de pieds, de plants, de têtes ou de pièces noté au carnet. Des graines, un sachet, des mètres, une surface, une botte ou un poids n'en donnent jamais un
- [ ] CA3 : La quantité d'installation est gardée et affichée telle que dite (« 4 m de rang », « un demi-sachet »), sans être convertie ni arrondie
- [ ] CA4 : Une unité dite n'est jamais remplacée par une autre, du geste noté jusqu'aux totaux. Deux unités différentes ne s'additionnent pas (g et kg exceptés)
- [ ] CA5 : Une quantité non dite reste inconnue au carnet. Elle n'est jamais comptée 0 ou 1

*Pertes et sorties*
- [ ] CA6 : Une perte comptée sur une culture au reste inconnu est notée avec son nombre, sans refus ni plafond, même si rien n'a encore été récolté. La culture reste en place et aucun reste n'est calculé
- [ ] CA7 : Si le reste est connu, le contrôle actuel des pertes ne change pas (US-402, CA9)
- [ ] CA8 : Une perte qui ne dit pas de nombre n'est pas comptée pour un pied. Son sort, prête ou à préciser, reste celui de l'US-394

*Ce qui est montré*
- [ ] CA9 : Tout choix proposé au jardinier (variété, culture, lot) affiche le même reste que le plan, récoltes, pertes et sorties déduites. Une variété épuisée n'est plus proposée. Si le reste n'est pas sûr, aucun nombre n'est affiché (INC-029)
- [ ] CA10 : Plan, fiche culture, Ma saison, `/stats`, `/bilan`, carte du bot et réponses de Gaston donnent la même quantité, ou la même absence de quantité, pour une même culture
- [ ] CA11 : Aucun écran ni message n'affiche « 0 pied », « ? » ou un nombre négatif à la place d'une quantité inconnue

*Ce qui ne doit pas bouger*
- [ ] CA12 : **Végétatif** (carotte, radis) : semis, première récolte, récoltes suivantes et fin gardent les règles de l'US-402
- [ ] CA13 : **Reproducteur**, semé en pleine terre (haricot) ou planté (tomate) : chaque récolte s'ajoute au rendement de la saison. Les pieds actifs, quand ils sont connus, ne changent qu'à une perte ou une fin de culture ; quand ils sont inconnus, le rendement cumulé est donné seul
- [ ] CA14 : Les godets et les lots de pépinière se comptent comme aujourd'hui : le nombre y reste obligatoire
- [ ] CA15 : Les gestes déjà au carnet ne sont pas modifiés ; seuls leur calcul et leur affichage changent. Les totaux récoltés d'un potager de développement sont identiques avant et après, ou chaque écart est expliqué au porteur
- [ ] CA16 : `rejouer_saison.py --verifier` et `--simule` restent à 100 %, sans appel payant
- [ ] CA17 : Les fiches `stock-plants-calcul.md` et `recoltes-et-pertes.md`, l'aide et le guide sont relus et corrigés dans la même livraison si nécessaire
- [ ] CA type : Le rendu reprend les composants existants et reste lisible à 375px/768px/desktop

**Notes fonctionnelles :**
- Zone fonctionnelle concernée : enregistrement, analyse, consultation
- Migration BDD requise : non pressentie, à confirmer après CA1
- Dépendances : US-402, US-394, US-396
- Aucune règle sur les mots d'une phrase : la règle porte sur les unités et les quantités enregistrées
- **Risque principal** : 24 modules lisent le stock ou l'occupation (audit, § 9). Comparer avant et après sur un vrai potager de développement
- Hors périmètre : choisir la culture visée par un geste (US-398), répondre aux questions (US-399), estimer un nombre de pieds, rendement par pied
- Estimation ramenée de 8 à 5 points : l'US-402 a fait une partie du travail. À revoir si CA1 montre davantage d'écarts
- Modèle / effort conseillé : **Sonnet 5.6, `high`** ; ni Opus ni Fable requis

**Estimation :** 5 points

**Scénario Gherkin :**
```gherkin
Scenario: des mètres de rang ne sont pas des pieds
  Given des navets semés en pleine terre sur 5 mètres de rang, sans récolte
  When j'ouvre la fiche de la culture
  Then elle indique "5 m de rang" et la date du semis
  And aucun nombre de pieds n'est affiché

Scenario: perte sur un semis jamais récolté
  Given un sachet de panais semé en pleine terre, sans récolte
  When je note la perte de 6 panais et je confirme
  Then la perte de 6 est au carnet
  And les panais restent en place, sans nombre de pieds restants

Scenario: un choix affiche le bon reste
  Given 10 laitues romaines dont 8 récoltées, et 6 laitues pommées
  When une récolte de laitues demande de choisir la variété
  Then le choix indique 2 romaines et 6 pommées

Scenario: culture reproductrice semée en pleine terre, du semis à la fin
  Given un sachet de fèves semé en pleine terre, nombre de pieds inconnu
  When je note une première récolte de 700 g puis une seconde de 500 g
  Then le rendement de la saison est de 1,2 kg
  And les fèves restent en place, sans nombre de pieds
  When je note la fin de la culture
  Then la culture est terminée et le rendement est conservé
```

**Labels :** `us`, `stock`, `cycle-de-vie`, `bot`, `pwa`
