import { LIBELLE_NIVEAU, etoilesAffichables } from './confiance.js'

// [US-061] Règles d'affichage d'un lot de pépinière.
// Isolées de la vue pour être vérifiables : le déroulé de référence du CA2 doit
// donner exactement les valeurs du tableau de l'US, dénominateur variable compris.

/** [CA11] Code couleur du taux de germination : vert ≥ 80 %, ambre 50–79 %, rouge en dessous. */
export function tauxTint(taux) {
  if (taux == null) return 'blue'
  if (taux >= 80) return 'brand'
  if (taux >= 50) return 'amber'
  return 'red'
}

/**
 * [CA2] Les quantités et les trois pourcentages d'un lot.
 *
 * Le dénominateur des barres Godet et Terre change de nature au cours de la vie
 * du lot : tant qu'il reste des graines à lever, il vaut le nombre de graines
 * semées ; une fois la germination close, il vaut le nombre de plants réellement
 * obtenus. Un lot sans semis rattaché n'a jamais eu de graines connues : il se
 * calcule d'emblée sur ses plants.
 *
 * [CA5] `germination` vaut `null` — la frise ne remplit alors rien — quand aucune
 * graine semée n'est connue, plutôt que d'afficher un 0 % trompeur.
 */
export function stades(lot) {
  const S = lot.graines_semees ?? 0
  const P = lot.plants_obtenus ?? 0
  const T = lot.nb_plantes ?? 0
  const G = lot.stock_residuel_godet ?? 0
  const V = lot.nb_vendus ?? 0
  const L = lot.nb_pertes_godet ?? 0

  const close = lot.sans_semis_rattache || lot.etat_germination === 'close'
  const D = close ? P : (S || P)
  const part = (n) => (D > 0 ? Math.round((n / D) * 100) : 0)

  // [CA?] La frise représente l'avancement de chaque phase — combien en est
  // sorti —, pas un taux de réussite ni un stock restant. Une phase encore
  // ouverte (des graines pas toutes soldées, du stock godet non écoulé) se
  // remplit au fil de ce qui en est sorti ; une phase close (plus rien en
  // attente) est pleine même si rien n'en est jamais sorti par ailleurs.
  const closeGodet = P > 0 && G === 0

  return {
    S, P, T, G, V, L,
    germination: lot.sans_semis_rattache || S <= 0 ? null : Math.round((P / S) * 100),
    germinationAvancement: close ? 100 : part(P),
    godet: closeGodet ? 100 : part(T + V + L + (lot.nb_donnes ?? 0)),
    terre: part(T),
  }
}

/**
 * Stade courant du lot, index de la frise à trois segments de la maquette :
 * 0 Germination, 1 Godet, 2 Terre.
 *
 * Un lot est « en germination » tant qu'aucun plant n'a été mis en godet, et
 * passe en « Terre » lorsqu'il n'a plus de godet disponible mais des plants en
 * place — c'est-à-dire quand il n'y a plus rien à repiquer.
 */
export function stadeCourant(lot, st = stades(lot)) {
  if (st.P === 0) return 0
  if (st.G === 0 && st.T > 0) return 2
  return 1
}

/**
 * Segment de la frise portant la pastille de position — distinct de
 * `stadeCourant` (le badge de tête, qui répond à « qu'est-ce qu'il me reste à
 * faire ? » et reste sur Godet tant que du stock y est disponible).
 *
 * La pastille répond à une autre question : « où en est-on allé le plus
 * loin ? ». Si de la mise en terre a déjà eu lieu, elle y est — même s'il
 * reste du stock en godet à écouler ; ce stock restant continue simplement à
 * se voir dans le remplissage de la barre Godet, qui reste sous les 100 %.
 * Même raisonnement entre Germination et Godet.
 */
export function stadeAvancement(lot, st = stades(lot)) {
  if (st.T > 0) return 2
  if (st.P > 0) return 1
  return 0
}

/**
 * Badge de germination de la maquette : un seul libellé, `Germination N %`,
 * coloré par le taux.
 *
 * La distinction « en cours » / « close » n'est plus rendue — un taux de
 * germination est un taux de germination, et le doubler d'un « Réussite N % »
 * pour la même valeur n'apprenait rien. Seules les deux situations où le taux
 * n'existe pas gardent un libellé propre.
 */
