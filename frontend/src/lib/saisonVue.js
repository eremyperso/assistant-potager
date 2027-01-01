// [US-368] La vue Saison : ce que la page montre d'une saison, sans le moindre calcul de chiffre.
//
// Tout ce qui est compté (kg, pieds, rendement, statut) vient de `GET /saisons/{annee}` (US-367) ; ce
// module ne fait que RANGER (colonnes, groupements) et ÉCRIRE (périodes, quantités, donnée manquante
// nommée). Une récolte en pièces ou en bottes n'est jamais convertie en kg (US-036, INC-008).
//
// Maquette « Saison - Bilan EPIC 22 » (Claude Design) : un cadre des kilos, puis les statuts en kanban.

export const STATUT_A_CLORE = 'a_clore'
export const STATUT_EN_COURS = 'en_cours'
export const STATUT_VIVACE = 'vivace'
export const STATUT_TERMINEE = 'terminee'
/** Dans une saison passée, une culture non finie au 31 décembre est dite « en cours » par le serveur (D2). */
export const COLONNE_SUITE = 'suite'

export const GROUPEMENTS = Object.freeze([
  { cle: 'culture', libelle: 'Par culture' },
  { cle: 'parcelle', libelle: 'Par parcelle' },
  { cle: 'famille', libelle: 'Par famille botanique' },
])
export const GROUPEMENT_INITIAL = 'culture'
export const groupementInitial = (g) => (GROUPEMENTS.some((x) => x.cle === g) ? g : GROUPEMENT_INITIAL)

const MOIS_COURTS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']
const MOIS_LONGS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']

const lireIso = (iso) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso ?? ''))
  return m ? { an: Number(m[1]), mois: Number(m[2]) - 1, jour: Number(m[3]) } : null
}

/** « 6 juin », avec l'année quand elle n'est pas celle de la saison (« 20 mars 2026 »). */
export function jourCourt(iso, annee = null) {
  const d = lireIso(iso)
  if (!d) return ''
  const base = `${d.jour === 1 ? '1er' : d.jour} ${MOIS_COURTS[d.mois]}`
  return annee != null && d.an !== annee ? `${base} ${d.an}` : base
}

/** « 13 décembre » : la date de référence en toutes lettres (« Au 13 décembre »). */
export function jourLong(iso) {
  const d = lireIso(iso)
  return d ? `${d.jour === 1 ? '1er' : d.jour} ${MOIS_LONGS[d.mois]}` : ''
}

const virgule = (n) => String(n).replace('.', ',')
const arrondi = (v, d) => Math.round(v * 10 ** d) / 10 ** d

/** « 38 kg », « 0,5 kg » : au dixième, sans zéro inutile. */
export function kgEnTexte(kg) {
  const v = arrondi(Number(kg) || 0, 1)
  return `${virgule(v)} kg`
}

const pluriel = (n, un, plusieurs) => (n > 1 ? plusieurs : un)

/** « 45 pièces », « 9 bottes » : l'unité telle que le serveur l'a donnée, jamais convertie. */
export function autreEnTexte({ unite, quantite }) {
  const n = arrondi(Number(quantite) || 0, 2)
  const u = unite === 'pièces' ? pluriel(n, 'pièce', 'pièces') : unite === 'bottes' ? pluriel(n, 'botte', 'bottes') : unite
  return `${virgule(n)} ${u}`
}

/** La production de la saison d'une culture : kg et/ou pièces et bottes (jamais sommés). `''` si rien. */
export function productionEnTexte(culture) {
  const r = culture?.recolte_saison ?? culture?.recolte ?? {}
  const parts = []
  if (r.kg > 0) parts.push(kgEnTexte(r.kg))
  for (const a of r.autres ?? []) if (a.quantite > 0) parts.push(autreEnTexte(a))
  return parts.join(' · ')
}

