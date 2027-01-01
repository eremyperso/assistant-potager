// Les mots de Pilotage : une notion, un seul mot, dans toutes les vues. Les identifiants techniques que l'on
// retrouve dans les journaux et les alertes (types d'appel, modèles) restent affichés tels quels, et sont
// expliqués une fois sous « Comment lire ».

const LIBELLES_ISSUE = { ok: 'Succès', quota: 'Quota', erreur: 'Erreur', delai: 'Délai dépassé', voix_inconnue: 'Voix refusée' }
/** L'issue d'un appel ; une valeur inconnue de l'écran s'affiche telle quelle [US-314 / CA2]. */
export const libelleIssue = (issue) => LIBELLES_ISSUE[issue] || String(issue)

export const NOTE_MEDIANE_P95 = 'Médiane : la moitié des valeurs est en dessous. P95 : 95 % des valeurs sont en dessous, seuls les cas extrêmes le dépassent.'

export const NOTE_TYPES = "Types d'appel : agent (le compagnon comprend une demande et choisit ses outils), parsing (geste dicté mis en forme), "
  + "classification (tri de l'intention d'un message), question (réponse à une question), "
  + 'analyse (analyse approfondie), compagnon_signal (message spontané), oral (résumé parlé '
  + "d'une réponse), lecture (lecture d'un message, fiche des gestes), "
  + 'dictee (parole vers texte), voix (texte vers parole).'

/** À quoi se comparent les écarts des chiffres clés. */
export const mentionComparaison = (periode) => `Écarts par rapport au ${periode}`
