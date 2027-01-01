// [US-362] Les lots dormants du Parcours : un bandeau repliable en tête, une carte par lot oublié.
//
// Logique pure. Qui est dormant, depuis combien de jours et ce qui lui reste viennent de
// `parcours.dormants` (US-240, CA12) ; le seuil dit à l'écran est celui du serveur ; les gestes
// proposés restent ceux de `gestesDormant`. Rien n'est recalculé ici.
//
// Maquette « Pepiniere - Lots dormants.html » (option retenue : le bandeau en tête).

import { pepiniereChoisie, resteDormant, gestesDormant } from './parcours.js'
import { gestesDates } from './lotsJournal.js'
import { dateEnClair } from './ficheLot.js'
import { dateDuGeste } from './gestes.js'
import { symboleDeCulture } from './pictosCultures.js'
import { SUJET, normaliserSujet, parcellesAPreciser } from './contexteCompagnon.js'

const majuscule = (t) => (t ? t[0].toUpperCase() + t.slice(1) : t)
const minuscule = (t) => String(t ?? '').toLowerCase()

/** La parcelle factice des gestes sans planche (migration v12), marquée pépinière en base : pas un lieu. */
const PARCELLE_FACTICE = 'non localisé'

/** Le nom de la pépinière d'un dormant, ou `null` s'il n'en a pas. */
export function nomDeLaPepiniere(parcours, emplacementId) {
  if (emplacementId == null) return null
  const nom = (parcours?.pepinieres ?? []).find((p) => p.id === emplacementId)?.nom ?? null
  return minuscule(nom) === PARCELLE_FACTICE ? null : nom
}

/**
 * [CA5] Les dormants à montrer, dans l'ordre du serveur (le plus ancien geste d'abord) : le filtre
 * par pépinière et la recherche du Parcours s'y appliquent comme aux colonnes.
 */
