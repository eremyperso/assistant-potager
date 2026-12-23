/**
 * Client API — tous les appels vers FastAPI centralisés ici.
 * VITE_API_URL : http://localhost:8001 en dev (tunnel SSH), URL prod en production.
 *
 * [US-044] Authentification JWT : l'access token est lu depuis localStorage à
 * chaque requête (mis à jour par AuthContext après /auth/login ou /auth/refresh).
 * Sur une réponse 401 { code: "token_expired" }, un unique refresh automatique
 * est tenté via /auth/refresh puis la requête d'origine est rejouée — sans
 * redemander le mot de passe à l'utilisateur.
 */

const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8001'

const LS_ACCESS_TOKEN  = 'potager_access_token'
const LS_REFRESH_TOKEN = 'potager_refresh_token'

function getAccessToken() {
  try { return localStorage.getItem(LS_ACCESS_TOKEN) || '' } catch { return '' }
}

function getRefreshToken() {
  try { return localStorage.getItem(LS_REFRESH_TOKEN) || '' } catch { return '' }
}

export function setTokens({ access_token, refresh_token } = {}) {
  try {
    if (access_token) localStorage.setItem(LS_ACCESS_TOKEN, access_token)
    if (refresh_token) localStorage.setItem(LS_REFRESH_TOKEN, refresh_token)
  } catch {}
}

export function clearTokens() {
  try {
    localStorage.removeItem(LS_ACCESS_TOKEN)
    localStorage.removeItem(LS_REFRESH_TOKEN)
  } catch {}
}

function headers() {
  const h = { 'Content-Type': 'application/json' }
  const token = getAccessToken()
  if (token) h['Authorization'] = `Bearer ${token}`
  return h
}

// Notifie AuthContext qu'une session ne peut plus être maintenue (refresh
// impossible) — déclenche un retour à l'écran de connexion.
function notifySessionExpired() {
  clearTokens()
  window.dispatchEvent(new CustomEvent('potager:auth:session-expired'))
}

let _refreshEnCours = null

