// Les canaux, tels que tous les écrans de Pilotage les nomment : un seul libellé par canal, dans les
// filtres, les légendes et les tableaux. L'API, elle, ne connaît que la clé.
export const LIBELLES_CANAL = { telegram: 'Telegram', pwa: 'Application', mcp: 'Assistants (MCP)', fond: 'Tâches de fond', outil: 'Outils', inconnu: 'Inconnu' }
export const libelleCanal = (canal) => LIBELLES_CANAL[canal] || canal

/** Le libellé d'une série de graphique : le canal en clair, un modèle sans son fournisseur. */
export const libelleSerie = (cle, dimension) => (dimension === 'canal' ? libelleCanal(String(cle)) : String(cle).replace(/^mistral\//, ''))