export function phaseGermination(lot, st = stades(lot)) {
  if (lot.sans_semis_rattache) {
    return {
      tint: 'violet',
      label: 'Germination inconnue',
      aide: "Aucun semis n'est rattaché à ce lot : son taux de germination ne peut pas être établi.",
    }
  }
  if (lot.etat_germination === 'indeterminee') {
    return {
      tint: 'amber',
      label: 'Germination indéterminée',
      aide: "Nombre de graines d'origine non déclaré sur au moins une mise en godet — le taux ne peut pas être établi.",
    }
  }
  const taux = st.germination ?? lot.taux_germination ?? 0
  return {
    tint: tauxTint(taux),
    label: `Germination ${taux} %`,
    aide: 'Part des graines semées ayant effectivement donné un plant.',
  }
}

/** Jours écoulés depuis le semis — `null` si le lot n'a pas de date de semis. */
export function joursDepuis(dateISO, aujourdhui = new Date()) {
  if (!dateISO) return null
  const d = new Date(`${dateISO}T00:00:00`)
  if (Number.isNaN(d.getTime())) return null
  return Math.max(0, Math.floor((aujourdhui - d) / 86400000))
}

/**
 * [US-208 / CA6] L'emplacement d'un lot et le type de sa pépinière.
 * « Serre · pépinière chaude », « Châssis · type non renseigné » — le type
 * absent est écrit, jamais supposé (RT2). Un lot sans emplacement connu reste
 * « Pépinière » : il n'a pas de pépinière dont on puisse dire le type.
 */
export function emplacementLot(lot) {
  // [US-210 / CA5] L'emplacement COURANT, calculé par l'API (godets localisés, sinon semis).
  const emp = lot?.emplacement
  const nom = emp ? emp.nom : lot?.parcelle
  const typePep = emp ? emp.type_pepiniere : lot?.type_pepiniere
  if (!nom) return emp ? 'Emplacement non renseigné' : 'Pépinière'
  const type = typePep ? `pépinière ${typePep}` : 'type non renseigné'
  return `${nom} · ${type}`
}

/**
 * [US-209 / CA10, CA11] Le numéro court d'un lot, tel qu'on l'écrit sur l'étiquette :
 * « #128 ». Le lot « godets sans semis rattaché » n'en a pas — il n'affiche rien.
 */
export function libelleNumeroLot(lot) {
  return lot?.numero_lot != null ? `#${lot.numero_lot}` : null
}

/**
 * [US-209 / CA11] Lit ce que le jardinier tape dans « Aller au lot n° » : « 128 »,
 * « #128 », « n° 128 », « lot 128 ». Retourne l'entier, ou null si ce n'est pas un numéro.
 */
export function lireNumeroLot(saisie) {
  const m = /^\s*(?:lot\s*)?(?:n\s*[°º.]?\s*)?#?\s*(\d{1,6})\s*$/i.exec(String(saisie ?? ''))
  return m ? Number(m[1]) : null
}

/** [US-209 / CA11] Le message d'un numéro inconnu — identique pour le champ et l'adresse. */
export const messageLotInconnu = (numero) => `Aucun lot n° ${numero} dans ce potager`

// ── [US-220] La confiance d'une culture « à semer » ───────────────────────────

/**
 * [US-220 / CA8] Une culture « À semer » évaluée pour plusieurs types de
 * pépinière : un niveau par type, en mots puis en étoiles — « pépinière chaude :
 * confiance élevée ★★★ ». Vide quand une seule évaluation dit tout. Rien n'est
 * recalculé : niveaux et libellés viennent du moteur (`confiance.par_pepiniere`).
 */
export function niveauxParPepiniere(culture) {
  return (culture?.confiance?.par_pepiniere ?? [])
    .filter((n) => n.etoiles)
    .map((n) => `${n.pepiniere?.libelle ?? 'pépinière'} : ${LIBELLE_NIVEAU[n.etoiles].toLowerCase()} ${etoilesAffichables(n.etoiles)}`)
}
