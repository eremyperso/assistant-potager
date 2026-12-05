-- rollback_v82.sql — annule migration_v82.sql
-- Sans effet : l'origine d'avant le transfert (wind_river_greens) n'est pas conservée ligne par
-- ligne, et les valeurs elles-mêmes ne sont pas modifiées. Rien à restaurer.
SELECT 1;