/** Le rendement, seulement quand le dénominateur est connu : par pied, sinon par mètre de rang, sinon par m². */
export function rendementEnTexte(culture) {
  const r = culture?.rendement ?? {}
  if (r.kg_par_pied != null) return `${virgule(arrondi(r.kg_par_pied, 2))} kg/pied`
  if (r.kg_par_metre_rang != null) return `${virgule(arrondi(r.kg_par_metre_rang, 2))} kg/m de rang`
  if (r.kg_par_m2 != null) return `${virgule(arrondi(r.kg_par_m2, 2))} kg/m²`
  return ''
}

/** « 6 pieds », « 3 pieds sur 4 » après une perte, « 3 m² semés » : ce qui est en terre. */
export function quantiteEnTerreEnTexte(culture) {
  const t = culture?.en_terre ?? {}
  if (t.pieds_plantes) {
    const restants = Math.max(0, t.pieds_plantes - (t.pieds_perdus ?? 0)
      - (culture.statut === STATUT_TERMINEE ? 0 : t.pieds_recoltes ?? 0))   // [US-402 / CA5] le même reste qu'au plan
    // [US-402 / CA5] Récoltée sans compter : ce qui a été mis en terre, jamais lu comme un reste.
    if ((culture?.manquants ?? []).some((m) => m.code === 'pieds_recoltes_inconnus')) {
      return `${t.pieds_plantes} ${pluriel(t.pieds_plantes, 'pied installé', 'pieds installés')}`
    }
    const texte = `${restants} ${pluriel(restants, 'pied', 'pieds')}`
    return restants < t.pieds_plantes ? `${texte} sur ${t.pieds_plantes}` : texte
  }
  const s = t.semis
  if (s?.quantite) return `${virgule(arrondi(Number(s.quantite), 2))} ${s.unite || ''}`.trim()
  return ''
}

/** La donnée manquante, nommée : jamais un blanc, jamais un zéro qui laisserait croire à une mesure. */
export function donneeManquante(culture) {
  const codes = new Set((culture?.manquants ?? []).map((m) => m.code))
  if (codes.has('fin_non_notee')) return 'fin non notée'
  if (codes.has('recolte_sans_poids') && !productionEnTexte(culture)) return 'récolte sans poids'
  if (!productionEnTexte(culture)) return 'aucune récolte notée'
  return ''
}

/** « 6 juin → 13 déc », « depuis le 10 juin », « plantée le 10 avr. » (vivace). */
export function periodeEnTexte(culture, annee) {
  const debut = culture?.en_terre_le
  const d = lireIso(debut)
  if (!d) return ''
  if (culture.statut === STATUT_VIVACE) {
    return d.an === annee ? `plantée le ${jourCourt(debut)}` : `plantée en ${d.an}`
  }
  if (culture.fin && culture.statut === STATUT_TERMINEE) return `${jourCourt(debut)} → ${jourCourt(culture.fin, annee)}`
  return `depuis le ${jourCourt(debut)}`
}

/** « depuis 2025 » : la culture est venue de l'année d'avant (D2, chevauchement), dite sur sa carte. */
export const depuisAnnee = (culture, annee) => {
  const d = lireIso(culture?.en_terre_le)
  return d && d.an < annee ? d.an : null
}

// ── Les colonnes (le kanban des statuts) ────────────────────────────────────────────────────

export const COLONNES_SAISON = Object.freeze({
  [STATUT_A_CLORE]: { cle: STATUT_A_CLORE, libelle: 'À clore', icone: 'horloge' },
  [STATUT_EN_COURS]: { cle: STATUT_EN_COURS, libelle: 'En cours', icone: 'pousse' },
  [STATUT_VIVACE]: { cle: STATUT_VIVACE, libelle: 'Vivaces', icone: 'vivace' },
  [STATUT_TERMINEE]: { cle: STATUT_TERMINEE, libelle: 'Terminées', icone: 'coche' },
})

/**
 * Les colonnes d'une saison et leurs cultures, dans l'ordre de la maquette.
 *
 * - Saison en cours : À clore (masquée quand elle est vide), En cours, Vivaces, Terminées.
 * - Saison passée : Terminées, Vivaces, « Continuent en {année+1} » (le serveur dit « en cours » une culture
 *   qui a continué au-delà du 31 décembre). Une culture « à clore » d'une saison passée garde sa colonne,
 *   masquée quand elle est vide.
 */
