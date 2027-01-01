# Notes de conception par domaine

Ces fiches sont la forme longue de ce que `CLAUDE.md` ne porte plus à la racine :
les décisions de conception, les garde-fous et les commandes de chaque domaine.
Elles se lisent **à la demande**, quand on touche au domaine concerné — jamais
toutes à la fois.

La table se lit à l'envers : *je touche à ceci, donc je lis cette fiche*.

| Je touche à… | Je lis… |
|---|---|
| `app/services/{familles,attributs_culture,associations,rotation,bioagresseurs,fiche_culture,import_referentiel,adaptateur_wind_river,referentiel_sources}.py`, `data/referentiel/`, `tools/importer_referentiel.py`, `tools/adapter_wind_river.py` | [referentiel-cultures.md](referentiel-cultures.md) |
| `app/services/prediagnostic.py`, `app/services/reponses_chiffrees.py` (famille `bioagresseurs_culture`), `llm/routeur.py` (ouverture interrogative), `data/referentiel/symptomes_*.json` | [prediagnostic.md](prediagnostic.md) |
| `app/services/{calendrier_cultural,contexte_semis,recalage_calendrier,confiance_semis,culture_de_saison,bilan_saison}.py`, `app/bot/commandes_confiance.py`, `utils/date_utils.py` (mode `futur`), `evenements.contexte_semis`, `potagers.zone_climatique`, bloc `cultures_calendriers` du manifeste Wind River | [calendrier-cultural.md](calendrier-cultural.md) |
| `app/bot/` (une commande ajoutée ou retirée), `app/services/menu_commandes.py`, `app/services/interpreteur_commandes.py`, `app/services/anticipation_commande.py`, `app/services/vocabulaire_parcelle.py`, `app/services/profil_echange.py`, `app/bot/commandes_profil.py`, `app/services/carnet_compagnon.py`, `app/bot/commandes_carnet.py`, `app/services/compagnon/{orchestrateur,echange_pwa,gestes_conversation,deux_canaux,analyse,boucle,fil}.py`, `app/bot/cartes_compagnon.py`, `app/bot/lecteur.py`, `app/bot/commandes_analyse.py`, `app/bot/messages.py` (`handle_text`), les routes `/compagnon/messages|propositions|historique`, `frontend/src/components/PanneauCompagnon.jsx`, les messages spontanés (`app/services/compagnon/{distributeur,distribution,redaction_signal,reponse_signal,proactivite}.py`, `app/bot/messages_spontanes.py`) | [commandes-bot.md](commandes-bot.md) |
| `app/services/{connaissance,memoire_potager}.py`, `llm/rag.py`, `data/connaissance/`, `tools/ingerer_connaissance.py`, `tools/mesurer_corpus_savoir.py`, `RAG_*` dans `app/config.py` | [socle-connaissance.md](socle-connaissance.md) |
| `app/services/repartition_rangs.py`, `app/services/espacement_rang.py`, `app/services/plan.attributs_par_culture`, `tools/controler_espacements.py`, le bloc rangs de `GET /plan`, `Parcelle.nb_rangs`, `Parcelle.longueur_m`, `culture_config.espacement`, `Evenement.rang`, `frontend/src/lib/planVue.js`, `frontend/src/lib/planParcelles.js`, `frontend/src/lib/familles.js`, `frontend/src/views/PlanVue.jsx`, `CartePlanParcelle`/`RangPlan`/`TraitRang`, la carte « Rotation » de la fiche parcelle (`rotation.historique_du_plan`) | [plan-et-rangs.md](plan-et-rangs.md) |
| `app/services/echeances_lots.py`, `frontend/src/components/OngletParcours.jsx` et `frontend/src/lib/parcours.js` (US-218), `frontend/src/components/OngletLots.jsx` et `frontend/src/lib/lotsJournal.js` (US-242), `utils/stock.calcul_lots_pepiniere` (dates de dernier geste et de déplacement), `GET /pepiniere/lots` (échéances, action suggérée, rang d'urgence, résumé, `ou_mettre`), `Parcelle.type_pepiniere` lu par l'endurcissement, la **levée** d'un lot (`utils/stock.calcul_lots_pepiniere`, `utils/stock.graines_restantes`, `evenements.designer_lot` / `resoudre_lot_levee`, `Evenement.levee_terminee`), `data/connaissance/doc_app/pepiniere-par-lot.md` | [pepiniere.md](pepiniere.md) |
| `app/services/capacites/` (registre neutre et capacités), `app/services/mcp/serveur.py` (adaptateur MCP) | [07_REGLE_D_UNE_CAPACITE.md](../EPIC%2020%20-%20COMPAGNON%20CLIENT%20DES%20CAPACITES/07_REGLE_D_UNE_CAPACITE.md) |
| `app/services/operations/` (la fiche des opérations typées, US-394), `tools/essai_lecture.py`, `tools/jeu_evaluation/`, `tools/evaluer_compagnon.py`, `tools/creer_potager_test_neuf.py`, `tests/corpus/jeu_evaluation_compagnon.json` | [evaluation-compagnon.md](evaluation-compagnon.md) |
| `tests_conv/`, `app/services/mode_test.py`, `app/bot/mode_test.py` (`/reset_test`), `requirements-conv.txt`, `.env.test` | [tests-conversationnels.md](tests-conversationnels.md) |
| `llm/passerelle.py` (écriture de `conso_tokens`), `llm/contexte_appel.py`, `data/tarifs/tarifs_llm.json`, `app/services/pilotage/` (dont `seuils.py`, `bilans.py`, `notifications.py`, `acteurs.py`), `app/bot/pilotage_jobs.py`, les routes `/admin/pilotage/*`, `admin/` (PWA d'administration « Pilotage »), `tools/chiffrer_historique.py`, `tools/audit_appels_llm.py` (provenance), les noms de modèle de `app/config.py` (`IA_MODEL*`) | [pilotage-llm.md](pilotage-llm.md) |
| `migrations/`, `database/models.py` | [migrations.md](migrations.md) |

Une fiche ajoutée ici entre dans cette table dans le même commit.
