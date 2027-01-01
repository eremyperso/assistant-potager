import { useState } from 'react'
import { BarChart3, Table2 } from 'lucide-react'
import Carte from './Carte.jsx'
import Graphique from './Graphique.jsx'
import { entier } from '../lib/format.js'

/** Les en-têtes et les lignes du tableau équivalent : une ligne par pas, une colonne par série. */
function valeurs(modele, formatValeur) {
  const plusieurs = modele.series.length > 1
  return {
    entetes: ['Période', ...modele.series.map((s) => s.libelle), ...(plusieurs ? ['Total'] : [])],
    lignes: modele.points.map((p, i) => [
      p.libelle, ...modele.series.map((s) => formatValeur(s.valeurs[i])), ...(plusieurs ? [formatValeur(modele.total[i])] : []),
    ]),
  }
}

/** L'équivalent en tableau du graphique, atteignable au clavier. */
function TableGraphique({ entetes, lignes }) {
  return (
    <div className="max-h-96 overflow-auto rounded-lg border border-border-soft" tabIndex={0} role="region" aria-label="Valeurs du graphique">
      <table className="w-full text-[13px] tabular-nums">
        <thead className="sticky top-0 bg-card-alt text-[11.5px] text-txt2">
          <tr>{entetes.map((e, i) => <th key={e} scope="col" className={`px-2 py-1.5 font-bold ${i ? 'text-right' : 'text-left'}`}>{e}</th>)}</tr>
        </thead>
        <tbody>
          {lignes.map((l, n) => (
            <tr key={n} className="border-t border-border-soft">
              {l.map((c, i) => (i === 0
                ? <th key={i} scope="row" className="px-2 py-1.5 text-left font-semibold text-txt">{c}</th>
                : <td key={i} className="px-2 py-1.5 text-right">{c}</td>))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/**
 * La carte de graphique de toutes les vues : même en-tête, même bascule « Voir en tableau », même état vide
 * [US-312 à US-315]. `tableau` (`{ entetes, lignes }`) remplace l'équivalent par défaut quand la vue a une
 * colonne de plus (la part servie par le cache, en Consommation).
 */
export default function CarteGraphique({
  titre, sousTitre, actions = null, modele, tableau = null, titreAccessible, formatValeur = entier, formatAxe, reperes = [],
  vide = false, titreVide = 'Aucun appel sur la période', messageVide = 'Le graphique se remplira au premier appel.',
}) {
  const [enTableau, setEnTableau] = useState(false)
  const bascule = (
    <button type="button" aria-pressed={enTableau} onClick={() => setEnTableau((v) => !v)}
      className="flex min-h-[34px] items-center gap-1.5 rounded-[10px] border border-border bg-card px-2.5 text-[12.5px] font-semibold text-txt hover:bg-card-alt">
      {enTableau ? <BarChart3 size={15} aria-hidden="true" /> : <Table2 size={15} aria-hidden="true" />}
      {enTableau ? 'Voir le graphique' : 'Voir en tableau'}
    </button>
  )
  return (
    <Carte titre={titre} sousTitre={sousTitre} actions={vide ? null : <>{actions}{bascule}</>}>
      {vide ? (
        <div className="flex min-h-[190px] flex-col items-center justify-center gap-1.5 px-3 py-[22px] text-center text-[13px] text-txt2">
          <span className="grid h-11 w-11 place-items-center rounded-xl bg-card-alt text-txt3"><BarChart3 size={22} aria-hidden="true" /></span>
          <b className="text-sm text-txt">{titreVide}</b>
          <span>{messageVide}</span>
        </div>
      ) : enTableau ? (
        <TableGraphique {...(tableau || valeurs(modele, formatValeur))} />
      ) : (
        <Graphique modele={modele} titre={titreAccessible || titre} formatValeur={formatValeur} formatAxe={formatAxe} reperes={reperes} />
      )}
    </Carte>
  )
}
