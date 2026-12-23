// Les couleurs des graphiques. Deux familles qui ne se mélangent pas :
// - une ISSUE a la couleur de son sens (succès en vert, quota en ambre, erreur en rouge) ;
// - une CATÉGORIE (modèle, type d'appel, canal) a une teinte sans jugement : ni ambre ni rouge.
// Le nom est toujours écrit dans la légende : la couleur ne porte jamais seule la différence.

export const CLE_AUTRES = '__autres__'

const FIXES = { hors_cache: 'var(--brand)', cache: 'var(--serie-cache)', [CLE_AUTRES]: 'var(--serie-autres)' }
const ISSUES = { ok: 'var(--issue-ok)', quota: 'var(--issue-quota)', erreur: 'var(--issue-erreur)', delai: 'var(--issue-delai)', voix_inconnue: 'var(--issue-voix)' }
const TEINTES = [1, 2, 3, 4, 5].map((n) => `var(--serie-${n})`)

/** Un rang stable tiré du nom : le même modèle vise la même teinte dans toutes les vues et toutes les périodes. */
const rangDe = (cle) => [...String(cle)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7) % TEINTES.length

/**
 * La couleur de chaque série, `{ [cle]: couleur }`. Les séries arrivent de la plus grosse à la plus petite : la
 * première garde toujours sa teinte ; une suivante dont la teinte est prise reçoit la prochaine libre.
 */
export function couleursDesSeries(series, { issues = false } = {}) {
  if (series.length === 1 && !issues) return { [series[0].cle]: FIXES[series[0].cle] || TEINTES[0] }
  const prises = new Set()
  return Object.fromEntries(series.map(({ cle }) => {
    if (issues) return [cle, ISSUES[cle] || FIXES[CLE_AUTRES]]
    if (FIXES[cle]) return [cle, FIXES[cle]]
    let rang = rangDe(cle)
    for (let essai = 0; prises.has(rang) && essai < TEINTES.length; essai += 1) rang = (rang + 1) % TEINTES.length
    prises.add(rang)
    return [cle, TEINTES[rang]]
  }))
}

/** La part d'ambre d'une case de la grille des quotas, en %. Plafonnée : au-delà, le nombre écrit dedans devient illisible. */
export const partAmbre = (n, maximum) => Math.round(16 + (34 * n) / maximum)