export function dormantsAffiches(parcours, { filtre = null, q = '' } = {}) {
  const choisie = pepiniereChoisie(parcours, filtre)
  const t = String(q ?? '').trim().toLowerCase().replace(/^#/, '')
  return (parcours?.dormants ?? [])
    .filter((d) => !choisie || d.emplacement_id === choisie.id)
    .filter((d) => !t || `${d.lot?.numero ?? ''} ${d.lot?.culture ?? ''} ${d.lot?.variete ?? ''}`.toLowerCase().includes(t))
}

/** [CA2] « 1 lot dormant », « 3 lots dormants ». */
export const titreBandeau = (n) => `${n} lot${n > 1 ? 's' : ''} dormant${n > 1 ? 's' : ''}`

/** Ce que veut dire « dormant », avec le seuil que dit le serveur (jamais écrit en dur). */
export function definitionDormant(lots) {
  const seuil = (lots ?? []).map((l) => l.echeances?.dormance?.seuil_jours).find(Boolean)
  return `Rien noté depuis ${seuil ? `plus de ${seuil} jours` : 'longtemps'}, aucune mise en terre prévue`
}

const GESTE_DIT = Object.freeze({
  S: 'semis', G: 'mise en godet', D: 'déplacement', L: 'levée notée', T: 'mise en terre', V: 'vente', O: 'don', P: 'perte en godet',
})

/** « Dernier geste : mise en godet le 11 mai » ; sans le type quand le serveur ne le dit pas. */
export function dernierGesteEnClair(dormant, lot) {
  const date = String(dormant?.dernier_geste ?? '').slice(0, 10)
  if (!date) return null
  const geste = gestesDates(lot).filter((g) => g.date === date && GESTE_DIT[g.code]).pop()
  return `Dernier geste : ${geste ? `${GESTE_DIT[geste.code]} ` : ''}le ${dateEnClair(date)}`
}

/** [CA1, CA5, CA7] Ce que montre la carte d'un dormant, et ce qu'en dit le lecteur d'écran. */
export function carteDormant(dormant, lot, parcours, opts = {}) {
  const culture = dormant.lot?.culture ?? lot?.culture ?? ''
  const variete = dormant.lot?.variete ?? lot?.variete ?? ''
  const numero = dormant.lot?.numero ?? lot?.numero_lot ?? null
  const semis = dormant.lot?.date_semis ?? lot?.date_semis ?? null
  const reste = resteDormant(dormant)
  const jours = dormant.jours_sans_geste
  return {
    cle: String(dormant.lot?.id),
    dormant,
    lot,
    numero,
    nom: majuscule(culture),
    emoji: symboleDeCulture(culture, variete),
    sousTitre: [variete, semis ? `semé le ${dateEnClair(semis)}` : null].filter(Boolean).join(' · '),
    jours: `Sans geste depuis ${jours} j`,
    reste,
    pepiniere: nomDeLaPepiniere(parcours, dormant.emplacement_id),
    lieu: nomDeLaPepiniere(parcours, dormant.emplacement_id) ?? 'Sans emplacement',
    dernier: dernierGesteEnClair(dormant, lot),
    // [CA3, A37] « Mettre en terre » seulement avec des godets, puis « Clôturer ».
    gestes: gestesDormant(dormant, lot, opts),
    libelle: [
      numero != null ? `Lot dormant numéro ${numero}` : 'Lot dormant',
      minuscule(culture), `reste ${reste}`, `sans geste depuis ${jours} jours`,
    ].join(', '),
  }
}

/** La confirmation sur la carte : elle dit ce qui sera noté perdu. */
export function phraseCloture(carte, dateGeste = null) {
  const { date, ramenee } = dateDuGeste(dateGeste)
  const quand = dateGeste && !ramenee && date !== dateDuGeste(null).date ? ` à la date du ${dateEnClair(date)}` : ''
  return `Clôturer le lot #${carte.numero}${quand} ? Ce qui reste (${carte.reste}) sera noté perdu. Le lot passe dans « Terminés ».`
}

export const toastCloture = (numero) => `Lot #${numero} clôturé : il passe dans « Terminés ».`

// ── Le repli du bandeau ─────────────────────────────────────────────────────────────────────────

export const cleRepli = (potagerId) => `potager:dormants-replies:${potagerId ?? 'defaut'}`

/**
 * Déplié par défaut. Replié par le jardinier (`memoire` : les lots qui dormaient à ce moment-là),
 * il le reste jusqu'à ce qu'un NOUVEAU lot devienne dormant.
 */
export function bandeauDeplie(memoire, ids) {
  if (!Array.isArray(memoire)) return true
  return (ids ?? []).some((id) => !memoire.includes(id))
}

export function lireRepli(stockage, potagerId) {
  try {
    const v = JSON.parse(stockage?.getItem(cleRepli(potagerId)) ?? 'null')
    return Array.isArray(v) ? v : null
  } catch {
    return null
  }
}

export function ecrireRepli(stockage, potagerId, memoire) {
  try {
    if (memoire) stockage?.setItem(cleRepli(potagerId), JSON.stringify(memoire))
    else stockage?.removeItem(cleRepli(potagerId))
  } catch { /* navigation privée : le repli vaut pour cet écran seulement */ }
}

// ── « Mettre en terre » : Gaston s'ouvre déjà renseigné ──────────────────────────────────────────

/** Au plus ce nombre de parcelles en suggestion. */
export const PARCELLES_MAX = 6

/**
 * Le sujet de Gaston pour un lot dormant : « Lot #3 · Cornichon · 5 godets » au bandeau. Seul le
 * NUMÉRO du lot part au serveur (`contexteDuLot`) : une réponse libre ne le perd pas.
 */
export function sujetMiseEnTerre(carte) {
  const d = carte.dormant
  const culture = d.lot?.culture ?? ''
  const variete = d.lot?.variete ?? null
  return normaliserSujet({
    type: SUJET.LOT, culture, variete, numero: carte.numero,
    texte: `Lot #${carte.numero} · ${carte.nom} · ${carte.reste}`,
    miseEnTerre: {
      jours: d.jours_sans_geste,
      godets: d.reste?.godets ?? null,
      reste: carte.reste,
      emplacement: carte.pepiniere,
    },
  })
}

/** « Le lot #3 attend depuis 196 jours : 5 godets de cornichon en serre chaude. Où les mettez-vous en terre ? » */
export function phraseMiseEnTerre(sujet) {
  const m = sujet.miseEnTerre
  const quoi = m.godets ? `${m.godets} godet${m.godets > 1 ? 's' : ''}` : m.reste
  const ou = m.emplacement ? ` en ${minuscule(m.emplacement)}` : ''
  return `Le lot #${sujet.numero} attend depuis ${m.jours} jours : ${quoi} de ${minuscule(sujet.culture)}${ou}. Où les mettez-vous en terre ?`
}

/** Les parcelles proposées en suggestion : celles de pleine terre, dans l'ordre du potager. */
export const parcellesProposees = (plan) => parcellesAPreciser(plan).slice(0, PARCELLES_MAX)

/** Le contexte envoyé avec une réponse libre : le numéro du lot, rien d'autre. */
export function contexteDuLot(sujet) {
  return sujet?.miseEnTerre && sujet.numero != null ? { numero_lot: sujet.numero } : undefined
}

/**
 * Une parcelle touchée : la proposition de plantation du lot, construite sans modèle (comme une
 * carte « À placer », US-328). Rien n'est écrit avant « Confirmer ».
 */
export function placementDuLot(sujet, parcelle) {
  return {
    phrase: `Mettre en terre le lot #${sujet.numero} dans ${parcelle.parcelle}`,
    contexte: { parcelle_id: parcelle.parcelleId },
    carte: {
      culture: sujet.culture, variete: sujet.variete, quantite: sujet.miseEnTerre.godets,
      unite: 'plants', numero_lot: sujet.numero, sans_rang: true,
    },
  }
}

/** L'événement par lequel Gaston dit à la Pépinière qu'une mise en terre vient d'être confirmée. */
export const EVENEMENT_MISE_EN_TERRE = 'potager:mise-en-terre'

/**
 * Ce que la Pépinière annonce (avec « Annuler ») après les confirmations d'une série :
 * `confirmees` = `[{ carte, issue }]`. `null` si aucune plantation de CE lot n'a été écrite.
 */
export function bilanMiseEnTerre(numero, confirmees) {
  const evenements = []
  const plants = []
  const parcelles = []
  for (const { carte, issue } of confirmees ?? []) {
    const items = carte?.items ?? []
    ;(issue?.enregistres ?? []).forEach((e, i) => {
      const item = items[i]
      if (item?.action !== 'plantation' || Number(item._lot_numero) !== Number(numero)) return
      evenements.push(e.event_id)
      if (Number(item.quantite) > 0) plants.push(Number(item.quantite))
      if (item.parcelle) parcelles.push(minuscule(item.parcelle))
    })
  }
  if (!evenements.length) return null
  const n = plants.reduce((a, b) => a + b, 0)
  const detail = [n ? `${n} plant${n > 1 ? 's' : ''}` : null, [...new Set(parcelles)].join(' et ') || null].filter(Boolean).join(', ')
  return { numero, evenements, texte: `Lot #${numero} mis en terre${detail ? ` : ${detail}` : ''}.` }
}
