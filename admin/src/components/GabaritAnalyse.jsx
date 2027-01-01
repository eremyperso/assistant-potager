import RappelPerimetre from './RappelPerimetre.jsx'

/** Les groupes d'une vue sont plus écartés (20 px) que les cartes d'un même groupe (12 à 14 px). */
function Groupe({ children }) {
  return <div className="flex flex-col gap-3 empty:hidden tab:gap-3.5">{children}</div>
}

/**
 * Le gabarit unique des vues d'analyse (Consommation, Coût, Fiabilité, Dérives, Potagers). On lit toujours
 * dans le même ordre : le périmètre, ce qui fausse la lecture (`alerte`), les chiffres clés, le graphique,
 * les tableaux, puis le détail. Une vue remplit des emplacements, elle ne choisit pas leur ordre ; un
 * emplacement vide ne laisse pas de trou. `lecture` (`{ mention, action, notes }`) remplit la seule ligne de texte
 * au-dessus des chiffres. Une période sans appel ne montre que ses chiffres et le graphique vide : le message n'est
 * dit qu'une fois, la vue ne remplit pas `tableaux`.
 */
export default function GabaritAnalyse({ filtres, surFiltres, lecture = {}, alerte = null, chiffres = null, graphique = null, tableaux = null, detail = null }) {
  return (
    <div className="flex flex-col gap-5">
      <Groupe><RappelPerimetre filtres={filtres} surChangement={surFiltres} {...lecture} />{alerte}</Groupe>
      <Groupe>{chiffres}</Groupe>
      <Groupe>{graphique}</Groupe>
      <Groupe>{tableaux}</Groupe>
      <Groupe>{detail}</Groupe>
    </div>
  )
}

/**
 * Deux cartes courtes côte à côte, seulement quand chacune garde la place de son contenu (container query,
 * 1024 px) ; l'une sous l'autre sinon. Réservé aux graphiques et aux tableaux de quatre colonnes au plus :
 * un tableau plus large prend toute la largeur, sinon ses lignes ne se comparent plus.
 */
export function Paire({ large = false, children }) {
  return (
    <div className="@container">
      <div className={`grid gap-3 tab:gap-3.5 @5xl:items-start ${large ? '@5xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]' : '@5xl:grid-cols-2'}`}>{children}</div>
    </div>
  )
}
