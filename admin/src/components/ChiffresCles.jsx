import ChiffreCle from './ChiffreCle.jsx'

// Le nombre de colonnes suit le nombre de chiffres : jamais une case seule en bout de rangée.
const GRILLE = {
  4: 'grid grid-cols-2 gap-2 nav:grid-cols-4',
  5: 'grid grid-cols-2 gap-2 tab:grid-cols-6 nav:grid-cols-5',
}
const CASE = {
  4: '',
  5: 'last:col-span-2 tab:col-span-2 tab:[&:nth-child(n+4)]:col-span-3 nav:!col-span-1',
}

/**
 * La rangée de chiffres clés des vues d'analyse, quatre ou cinq. Les définitions vont dans
 * `RappelPerimetre` (« Comment lire »), pas ici. `chiffres` : `[{ id, libelle, texte, ecart?, note?, vide? }]`.
 */
export default function ChiffresCles({ chiffres, periodePrecedente = '' }) {
  return (
    <section aria-label="Chiffres clés">
      <ul className={GRILLE[chiffres.length] || GRILLE[4]}>
        {chiffres.map((c) => (
          <li key={c.id} className={`[&>div]:h-full ${CASE[chiffres.length] || ''}`}>
            <ChiffreCle libelle={c.libelle} texte={c.texte} ecart={c.ecart} note={c.note} vide={c.vide} periodePrecedente={periodePrecedente} />
          </li>
        ))}
      </ul>
    </section>
  )
}