async function rafraichirAccessToken() {
  const refresh_token = getRefreshToken()
  if (!refresh_token) return false

  // Mutualise les refresh concurrents (plusieurs requêtes en 401 en même temps)
  if (!_refreshEnCours) {
    _refreshEnCours = fetch(`${BASE}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token }),
    })
      .then(async (res) => {
        if (!res.ok) return false
        const body = await res.json()
        setTokens(body)
        return true
      })
      .catch(() => false)
      .finally(() => { _refreshEnCours = null })
  }
  return _refreshEnCours
}

async function requeteAvecRefresh(path, options) {
  let res = await fetch(`${BASE}${path}`, options)

  if (res.status === 401) {
    let code = null
    try { code = (await res.clone().json())?.detail?.code } catch {}

    if (code === 'token_expired') {
      const ok = await rafraichirAccessToken()
      if (ok) {
        // [US-302] Un envoi de fichier garde ses en-têtes sans Content-Type (frontière multipart).
        const { 'Content-Type': _json, ...sansType } = headers()
        const formulaire = typeof FormData !== 'undefined' && options?.body instanceof FormData
        res = await fetch(`${BASE}${path}`, { ...options, headers: formulaire ? sansType : headers() })
      } else {
        notifySessionExpired()
      }
    } else {
      notifySessionExpired()
    }
  }

  return res
}

async function get(path) {
  const res = await requeteAvecRefresh(path, { headers: headers() })
  if (!res.ok) throw new Error(`Erreur API ${res.status} sur ${path}`)
  return res.json()
}

// [US-301] Un fichier audio protégé par le jeton : rendu en URL d'objet, à révoquer par l'appelant.
async function getUrlAudio(path) {
  const res = await requeteAvecRefresh(path, { headers: headers() })
  if (!res.ok) throw new Error(`Erreur API ${res.status} sur ${path}`)
  return URL.createObjectURL(await res.blob())
}

// [US-302] Envoi d'un fichier (multipart) : le navigateur pose lui-même le Content-Type et sa
// frontière, d'où des en-têtes sans `Content-Type: application/json`. Mêmes erreurs que `post`.
async function postFormulaire(path, formulaire) {
  const { 'Content-Type': _json, ...entetes } = headers()
  const res = await requeteAvecRefresh(path, { method: 'POST', headers: entetes, body: formulaire })
  if (!res.ok) {
    const detail = await res.clone().json().catch(() => ({}))
    const err = new Error(detail?.detail?.message || detail?.detail || `Erreur API ${res.status} sur ${path}`)
    err.statut = res.status
    err.code = detail?.detail?.code ?? null
    throw err
  }
  return res.json()
}

// [US-304] Un MP3 rendu par un POST (lecture d'une réponse de Gaston) : rendu en URL d'objet, à
// révoquer par l'appelant. Mêmes erreurs que `post` (`statut`, `code`).
async function postUrlAudio(path) {
  const res = await requeteAvecRefresh(path, { method: 'POST', headers: headers() })
  if (!res.ok) {
    const detail = await res.clone().json().catch(() => ({}))
    const err = new Error(detail?.detail?.message || detail?.detail || `Erreur API ${res.status} sur ${path}`)
    err.statut = res.status
    err.code = detail?.detail?.code ?? null
    throw err
  }
  return URL.createObjectURL(await res.blob())
}

async function post(path, body) {
  const options = { method: 'POST', headers: headers() }
  if (body !== undefined) options.body = JSON.stringify(body)
  const res = await requeteAvecRefresh(path, options)
  if (!res.ok) {
    const detail = await res.clone().json().catch(() => ({}))
    const err = new Error(detail?.detail?.message || detail?.detail || `Erreur API ${res.status} sur ${path}`)
    // [US-271 / CA4] Le statut et le code métier, pour dire l'erreur en clair (`lib/compagnon.messageErreur`).
    err.statut = res.status
    err.code = detail?.detail?.code ?? null
    err.etat = detail?.detail?.etat ?? null  // [US-272 / CA2] l'état réel d'une proposition déjà traitée
    throw err
  }
  return res.json()
}

// [US-374] POST répondu par un 204 : mêmes erreurs, aucun corps à lire.
async function postSansCorps(path, body) {
  const options = { method: 'POST', headers: headers() }
  if (body !== undefined) options.body = JSON.stringify(body)
  const res = await requeteAvecRefresh(path, options)
  if (!res.ok) {
    const detail = await res.clone().json().catch(() => ({}))
    throw new Error(detail?.detail || `Erreur API ${res.status} sur ${path}`)
  }
}

// [US-074] PATCH /potagers/{id} — mêmes conventions d'erreur que post()
async function patch(path, body) {
  const options = { method: 'PATCH', headers: headers() }
  if (body !== undefined) options.body = JSON.stringify(body)
  const res = await requeteAvecRefresh(path, options)
  if (!res.ok) {
    const detail = await res.clone().json().catch(() => ({}))
    const err = new Error(detail?.detail?.message || detail?.detail || `Erreur API ${res.status} sur ${path}`)
    // [US-230 / E5] Le champ fautif, quand le serveur l'a nommé : l'écran pose
    // le message SOUS ce champ-là, et laisse les autres saisies en place.
    err.champ = detail?.detail?.champ ?? null
    err.statut = res.status
    throw err
  }
  return res.json()
}

// [US-265] PUT — mêmes conventions d'erreur que patch()
async function put(path, body) {
  const options = { method: 'PUT', headers: headers() }
  if (body !== undefined) options.body = JSON.stringify(body)
  const res = await requeteAvecRefresh(path, options)
  if (!res.ok) {
    const detail = await res.clone().json().catch(() => ({}))
    throw new Error(detail?.detail?.message || detail?.detail || `Erreur API ${res.status} sur ${path}`)
  }
  return res.json()
}

// [US-084 / CA4] `body` optionnel : DELETE /potagers/{id} transporte la
// re-saisie du mot de passe. `err.code` reporte le code métier renvoyé par
// l'API (`mot_de_passe_invalide`, `trop_d_echecs`) — l'appelant doit pouvoir
// distinguer « tentative refusée, on reste dans la confirmation » de
// « opération abandonnée, on referme », ce qu'un message seul ne permet pas.
async function del(path, body) {
  const options = { method: 'DELETE', headers: headers() }
  if (body !== undefined) options.body = JSON.stringify(body)
  const res = await requeteAvecRefresh(path, options)
  if (!res.ok) {
    const detail = await res.clone().json().catch(() => ({}))
    const err = new Error(detail?.detail?.message || detail?.detail || `Erreur API ${res.status} sur ${path}`)
    err.code = detail?.detail?.code
    throw err
  }
  // [US-224] Un 204 n'a PAS de corps : `res.json()` y lève
  // « Unexpected end of JSON input », et l'appelant croit à un échec alors que
  // la suppression a bien eu lieu — constaté à l'écran sur le retrait d'un
  // geste de la file, qui laissait la liste inchangée.
  if (res.status === 204) return null
  return res.json()
}

function qs(params) {
  const s = new URLSearchParams(params).toString()
  return s ? '?' + s : ''
}

export const api = {
  health:     () => get('/health'),
  // [US-030/US-031] dateRef optionnel : ISO YYYY-MM-DD ou null → état à la date passée
  // [US-083 / CA7] potagerId optionnel : consulte un potager archivé (non-actif)
  plan:       (dateRef, potagerId) => get(`/plan${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-322 / CA4] Le suivi d'une culture en place : une seule lecture.
  // [US-365 / CA1] Avec `serieId` : cette culture de saison, en place ou terminée, avec son carnet.
  suiviCulture: ({ parcelleId, culture, variete, serieId, dateRef, potagerId }) => get(`/plan/suivi${qs({
    ...(serieId != null ? { serie_id: serieId, ...(parcelleId != null && { parcelle_id: parcelleId }) } : { parcelle_id: parcelleId, culture }),
    ...(variete && { variete }), ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }),
  })}`),
  // [US-176 / CA11] Calendrier conseillé de toutes les cultures de l'écran Plan, en un appel
  // [US-070 / CA8] dateRef : les projections recalées se placent à la date de référence
  // [US-376] `variete` : calendrier propre à une variété (fiche d'une seule culture)
  calendriersPlan: (cultures, potagerId, dateRef, variete) => {
    const p = new URLSearchParams()
    for (const c of cultures) p.append('culture', c)
    if (potagerId) p.append('potager_id', potagerId)
    if (dateRef) p.append('date_ref', dateRef)
    if (variete) p.append('variete', variete)
    return get(`/plan/calendriers?${p.toString()}`)
  },
  // [US-180 / CA6] Confiance de la semaine de toutes les cultures de l'écran Plan,
  // en un appel et une seule lecture météo : les actions en fenêtre ou à un mois
  // de la date de référence, de la mieux placée à la moins bonne.
  confiancesPlan: (cultures, potagerId, dateRef, variete) => {
    const p = new URLSearchParams()
    for (const c of cultures) p.append('culture', c)
    if (potagerId) p.append('potager_id', potagerId)
    if (dateRef) p.append('date', dateRef)
    if (variete) p.append('variete', variete)
    return get(`/plan/confiances/candidates?${p.toString()}`)
  },
  stats:      (dateRef, potagerId) => get(`/stats${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-072] Détail par variété toutes cultures confondues, avec parcelles — écran Stocks (US-073)
  statsVarietes: (dateRef, potagerId) => get(`/stats/varietes${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  godets:     (dateRef, potagerId) => get(`/godets${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  cultures:   () => get('/cultures'),
  // [US-204] Lecture unique de l'écran Cultures — présence au potager, calendrier de la zone, fenêtre.
  // [US-361] Elle ne porte plus de confiance : celle d'UNE culture se lit par `confiancesPlan`.
  vueCultures: (dateRef, potagerId) =>
    get(`/cultures/vue${qs({ ...(dateRef && { date: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-206/US-207] Fiche structurée d'une culture — référentiel, variétés
  // cultivées, voisinages, bioagresseurs. `dateRef`/`potagerId` optionnels.
  ficheCulture: (culture, potagerId, dateRef, variete) =>
    get(`/cultures/${encodeURIComponent(culture)}/fiche${qs({ ...(potagerId && { potager_id: potagerId }), ...(dateRef && { date: dateRef }), ...(variete && { variete }) })}`),
  historique: (params = {}) => get(`/historique${qs(params)}`),
  meteoHistory: (days = 30) => get(`/meteo/history${qs({ days })}`),
  // [US-075/US-076] Météo du jour + prévision 5 jours sur la localisation du
  // potager actif — `{ localisation_manquante: true }` si non renseignée (CA4).
  meteo: () => get('/meteo'),
  activite:     (annee, dateRef, potagerId) => get(`/stats/activite${qs({ annee, ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-368 / CA2, CA8] La vue Saison lit les routes d'US-367 et ne déduit aucun chiffre : les années qui
  // ont des gestes (sélecteur d'année), puis la synthèse et les cultures d'une année.
  saisons:      (dateRef, potagerId) => get(`/saisons${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-369] La carte bilan d'une culture de saison : chiffres, étapes, gestes et rattachements.
  cultureDeSaison: (annee, id, dateRef, potagerId) => get(`/saisons/${annee}/cultures/${encodeURIComponent(id)}${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-371 / CA3] La saison, le statut et le nombre de récoltes d'une culture (bouton « Voir le bilan »).
  accesAuBilan: (id, dateRef, potagerId) => get(`/saisons/cultures/${encodeURIComponent(id)}${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-374] La clôture de saison : la revue, ses trois gestes, et la date d'une fin.
  revueDeCloture:  (dateRef, potagerId) => get(`/saisons/cloture${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  cloreCultures:   (cultures, dateRef, potagerId) => post(`/saisons/cloture${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`, { cultures }),
  encoreEnPlace:   (id, dateRef, potagerId) => postSansCorps(`/saisons/cloture/ecarter${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`, { id }),
  annulerEncoreEnPlace: (id, potagerId) => postSansCorps(`/saisons/cloture/reproposer${qs({ ...(potagerId && { potager_id: potagerId }) })}`, { id }),
  cloturePropose:  (potagerId) => postSansCorps(`/saisons/cloture/proposee${qs({ ...(potagerId && { potager_id: potagerId }) })}`),
  corrigerDateDeFin: (evenementId, date, potagerId) => patch(`/evenements/${evenementId}/date-fin${qs({ ...(potagerId && { potager_id: potagerId }) })}`, { date }),
  saison:       (annee, dateRef, potagerId) => get(`/saisons/${annee}${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  rendement:    (annee, dateRef, potagerId) => get(`/stats/rendement${qs({ annee, ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-065/US-061] Pépinière lot de semis par lot de semis — lecture distincte de
  // `/godets`, qui reste agrégée par culture + variété pour Stocks, Stats et le bot.
  // [US-083 / CA7] potagerId optionnel : consulte un potager archivé (non-actif)
  // [US-209 / CA9, CA11] Un lot par son numéro court, dans le potager consulté (404 si inconnu).
  pepiniereLot: (numero, potagerId, dateRef) => get(`/pepiniere/lots/${numero}${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-362] Clôture confirmée sur la carte d'un lot dormant, et « Annuler » d'un geste de ce lot.
  cloturerLot: (numero, potagerId, dateRef) => post(`/pepiniere/lots/${numero}/cloture${qs({ ...(dateRef && { date_geste: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  annulerGesteLot: (numero, evenementId, potagerId) => del(`/pepiniere/lots/${numero}/gestes/${evenementId}${qs({ ...(potagerId && { potager_id: potagerId }) })}`),
  pepiniereLots: (dateRef, potagerId) => get(`/pepiniere/lots${qs({ ...(dateRef && { date_ref: dateRef }), ...(potagerId && { potager_id: potagerId }) })}`),
  // [US-061 CA10] `semisId` / `sansSemisRattache` ciblent le lot ouvert ; sans eux
  // l'endpoint conserve son comportement agrégé (culture + variété).
  godetsDetail: (culture, variete, { semisId, sansSemisRattache } = {}) => {
    const params = new URLSearchParams({ culture })
    if (variete) params.append('variete', variete)
    if (semisId != null) params.append('semis_id', semisId)
    if (sansSemisRattache) params.append('sans_semis_rattache', 'true')
    return get(`/godets/detail?${params}`)
  },
  // [US-039] parcelleId seul (carte parcelle) | parcelleId+culture+variete (ligne culture) | culture seule (Stocks)
  observations: ({ parcelleId, culture, variete } = {}) => {
    const params = {}
    if (parcelleId != null) params.parcelle_id = parcelleId
    if (culture) params.culture = culture
    if (variete) params.variete = variete
    return get(`/observations${qs(params)}`)
  },
  // [US-055] Identité du compte connecté + état de la liaison Telegram (menu Compte)
  moi: () => get('/auth/me'),
  // [US-265] « Mon compagnon » : le carnet du compagnon (faits, niveau, objectifs de saison).
  carnet:            () => get('/compagnon/carnet'),
  modifierFaitCarnet: (id, texte) => patch(`/compagnon/carnet/faits/${id}`, { texte }),
  oublierFaitCarnet:  (id) => del(`/compagnon/carnet/faits/${id}`),
  toutOublierCarnet:  () => del('/compagnon/carnet'),
  reglerNiveauCarnet: (niveau) => put('/compagnon/carnet/niveau', { niveau }),
  reglerObjectifsCarnet: (objectifs) => put('/compagnon/carnet/objectifs', { objectifs }),
  // [US-301] Voix du compagnon (US-300) : réglages, catalogue des voix françaises, extrait MP3.
  preferencesVoix:           () => get('/compagnon/voix/preferences'),
  enregistrerPreferencesVoix: (reglages) => put('/compagnon/voix/preferences', reglages),
  catalogueVoix:             () => get('/compagnon/voix/catalogue'),
  extraitVoix:               (voixId) => getUrlAudio(`/compagnon/voix/catalogue/${encodeURIComponent(voixId)}/extrait`),
  // [US-304] Lecture : le MP3 du résumé parlé d'un échange, dans la voix du jardinier.
  lectureVoix: (echangeId) => postUrlAudio(`/compagnon/voix/lecture/${encodeURIComponent(echangeId)}`),
  // [US-302] Dictée : le fichier enregistré → { texte }, ensuite envoyé par `messageCompagnon`.
  transcrireDictee: (audio, nomFichier, dureeS) => {
    const formulaire = new FormData()
    formulaire.append('audio', audio, nomFichier)
    if (Number.isFinite(dureeS)) formulaire.append('duree_s', String(Math.round(dureeS * 10) / 10))
    return postFormulaire('/compagnon/voix/transcrire', formulaire)
  },

  // [US-270, US-271] Le compagnon dans la PWA : la même parole que dans Telegram. `mode` : 'normal'
  // (agent, gestes, commandes), 'support' (la documentation de l'application, rien n'est écrit) ou
  // 'analyse' [US-273] (le bouton « Approfondir » : une synthèse en lecture seule, avec ses sources).
  // Un geste compris revient en CARTE, qui se confirme ici ; une commande se confirme dans Telegram.
  // [US-307] `echangeRef` : l'échange ouvert par la dictée de cette phrase, pour que la dictée et la
  // réponse partagent leurs lignes de consommation (omis pour une phrase tapée).
  // [US-323 / C4] `contexte` : ce que le jardinier a sous les yeux, en identifiants (parcelle_id,
  // culture, variete, rang) — absent pour tout le potager.
  // [US-324 / CA2] `raccourci` : une pastille de « Noter », traduite en geste par le serveur.
  // [US-328 / CA4] `placement` : une carte « À placer » posée sur un rang libre (le rang est dans
  // `contexte`) ; le serveur en fait une carte de plantation, sans modèle, à confirmer.
  // [US-332, US-333] `plan` : une demande née du plan (créer une forme posée, rendre inactive ou supprimer).
  messageCompagnon:      (texte, mode = 'normal', contexte, raccourci, placement, plan, echangeRef) => post('/compagnon/messages', {
    texte, mode, ...(contexte && { contexte }), ...(raccourci && { raccourci }), ...(placement && { placement }),
    ...(plan && { plan }), ...(echangeRef && { echange_ref: echangeRef }),
  }),
  // [US-333 / CA3] « Enregistrer » de l'éditeur du plan : tout en un seul appel, ou rien.
  enregistrerPlan:       (corps) => post('/plan/edition', corps),
  // [US-320 / E7, US-324 / CA2] « Pas encore » : l'étape n'est pas écrite, son rappel est repoussé de 3 jours.
  pasEncoreEtape:        (serieId, etape) => post('/plan/etapes/pas-encore', { serie_id: serieId, etape }),
  // [US-364 / CA3] `choix` : le numéro de la culture touchée quand la carte demande « Quels … ? ».
  confirmerProposition:  (id, choix) => post(`/compagnon/propositions/${id}/confirmer`, choix != null ? { choix } : undefined),
  abandonnerProposition: (id) => post(`/compagnon/propositions/${id}/abandonner`),
  historiqueCompagnon:   () => get('/compagnon/historique'),
  // [US-272 / CA5] L'état réel des cartes et les messages spontanés, relus à intervalle court.
  etatCompagnon:         () => get('/compagnon/etat'),
  // [US-097] 👍 / 👎 sur une réponse de savoir ou de raisonnement.
  retourReponse:         (routageLogId, avis) => post(`/routage/${routageLogId}/retour`, { avis }),

  // [US-224 / CA1] Dépose un geste dans la FILE d'attente. N'écrit AUCUN
  // événement : rend l'identifiant du geste, son échéance (trois jours), le
  // lien profond, la phrase équivalente à dicter, le compte de la file et de
  // quoi dire si un geste identique y attend déjà (CA4) ou si le compagnon
  // n'est pas encore activé (CA21). Un seul appelant, `components/BoutonGeste.jsx`.
  preparerGeste: (corps) => post('/gestes/intentions', corps),
  // [US-224 / CA22, CA23] La file : ce qui attend d'être confirmé, et ce qui
  // vient d'en sortir (dont ce qui a été VIDÉ — le CA18 ne peut pas compter sur
  // la seule notification Telegram). Lue à l'ouverture et au retour d'onglet,
  // JAMAIS en interrogation périodique.
  lireFileGestes: () => get('/gestes/file'),
  // [US-224 / CA23] Retire un geste de la file depuis l'application. On ne peut
  // pas l'y confirmer : la confirmation reste au compagnon (arbitrage A16).
  retirerGesteDeLaFile: (id) => del(`/gestes/file/${id}`),
  // [US-224 / CA18] Acquitte ce qui a été vidé — l'information a été vue.
  acquitterGestesSortis: () => del('/gestes/file/sortis'),
  // [US-045] Génère un code de liaison Telegram (TTL 10 min) pour le compte connecté
  genererCodeLiaisonTelegram: () => post('/auth/lien/generer-code'),
  // [US-050 / CA1] Dissocie le chat Telegram lié au compte — identité seule, sans corps de requête
  delierTelegram: () => post('/auth/lien/delier'),
  // [US-046] Potagers du compte connecté — liste vide = CA5 (aucun potager), pas une erreur
  // [US-083 / CA6] `etat` optionnel : 'tous' inclut les potagers archivés (défaut serveur : 'actif' seul)
  potagers: (etat) => get(`/potagers${etat ? qs({ etat }) : ''}`),
  // [US-082 / CA2, CA7] Détail d'un potager pour l'écran Paramètres — réservé à ses membres
  potager: (potagerId) => get(`/potagers/${potagerId}`),
  activerPotager: (potagerId) => post(`/potagers/${potagerId}/activer`),
  // [US-083 / CA1] Archiver/désarchiver un potager — owner uniquement
  archiverPotager: (potagerId) => post(`/potagers/${potagerId}/archiver`),
  desarchiverPotager: (potagerId) => post(`/potagers/${potagerId}/desarchiver`),
  // [US-084 / CA3] Décompte réel de ce que la suppression fera perdre — owner uniquement
  impactSuppressionPotager: (potagerId) => get(`/potagers/${potagerId}/impact-suppression`),
  // [US-084 / CA1, CA4] Suppression d'un potager archivé, confirmée par mot de passe
  supprimerPotager: (potagerId, motDePasse) => del(`/potagers/${potagerId}`, { mot_de_passe: motDePasse }),
  // [US-084 / CA6] Corbeille : potagers supprimés encore restaurables (délai de grâce)
  corbeillePotagers: () => get('/potagers/corbeille'),
  restaurerPotager: (potagerId) => post(`/potagers/${potagerId}/restaurer`),
  // [US-048] Création de potager, invitations et gestion des membres (owner)
  // [US-074 / CA3] `ville` optionnelle, choisie via VilleSearch (géocodage Open-Meteo)
  // [US-081 / CA3, CA4] `activer` pilote la bascule sur le potager créé — omis,
  // le serveur bascule (comportement d'origine, dont dépend l'onboarding US-058).
  creerPotager: (nom, ville, latitude, longitude, activer = true, altitude = null) =>
    post('/potagers', { nom, ville, latitude, longitude, activer, altitude }),
  // [US-074 / CA4, CA5] Modification (nom/ville/localisation) d'un potager déjà créé — owner uniquement
  modifierPotager: (potagerId, { nom, ville, latitude, longitude, altitude } = {}) =>
    patch(`/potagers/${potagerId}`, { nom, ville, latitude, longitude, altitude }),
  creerInvitation: (potagerId, rolePropose, emailInvite) =>
    post(`/potagers/${potagerId}/invitations`, { role_propose: rolePropose, email_invite: emailInvite }),
  // [US-058] Première parcelle créée depuis l'assistant d'onboarding — rattachée
  // au potager actif de l'appelant (le potager tout juste créé, cf. creerPotager).
  creerParcelle: ({ nom, exposition, superficieM2, estPepiniere, typeSol } = {}) =>
    post('/parcelles', {
      nom, exposition, superficie_m2: superficieM2, est_pepiniere: estPepiniere, type_sol: typeSol,
    }),
  // [US-230 / E4] Le second chemin d'écriture des caractéristiques d'une
  // parcelle — un SEUL appel porte tous les champs modifiés, et eux seuls :
  // `champs` est construit par `lib/planParcelles.js#chargeUtile`, qui n'y met
  // que ce que le jardinier a touché. Rien n'est écrit champ par champ.
  modifierParcelle: (parcelleId, champs) => patch(`/parcelles/${parcelleId}`, champs),
  accepterInvitation: (code) => post(`/invitations/${code}/accepter`),
  listerMembres: (potagerId) => get(`/potagers/${potagerId}/membres`),
  retirerMembre: (potagerId, membreUserId) => del(`/potagers/${potagerId}/membres/${membreUserId}`),
  // [US-085 / CA1] Changer le rôle d'un membre ('owner' | 'editor' | 'lecteur') — owner uniquement
  modifierRoleMembre: (potagerId, membreUserId, role) =>
    patch(`/potagers/${potagerId}/membres/${membreUserId}`, { role }),
  // [US-086 / CA1] Se retirer soi-même d'un potager — tout membre, sauf le dernier owner (409)
  quitterPotager: (potagerId) => post(`/potagers/${potagerId}/quitter`),
}

// [US-044] Endpoints d'authentification — pas de token requis pour register/login,
// pas de logique de refresh automatique (ce sont eux qui produisent les tokens).
export const authApi = {
  // [US-056 / CA3] `nom` optionnel côté API (colonne User.nom déjà existante)
  async register(email, mot_de_passe, nom) {
    const res = await fetch(`${BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, mot_de_passe, nom }),
    })
    const body = await res.json().catch(() => ({}))
    if (!res.ok) throw new Error(body.detail || `Erreur inscription (${res.status})`)
    return body
  },

  async login(email, mot_de_passe) {
    const res = await fetch(`${BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, mot_de_passe }),
    })
    const body = await res.json().catch(() => ({}))
    if (!res.ok) {
      // [CA11] body.detail est un objet {code, message} pour EMAIL_NOT_VERIFIED,
      // une simple chaîne pour les autres erreurs (identifiants incorrects...).
      const detail = body.detail
      const message = typeof detail === 'string' ? detail : detail?.message
      const err = new Error(message || `Erreur connexion (${res.status})`)
      if (typeof detail === 'object' && detail?.code) err.code = detail.code
      throw err
    }
    setTokens(body)
    return body
  },

  logout() {
    clearTokens()
  },

  hasSession() {
    return Boolean(getAccessToken())
  },

  // [US-090 / CA4] Connecteurs de fédération réellement configurés côté API.
  // Un échec réseau est traité comme « aucun connecteur » : l'écran de
  // connexion par e-mail reste pleinement fonctionnel, sans bouton en erreur.
  async oauthProviders() {
    try {
      const res = await fetch(`${BASE}/auth/oauth/providers`)
      if (!res.ok) return {}
      return await res.json()
    } catch {
      return {}
    }
  },

  // [US-090 / CA5] Le flux OAuth est une suite de redirections HTTP : on quitte
  // la PWA par une navigation pleine page, jamais par fetch (la réponse de
  // Google n'est pas exploitable en CORS, et le cookie d'état doit suivre).
  googleStartUrl() {
    return `${BASE}/auth/oauth/google/start`
  },

  // [CA10] Valide le token reçu par e-mail — pas de token requis (utilisateur pas encore connecté)
  async verifyEmail(token) {
    const res = await fetch(`${BASE}/auth/verify-email${qs({ token })}`)
    const body = await res.json().catch(() => ({}))
    if (!res.ok) {
      const detail = body.detail
      throw new Error((typeof detail === 'string' ? detail : detail?.message) || `Erreur de vérification (${res.status})`)
    }
    return body
  },

  // [CA12] Réponse toujours générique (anti-énumération) — jamais d'erreur à afficher
  async resendVerification(email) {
    const res = await fetch(`${BASE}/auth/resend-verification`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
    })
    return res.json().catch(() => ({}))
  },

  // [US-057 / CA1] Réponse toujours générique (anti-énumération) — jamais d'erreur à afficher
  async motDePasseOublie(email) {
    const res = await fetch(`${BASE}/auth/mot-de-passe-oublie`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
    })
    return res.json().catch(() => ({}))
  },

  // [US-057 / CA3, CA4] token issu du lien reçu par e-mail — pas de session requise
  async reinitialiserMotDePasse(token, nouveau_mot_de_passe) {
    const res = await fetch(`${BASE}/auth/reinitialiser-mot-de-passe`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token, nouveau_mot_de_passe }),
    })
    const body = await res.json().catch(() => ({}))
    if (!res.ok) {
      const detail = body.detail
      throw new Error((typeof detail === 'string' ? detail : detail?.message) || `Erreur de réinitialisation (${res.status})`)
    }
    return body
  },
}

// [US-290] Connecter un assistant IA (Claude, ChatGPT, Le Chat) : la page de
// consentement lit la demande signée par l'API, puis rend la réponse du jardinier.
// L'API répond l'URL de retour vers l'assistant, que la page ouvre en pleine page.
export const connecteurApi = {
  demande: (jeton) => get(`/oauth/demande${qs({ demande: jeton })}`),
  consentir: ({ demande, accepte, ecriture = false, potagerIds = [] }) =>
    post('/oauth/consentement', { demande, accepte, ecriture, potager_ids: potagerIds }),
  // [US-294] L'écran « Assistants connectés » : liste, activité, révocation, jeton personnel.
  connexions: () => get('/mcp/connexions'),
  activite: (id) => get(`/mcp/connexions/${id}/activite`),
  revoquer: (id) => del(`/mcp/connexions/${id}`),
  creerJeton: ({ libelle, ecriture = false, potagerIds, dureeJours }) =>
    post('/mcp/jetons-personnels', {
      libelle, ecriture, potager_ids: potagerIds, ...(dureeJours ? { duree_jours: dureeJours } : {}),
    }),
  // [US-294 / CA6] Le propriétaire interdit (ou rouvre) les assistants externes pour un potager.
  interdireAssistants: (potagerId, interdit) =>
    patch(`/potagers/${potagerId}/assistants-externes`, { interdit }),
}
