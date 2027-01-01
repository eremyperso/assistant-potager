import Carte from './Carte.jsx'

/** Une barre de part (6 px), comme dans le tableau de ventilation de la maquette d'US-318. */
function BarrePart({ part }) {
  const pc = Math.max(0, Math.min(100, (part || 0) * 100))
  return (
    <i aria-hidden="true" className="relative block h-1.5 w-full overflow-hidden rounded-[3px] bg-card-alt">
      <b className="absolute inset-y-0 left-0 rounded-[3px] bg-[color:var(--serie-1)]" style={{ width: `${pc}%` }} />
    </i>
  )
}

// Le tableau apparaît dès que la carte a la place de ses colonnes (container query) : plus il en a, plus tard.
// Seuils réglés sur la largeur réelle des contenus, en-têtes sur deux lignes au besoin : dès 900 px d'écran,
// un tableau en pleine largeur est toujours un tableau. Classes écrites en entier pour que Tailwind les voie.
const TABLEAU = {
  court: { table: 'hidden @md:table', cartes: '@md:hidden' },
  moyen: { table: 'hidden @xl:table', cartes: '@xl:hidden' },
  large: { table: 'hidden @3xl:table', cartes: '@3xl:hidden' },
}
const gabarit = (nbColonnes) => (nbColonnes <= 4 ? TABLEAU.court : nbColonnes <= 6 ? TABLEAU.moyen : TABLEAU.large)

const BADGE = 'ml-1.5 inline-flex whitespace-nowrap rounded-full px-2 py-px align-middle text-[11px] font-bold'
const ELEVE = <span className={`${BADGE} bg-amber-soft text-txt`}>usage élevé</span>

/** Le nom d'une ligne ; il ouvre sa fiche quand elle en a une. */
function Titre({ ligne }) {
  if (ligne.mono) return <code className="font-mono text-[12.5px] text-txt">{ligne.titre}</code>
  if (!ligne.surOuvrir) return <span className="font-semibold text-txt">{ligne.titre}</span>
  return (
    <button type="button" data-ligne={ligne.cle} onClick={() => ligne.surOuvrir(ligne)} aria-label={`Ouvrir la fiche : ${ligne.titre}`}
      className="-my-1 min-h-[28px] text-left font-bold text-brand-text underline decoration-1 underline-offset-2 hover:decoration-2 [overflow-wrap:anywhere]">
      {ligne.titre}
    </button>
  )
}

/** Une valeur ; un effectif trop petit porte un astérisque, expliqué une fois sous le tableau. */
function Valeur({ ligne, colonne }) {
  const texte = ligne.cellules[colonne.id]
  if (!(ligne.faible && colonne.effectif)) return texte
  return <span className="relative">{texte}<span aria-hidden="true" className="absolute left-full top-0 pl-px font-bold">*</span><span className="sr-only"> (échantillon faible)</span></span>
}

/**
 * Le tableau de données de toutes les vues [US-312 à US-319], d'après la maquette d'US-318. Un tableau
 * quand la carte a la place (container query), une liste de cartes sinon : jamais de défilement
 * horizontal à 360 px.
 *
 * - `colonnes` : `[{ id, libelle, mono?, texte?, insecable?, effectif? }]`, dans l'ordre ; la première colonne est `premiereColonne`.
 *   `texte` : une colonne de mots ou de dates, alignée à gauche ; les nombres restent à droite. `insecable` : une date, jamais coupée.
 *   `effectif` : le nombre d'appels ou d'échanges de la ligne, celui que `faible` marque d'un astérisque.
 * - `lignes` : `[{ cle, titre, mono?, cellules: { [id]: texte }, faible?, note?, part? }]`.
 *   `faible` : échantillon faible, dit par `noteFaible` sous le tableau ; `surOuvrir` fait du titre un lien ;
 *   `part` (0-1) ajoute la barre de part à la dernière colonne ou à
 *   celle qui porte l'id `part` ; `note` est une précision sous la ligne.
 * - `total` : `{ [id]: texte }`, la ligne de total ; `actions` : des commandes dans l'en-tête (tri, choix) ; `pied` : une commande sous le tableau.
 * - `grouper` : un titre identique à celui de la ligne du dessus n'est pas réécrit (il reste lu par un lecteur d'écran).
 */
