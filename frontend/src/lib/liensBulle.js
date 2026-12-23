// [US-378 / CA1-CA3] La place de chaque lien dans la réponse. Le serveur dit la ligne qu'un lien suit (`sous`) :
// il se pose après le bloc qui la contient ; `ligne` : la ligne elle-même est le lien. Sans `sous` (autres
// réponses, anciennes) ou ligne introuvable, le lien reste en bas.

/** `{ morceaux, restes }` : les morceaux de la bulle dans l'ordre ({type, texte, lien}), et les liens du bas. */
export function placerLiens(texte, liens) {
  const lignes = String(texte ?? '').split('\n')
  const lignesLiees = new Map()
  const apres = new Map()
  const restes = []
  for (const lien of liens ?? []) {
    const i = lien.sous ? lignes.findIndex((l, k) => l === lien.sous && !(lien.ligne && lignesLiees.has(k))) : -1
    if (i < 0) {
      if (!lien.ligne) restes.push(lien)
    } else if (lien.ligne) {
      lignesLiees.set(i, lien)
    } else {
      let fin = i
      while (fin + 1 < lignes.length && lignes[fin + 1] !== '') fin += 1
      apres.set(fin, [...(apres.get(fin) ?? []), lien])
    }
  }

  const morceaux = []
  let tampon = []
  const vider = () => {
    const bloc = tampon.join('\n').replace(/^\n+|\n+$/g, '')
    if (bloc) morceaux.push({ type: 'texte', texte: bloc })
    tampon = []
  }
  lignes.forEach((ligne, i) => {
    if (lignesLiees.has(i)) {
      vider()
      morceaux.push({ type: 'ligne', texte: ligne, lien: lignesLiees.get(i) })
    } else {
      tampon.push(ligne)
    }
    for (const lien of apres.get(i) ?? []) {
      vider()
      morceaux.push({ type: 'lien', lien })
    }
  })
  vider()
  return { morceaux, restes }
}