export function colonnesDeSaison(cultures, { annee, anneeEnCours }) {
  const liste = cultures ?? []
  const de = (statut) => liste.filter((c) => c.statut === statut)
  const enCours = annee >= anneeEnCours
  const colonnes = enCours
    ? [STATUT_A_CLORE, STATUT_EN_COURS, STATUT_VIVACE, STATUT_TERMINEE].map((s) => ({ ...COLONNES_SAISON[s], cultures: de(s) }))
    : [
      { ...COLONNES_SAISON[STATUT_A_CLORE], cultures: de(STATUT_A_CLORE) },
      { ...COLONNES_SAISON[STATUT_TERMINEE], cultures: de(STATUT_TERMINEE) },
      { ...COLONNES_SAISON[STATUT_VIVACE], cultures: de(STATUT_VIVACE) },
      { cle: COLONNE_SUITE, libelle: `Continuent en ${annee + 1}`, icone: 'suite', cultures: de(STATUT_EN_COURS) },
    ]
  return colonnes
    .filter((c) => !(c.cle === STATUT_A_CLORE && c.cultures.length === 0))
    .map((c) => ({ ...c, total: c.cultures.length, titre: `${c.libelle} · ${c.cultures.length}` }))
}

/** La colonne ouverte au départ : « À clore » quand elle existe (c'est ce qu'il y a à faire), sinon la première. */
export const colonneInitiale = (colonnes) => (colonnes.find((c) => c.cle === STATUT_A_CLORE) ?? colonnes[0])?.cle ?? null

// ── Les groupements d'une colonne ───────────────────────────────────────────────────────────

const comparer = (a, b) => String(a ?? '').localeCompare(String(b ?? ''), 'fr')
const numeroLot = (c) => c?.pepiniere?.numero_lot ?? c?.numero_lot ?? null

/**
 * Les cultures d'une colonne, groupées. Chaque groupe : `{ cle, titre, cultures }` ; `titre` est `null`
 * quand il n'y a rien à dire (par culture : une culture seule ne porte pas d'en-tête).
 *
 * - Par culture : les cultures d'un même lot sont regroupées sous « Tomate · lot n° 3 · 2 parcelles ».
 * - Par parcelle, par famille : « nom · n ».
 */
export function groupesDeColonne(cultures, groupement = GROUPEMENT_INITIAL) {
  const liste = [...(cultures ?? [])]
  const cleDe = (c) => {
    if (groupement === 'parcelle') return c.parcelle || 'Sans parcelle'
    if (groupement === 'famille') return c.famille || 'Autres'
    const lot = numeroLot(c)
    return `${c.culture}|${lot != null ? `lot-${lot}` : `id-${c.id}`}`
  }
  const groupes = new Map()
  for (const c of liste) {
    const cle = cleDe(c)
    if (!groupes.has(cle)) groupes.set(cle, [])
    groupes.get(cle).push(c)
  }
  const ordre = (a, b) => (a === 'Autres' || a === 'Sans parcelle' ? 1 : b === 'Autres' || b === 'Sans parcelle' ? -1 : comparer(a, b))
  return [...groupes.entries()].sort(([a], [b]) => ordre(a, b)).map(([cle, items]) => {
    items.sort((x, y) => comparer(x.culture, y.culture) || comparer(x.variete, y.variete) || comparer(x.parcelle, y.parcelle))
    if (groupement !== 'culture') return { cle, titre: `${cle} · ${items.length}`, cultures: items }
    const lot = numeroLot(items[0])
    const titre = items.length > 1 && lot != null
      ? `${items[0].culture} · lot n° ${lot} · ${items.length} ${pluriel(items.length, 'parcelle', 'parcelles')}`
      : null
    return { cle, titre, cultures: items }
  })
}

/** La recherche (culture, variété ou parcelle), sans accents ni casse. */
const nu = (t) => String(t ?? '').normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()
export function repondALaRecherche(culture, q) {
  const mot = nu(q).trim()
  if (!mot) return true
  return [culture.culture, culture.variete, culture.parcelle].some((t) => nu(t).includes(mot))
}