export default function TableauDonnees({ titre, sousTitre, actions = null, premiereColonne, colonnes, lignes, total = null, libelleTotal = 'Total', messageVide = 'Rien à afficher sur la période.', noteFaible = '', grouper = false, pied = null }) {
  if (!lignes.length) {
    return <Carte titre={titre} actions={actions}><p className="text-[13px] text-txt2">{messageVide}</p>{pied}</Carte>
  }
  const repete = (i) => grouper && i > 0 && lignes[i].titre === lignes[i - 1].titre
  const cote = (c) => (c.texte ? 'text-left' : 'text-right')
  const th = 'border-b border-border px-2 py-1.5 align-bottom text-[11.5px] font-bold leading-tight text-txt2'
  const td = 'border-b border-border-soft p-2 align-top'
  const classes = gabarit(colonnes.length + 1)
  return (
    <Carte titre={titre} sousTitre={sousTitre} actions={actions}>
      <table className={`${classes.table} w-full border-collapse text-[13px] tabular-nums`}>
        <thead>
          <tr>
            <th scope="col" className={`${th} text-left`}>{premiereColonne}</th>
            {colonnes.map((c) => <th key={c.id} scope="col" className={`${th} ${cote(c)}`}>{c.libelle}</th>)}
          </tr>
        </thead>
        <tbody>
          {lignes.map((l, i) => (
            <tr key={l.cle} className={`hover:bg-card-alt ${total ? '' : '[&:last-child>*]:border-b-0'}`}>
              <th scope="row" className={`${td} min-w-[8.5rem] text-left font-normal [overflow-wrap:anywhere]`}>
                {repete(i) ? <span className="sr-only">{l.titre}</span> : <Titre ligne={l} />}
                {l.usageEleve ? ELEVE : null}
                {l.note && !l.usageEleve ? <span className="block text-[11.5px] text-txt2">{l.note}</span> : null}
              </th>
              {colonnes.map((c) => (
                <td key={c.id} className={`${td} ${cote(c)} ${c.texte && !c.insecable ? '' : 'whitespace-nowrap'}`}>
                  {c.mono ? <code className="font-mono text-[12.5px]">{l.cellules[c.id]}</code> : <Valeur ligne={l} colonne={c} />}
                  {c.id === 'part' && l.part !== undefined ? <span className="ml-auto mt-1 block w-[52px]"><BarrePart part={l.part} /></span> : null}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
        {total ? (
          <tfoot>
            <tr className="font-bold text-txt">
              <th scope="row" className="p-2 text-left">{libelleTotal}</th>
              {colonnes.map((c) => <td key={c.id} className={`p-2 ${cote(c)}`}>{total[c.id] ?? ''}</td>)}
            </tr>
          </tfoot>
        ) : null}
      </table>

      <ul className={`${classes.cartes} flex flex-col tabular-nums`}>
        {lignes.map((l) => (
          <li key={l.cle} className="border-t border-border-soft px-0.5 py-2.5 first:border-t-0">
            <div className="flex items-baseline justify-between gap-2.5">
              <span className="min-w-0 text-[13px] [overflow-wrap:anywhere]"><Titre ligne={l} /></span>
              {l.usageEleve ? ELEVE : null}
            </div>
            {l.part !== undefined ? <div className="mt-1.5"><BarrePart part={l.part} /></div> : null}
            <Valeurs colonnes={colonnes} ligne={l} />
            {l.note && !l.usageEleve ? <p className="mt-1 text-[11.5px] text-txt2">{l.note}</p> : null}
          </li>
        ))}
        {total ? (
          <li className="border-t border-border px-0.5 py-2.5">
            <b className="text-[13px] text-txt">{libelleTotal}</b>
            <Valeurs colonnes={colonnes.filter((c) => total[c.id])} ligne={{ cellules: total }} />
          </li>
        ) : null}
      </ul>
      {noteFaible && lignes.some((l) => l.faible) ? <p className="mt-2 text-xs text-txt2">* {noteFaible}</p> : null}
      {pied}
    </Carte>
  )
}

function Valeurs({ colonnes, ligne }) {
  return (
    <dl className="mt-1.5 grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-txt2">
      {colonnes.map((c) => (
        <div key={c.id} className="flex items-baseline justify-between gap-2">
          <dt>{c.libelle}</dt>
          <dd className={`text-right font-semibold text-txt ${c.insecable ? 'whitespace-nowrap' : ''}`}>{c.mono ? <code className="font-mono">{ligne.cellules[c.id]}</code> : <Valeur ligne={ligne} colonne={c} />}</dd>
        </div>
      ))}
    </dl>
  )
}