// ── Le cadre des kilos ──────────────────────────────────────────────────────────────────────

/** Le cadre des kilos : « 38 kg récoltés en 2026 » et, dessous, les pièces et bottes à part (jamais converties). */
export function cadreDesKilos(synthese) {
  const annee = synthese?.saison
  const kg = Number(synthese?.kg_recoltes) || 0
  const parUnite = new Map()
  for (const p of synthese?.recoltes_en_pieces ?? []) {
    parUnite.set(p.unite, (parUnite.get(p.unite) ?? 0) + (Number(p.quantite) || 0))
  }
  const autres = [...parUnite.entries()].map(([unite, quantite]) => autreEnTexte({ unite, quantite }))
  return {
    kg,
    texteKg: kgEnTexte(kg),
    libelle: `récoltés en ${annee}`,
    autres,
    // Rien de pesé ni de compté : le cadre le dit au lieu d'afficher « 0 kg » comme une mesure.
    vide: kg === 0 && autres.length === 0,
  }
}

/** La ligne sous le titre : « Au 13 décembre » (règle des temps) ou « Saison 2025 · du 1er janvier au 31 décembre ». */
export function ligneDeContexte({ annee, anneeEnCours, dateRef }) {
  if (annee < anneeEnCours) return `Saison ${annee} · du 1er janvier au 31 décembre`
  return `Au ${jourLong(dateRef)}`
}

/** Le texte d'une colonne vide : l'état et le contexte (la saison, l'année), jamais un simple « vide ». */
export function texteColonneVide(cle, { annee, anneeEnCours }) {
  const contexte = annee >= anneeEnCours ? 'cette saison' : `en ${annee}`
  const pourLinstant = annee >= anneeEnCours ? ' pour l’instant' : ''
  switch (cle) {
    case STATUT_A_CLORE: return { titre: 'Rien à clore', phrase: `Toutes les cultures ${contexte} ont leur fin notée.` }
    case STATUT_EN_COURS: return { titre: 'Rien en terre', phrase: `Aucune culture en cours ${contexte}.` }
    case STATUT_VIVACE: return { titre: 'Aucune vivace', phrase: `Pas de culture vivace ${contexte}.` }
    case STATUT_TERMINEE: return { titre: 'Rien de terminé', phrase: `Aucune culture terminée ${contexte}${pourLinstant}.` }
    default: return { titre: 'Tout s’est terminé dans l’année', phrase: `Aucune culture de ${annee} ne continue en ${annee + 1}.` }
  }
}

/**
 * [US-373 / CA4] Le Mot de Gaston de la vue Saison, sans modèle : à clore > fin notée tard > rien. Les chiffres
 * viennent du serveur (`synthese.par_statut`, `culture.signaux`) ; rien n'est déduit ici.
 */
export function motDeSaison({ synthese, cultures, annee } = {}) {
  const n = nombreAClore(synthese)
  if (n) {
    return {
      texte: `**${n} ${n > 1 ? 'cultures n’ont' : 'culture n’a'} pas de fin notée.** Je ${n > 1 ? 'les' : 'la'} passe en revue ?`,
      actions: [{ libelle: 'Passer en revue', vue: 'saison', intention: { revue: 'oui', statut: STATUT_A_CLORE, annee } }],
    }
  }
  const tardives = (cultures ?? []).filter((c) => c.signaux?.some((s) => s.code === 'fin_tardive'))
  if (!tardives.length) return null
  const [c] = tardives
  const texte = tardives.length > 1
    ? `**${tardives.length} fins sont notées longtemps après la dernière récolte.** Je vous montre la première ?`
    : `**${c.culture}${c.parcelle ? ` (${c.parcelle})` : ''} : fin notée bien après la dernière récolte.** Je vous montre ?`
  return { texte, actions: [{ libelle: 'Voir le bilan', vue: 'saison', intention: { bilan: c.id, annee } }] }
}

/** Le nombre de cultures « à clore » de la saison. */
export const nombreAClore = (synthese) => synthese?.par_statut?.[STATUT_A_CLORE] ?? 0
