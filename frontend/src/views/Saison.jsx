// [US-368] La vue Saison — la saison d'un coup d'œil. Elle remplace l'écran Stocks (D6) : « Ma saison », le
// sélecteur d'année, « Au 13 décembre » (règle des temps), un cadre des kilos avec « Comparer les saisons »,
// puis les statuts en kanban (À clore, En cours, Vivaces, Terminées), comme Pépinière › Parcours et Lots.
//
// Maquette « Saison - Bilan EPIC 22 » (Claude Design) : un seul cadre des kilos à la place des trois chiffres ;
// une colonne à la fois avec des points sur mobile, deux par page sur tablette, toutes côte à côte sur ordinateur ;
// trois groupements à icône (carotte, épingle, arbre). La vue lit uniquement `GET /saisons` et
// `GET /saisons/{annee}` (US-367) : elle range et écrit, elle ne déduit aucun chiffre (CA8).
//
// Une carte ouvre la carte bilan de sa culture (US-369) ; tant qu'elle n'existe pas, elle ouvre la fiche
// commune de la culture, au même endroit (le panneau partagé).
import { useState, useEffect, useMemo, useRef } from 'react'
import { Clock, Sprout, Check, ChevronRight, Carrot, MapPin, Network, BarChart3, Wheat, Mic, ShoppingBasket, X } from 'lucide-react'
import { api } from '../lib/api.js'
import { useDateRef } from '../context/AppContext.jsx'
import { usePotager } from '../context/PotagerContext.jsx'
import { useCoquille, useDeclarerEcran } from '../context/CoquilleContext.jsx'
import { useEtatEcran, useIntention } from '../context/NavigationContext.jsx'
import { useMedia } from '../hooks/useMedia.js'
import { useFiches } from '../hooks/useFiches.jsx'
import { RelectureAuRetourProvider } from '../hooks/useRelectureAuRetour.jsx'
import { ouvrirGastonSur } from '../lib/contexteCompagnon.js'
import { symboleDeCulture } from '../lib/pictosCultures.js'
import {
  GROUPEMENTS, groupementInitial, colonnesDeSaison, colonneInitiale, groupesDeColonne, repondALaRecherche,
  cadreDesKilos, ligneDeContexte, texteColonneVide, productionEnTexte, rendementEnTexte, quantiteEnTerreEnTexte,
  donneeManquante, periodeEnTexte, depuisAnnee, motDeSaison, STATUT_A_CLORE, STATUT_EN_COURS,
} from '../lib/saisonVue.js'
import { EtiquetteEtape } from '../components/ui/index.js'
import PagerAimante from '../components/PagerAimante.jsx'
import ComparerSaisons from '../components/ComparerSaisons.jsx'
import { revueSpontanee, SAISON_MODIFIEE } from '../lib/cloture.js'
import { peutEnregistrer } from '../lib/gestes.js'
import LoadingSkeleton from '../components/LoadingSkeleton.jsx'
import ApiError from '../components/ApiError.jsx'

/** L'icône du statut d'une colonne : forme et texte, jamais la couleur seule. */
function IconeVivace({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 22V12" /><path d="M12 12C12 7 8 4 4 4c0 4 3 8 8 8Z" /><path d="M12 12c0-5 4-8 8-8 0 4-3 8-8 8Z" /><path d="M5 22h14" />
    </svg>
  )
}
const ICONES_COLONNE = {
  horloge: Clock, pousse: Sprout, vivace: IconeVivace, coche: Check, suite: ChevronRight,
}
const ICONES_GROUPEMENT = { culture: Carrot, parcelle: MapPin, famille: Network }

// ── Une carte de culture, dans sa colonne ───────────────────────────────────────────────────

function CarteCulture({ culture: c, annee, onOuvrir }) {
  const production = productionEnTexte(c)
  const rendement = rendementEnTexte(c)
  const manque = !production ? donneeManquante(c) : ''
  const depuis = depuisAnnee(c, annee)
  const pieds = quantiteEnTerreEnTexte(c)
  const quantite = [pieds, production && <b key="p" className="text-txt">{production}</b>, rendement].filter(Boolean)
  return (
    <button
      type="button" onClick={onOuvrir}
      aria-label={`${c.culture}${c.variete ? ` ${c.variete}` : ''}, ${c.parcelle ?? 'sans parcelle'}, ${[pieds, production, rendement, manque].filter(Boolean).join(', ')}`}
      className="@container/carte flex w-full flex-col gap-1 rounded-[14px] border border-border bg-card px-3 py-2.5 text-left shadow-card hover:border-brand focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand"
    >
      <span className="flex items-baseline gap-1.5">
        <span aria-hidden="true">{symboleDeCulture(c.culture, c.variete || '')}</span>
        <b className="min-w-0 truncate text-[14px] font-semibold text-txt">{c.culture}</b>
        {c.variete && <small className="min-w-0 truncate text-[12.5px] text-txt2">{c.variete}</small>}
      </span>
      {c.statut === STATUT_EN_COURS && c.etapes?.etape && (
        <span><EtiquetteEtape etape={c.etapes.etape} small /></span>
      )}
      {c.parcelle && <span className="text-[12.5px] text-txt2">{c.parcelle}</span>}
      <span className="text-[12.5px] text-txt2">
        {periodeEnTexte(c, annee)}
        {depuis && <span className="ml-1.5 rounded-full bg-card-alt px-1.5 py-px text-[11px] font-semibold text-txt2">depuis {depuis}</span>}
      </span>
      <span className="text-[12.5px] text-txt2">
        {quantite.map((q, i) => <span key={i}>{i > 0 && ' · '}{q}</span>)}
        {manque && <>{quantite.length > 0 && ' · '}<i>{manque}</i></>}
      </span>
    </button>
  )
}

/** Une colonne vide : un encart centré à hauteur fixe qui dit l'état et le contexte, rien à cliquer. */
function EncartVide({ cle, annee, anneeEnCours, Icone }) {
  const { titre, phrase } = texteColonneVide(cle, { annee, anneeEnCours })
  return (
    <div role="status" className="flex h-[184px] flex-col items-center justify-center gap-1.5 rounded-[16px] border border-dashed border-border px-4 text-center">
      <span aria-hidden="true" className="grid h-10 w-10 place-items-center rounded-full bg-card-alt text-txt2"><Icone size={20} /></span>
      <b className="text-[14px] text-txt">{titre}</b>
      <small className="line-clamp-2 text-[12.5px] text-txt2">{phrase}</small>
    </div>
  )
}

function CorpsDeColonne({ colonne, groupement, annee, anneeEnCours, recherche, onOuvrir }) {
  const Icone = ICONES_COLONNE[colonne.icone] ?? Sprout
  const cultures = colonne.cultures.filter((c) => repondALaRecherche(c, recherche))
  if (colonne.cultures.length === 0) return <EncartVide cle={colonne.cle} annee={annee} anneeEnCours={anneeEnCours} Icone={Icone} />
  if (cultures.length === 0) return <p className="px-1 py-2 text-[12.5px] italic text-txt3">Aucune culture pour cette recherche.</p>
  return groupesDeColonne(cultures, groupement).map((g) => (
    <section key={g.cle} className="flex flex-col gap-2" aria-label={g.titre ?? undefined}>
      {g.titre && (
        <div className="flex items-center gap-1.5 pt-1 text-[11.5px] font-bold uppercase tracking-[.05em] text-txt2">{g.titre}</div>
      )}
      {g.cultures.map((c) => <CarteCulture key={c.id} culture={c} annee={annee} onOuvrir={() => onOuvrir(c)} />)}
    </section>
  ))
}

function EnTeteColonne({ colonne, masque = false, collant = false }) {
  const Icone = ICONES_COLONNE[colonne.icone] ?? Sprout
  return (
    <h3 className={`${masque ? 'sr-only ' : ''}${collant ? `sticky top-0 z-10 -mx-2.5 -mt-2.5 rounded-t-[15px] px-2.5 pb-1.5 pt-2.5 ${colonne.cle === STATUT_A_CLORE ? 'bg-due-bg' : 'bg-card-alt'} ` : ''}flex items-center gap-1.5 text-[14px] font-semibold ${colonne.cle === STATUT_A_CLORE ? 'text-due-tx' : 'text-txt'}`}>
      <Icone size={16} aria-hidden="true" />{colonne.titre}
    </h3>
  )
}

// Le cadre d'une colonne (bureau, tablette et mobile) ; À clore a son liseré orange partout.
const CADRE_COLONNE = 'flex min-w-0 flex-col gap-2 rounded-[16px] p-2.5'
const CADRE_A_CLORE = 'border border-due-bd bg-due-bg'
const CADRE_AUTRE = 'border border-transparent bg-card-alt'

// ── Le cadre des kilos et le sélecteur de groupement ────────────────────────────────────────

function CadreDesKilos({ synthese, onComparer }) {
  const cadre = cadreDesKilos(synthese)
  // Comme la maquette : le chiffre et « récoltés en 2026 », rien d'autre. Sans kilo pesé mais avec des pièces ou
  // des bottes, ce sont elles qu'on lit (jamais « 0 kg » comme une mesure).
  const grand = cadre.vide ? 'Rien récolté' : cadre.kg > 0 ? cadre.texteKg : cadre.autres.join(' · ')
  const petit = cadre.vide ? `pour l’instant en ${synthese?.saison}` : cadre.libelle
  return (
    <button
      type="button" onClick={onComparer}
      className="flex w-full items-center gap-3 rounded-[14px] border border-due-bd bg-due-bg px-4 py-3 text-left hover:border-amber focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand"
    >
      <ShoppingBasket size={24} aria-hidden="true" className="shrink-0 text-due-tx" />
      <span className="flex min-w-0 flex-1 flex-col @[560px]/saison:flex-row @[560px]/saison:items-baseline @[560px]/saison:gap-2">
        <b className="whitespace-nowrap font-serif text-[22px] font-bold leading-[1.1] text-txt">{grand}</b>
        <small className="text-[13px] text-txt2">{petit}</small>
      </span>
      <span className="flex shrink-0 items-center gap-1 text-[12.5px] font-bold text-brand-text">
        <BarChart3 size={16} aria-hidden="true" />Comparer les saisons<ChevronRight size={16} aria-hidden="true" />
      </span>
    </button>
  )
}

function ChoixGroupement({ valeur, onChoisir }) {
  return (
    <div className="flex items-center gap-2 text-[12px] text-txt2">
      <span>Grouper</span>
      <div role="group" aria-label="Grouper les cultures" className="inline-flex gap-0.5 rounded-[10px] bg-card-alt p-0.5">
        {GROUPEMENTS.map(({ cle, libelle }) => {
          const Icone = ICONES_GROUPEMENT[cle]
          const actif = valeur === cle
          return (
            <button
              key={cle} type="button" aria-pressed={actif} aria-label={libelle} title={libelle} onClick={() => onChoisir(cle)}
              className={`flex h-9 min-w-[38px] items-center justify-center gap-1.5 rounded-[8px] px-2.5 text-[12px] font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand ${actif ? 'bg-card text-brand-text shadow-sm' : 'text-txt2 hover:text-txt'}`}
            >
              <Icone size={16} aria-hidden="true" />
              <span className={actif ? '@[640px]/saison:sr-only' : 'sr-only'}>{libelle}</span>
            </button>
          )
        })}
      </div>
    </div>
  )
}

// ── Vue principale ──────────────────────────────────────────────────────────────────────────

export default function Saison({ refresh }) {
  const { dateRef } = useDateRef()
  const { potagerId, potagerActif } = usePotager()
  const { ouvrirPanneau, fermerPanneau } = useCoquille()
  const { ouvrirBilan, ouvrirRevue } = useFiches()
  const peutEcrire = peutEnregistrer(potagerActif?.role)
  // [US-374 / CA1] Demandée par le Mot de Gaston ou par le lien de Gaston : ouverte une fois la vue posée.
  const [revueDemandee, setRevueDemandee] = useState(false)
  const aujourdhui = new Date().toISOString().slice(0, 10)
  const anneeDeReference = Number((dateRef || aujourdhui).slice(0, 4))
  const [carteDemandee, setCarteDemandee] = useState(null)
  // [US-371] Un accès peut demander une colonne, une parcelle, une année ou une carte bilan.
  const intention = useIntention('saison', (recue) => {
    setEtat({ annee: recue.annee ?? null, colonne: recue.statut ?? null, parcelle: recue.parcelle ?? null, q: '' })
    if (recue.revue) setRevueDemandee(true)
    if (recue.bilan) setCarteDemandee({ id: recue.bilan, annee: recue.annee ?? anneeDeReference })
  })
  const [etat, setEtat] = useEtatEcran('saison', { annee: null, groupement: 'culture', colonne: null, parcelle: null, q: '' })
  void intention
  const annee = etat.annee ?? anneeDeReference
  const groupement = groupementInitial(etat.groupement)
  const [annees, setAnnees] = useState([])
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const deuxParPage = useMedia('(min-width: 640px)')
  const bureau = useMedia('(min-width: 900px)')
  const panneauOuvertParMoi = useRef(false)

  async function load() {
    setLoading(true); setError(null)
    try {
      const [liste, saison] = await Promise.all([api.saisons(dateRef, potagerId), api.saison(annee, dateRef, potagerId)])
      setAnnees((liste?.saisons ?? []).map((s) => s.saison))
      setData(saison)
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }
  useEffect(() => { load() }, [refresh, dateRef, potagerId, annee]) // eslint-disable-line react-hooks/exhaustive-deps

  // [US-374] Une clôture ou une date corrigée depuis le panneau : la saison est relue.
  const relire = useRef(load)
  relire.current = load
  useEffect(() => {
    const surChangement = () => relire.current()
    window.addEventListener(SAISON_MODIFIEE, surChangement)
    return () => window.removeEventListener(SAISON_MODIFIEE, surChangement)
  }, [])

  const dateLue = data?.synthese?.date_ref || dateRef || aujourdhui
  const anneeEnCours = Number(dateLue.slice(0, 4))
  const choixAnnees = useMemo(() => [...new Set([...annees, anneeEnCours, annee])].sort((a, b) => a - b), [annees, anneeEnCours, annee])
  // [US-371 / CA5, CA7bis] La saison d'une seule parcelle ; la pastille la dit et la retire.
  const cultures = useMemo(
    () => (etat.parcelle ? (data?.cultures ?? []).filter((c) => c.parcelle === etat.parcelle) : data?.cultures),
    [data, etat.parcelle],
  )
  const colonnes = useMemo(() => colonnesDeSaison(cultures, { annee, anneeEnCours }), [cultures, annee, anneeEnCours])
  const vide = !!data && (data.synthese?.nb_cultures ?? 0) === 0

  // [US-373 / CA4] Le Mot de Gaston de la vue : il suit la saison affichée, pas le filtre de parcelle.
  const mot = data ? motDeSaison({ synthese: data.synthese, cultures: data.cultures, annee }) : null
  useDeclarerEcran({
    entete: {
      contexte: ligneDeContexte({ annee, anneeEnCours, dateRef: dateLue }),
      selecteur: { libelle: 'Saison', items: choixAnnees.map((a) => ({ id: a, label: String(a) })), actif: annee, onChoisir: (a) => setEtat({ annee: a, colonne: null }) },
    },
    mot,
    barre: { recherche: { placeholder: 'Culture, variété ou parcelle', valeur: etat.q ?? '', onChange: (q) => setEtat({ q }) } },
  }, [annee, anneeEnCours, dateLue, etat.q, choixAnnees.join(','), mot?.texte])

  // [US-370 / CA1] « Comparer les saisons » : depuis le chiffre des kilos.
  function comparer() {
    panneauOuvertParMoi.current = true
    ouvrirPanneau({
      cle: 'comparer', titre: 'Comparer les saisons',
      contenu: <ComparerSaisons anneeInitiale={annee} dateRef={dateRef} potagerId={potagerId} />,
    })
  }
  useEffect(() => () => { if (panneauOuvertParMoi.current) fermerPanneau() }, []) // eslint-disable-line react-hooks/exhaustive-deps

  // [US-369] La carte bilan de la culture ; sa « Fiche de la culture » ouvre la fiche commune de cette culture de saison.
  const ouvrirCarte = (c) => ouvrirBilan({
    annee, id: c.id, culture: c.culture, variete: c.variete || null, parcelleId: c.parcelle_id ?? null,
    parcelle: c.parcelle ?? null, serieId: c.serie_id ?? null,
  })

  // [US-371 / CA6] La carte demandée par une adresse (bouton du bot) s'ouvre une fois la vue posée.
  useEffect(() => {
    if (!carteDemandee || loading) return
    ouvrirBilan({ annee: carteDemandee.annee, id: carteDemandee.id })
    setCarteDemandee(null)
  }, [carteDemandee, loading]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!revueDemandee || loading) return
    ouvrirRevue()
    setRevueDemandee(false)
  }, [revueDemandee, loading]) // eslint-disable-line react-hooks/exhaustive-deps

  // [US-374 / CA6, D8] Au premier affichage, la clôture est proposée une fois par potager.
  const aProposer = data?.synthese?.a_proposer ?? 0
  useEffect(() => {
    if (!aProposer || !peutEcrire || annee !== anneeEnCours) return undefined
    let annule = false
    api.revueDeCloture(dateRef, potagerId).then((revue) => {
      if (annule || !revueSpontanee({ revue, peutEcrire, annee, anneeEnCours })) return
      ouvrirRevue()
      api.cloturePropose(potagerId).catch(() => {})
    }).catch(() => {})
    return () => { annule = true }
  }, [aProposer > 0, peutEcrire, potagerId, annee === anneeEnCours]) // eslint-disable-line react-hooks/exhaustive-deps

  if (loading && !data) return <LoadingSkeleton lines={4} />
  if (error) return <ApiError message={error} onRetry={load} />

  // [CA7] Un potager sans geste dans l'année : la saison commence ici.
  if (vide) return (
    <div className="@container/saison flex flex-col gap-3.5">
      <div className="flex flex-col items-center gap-2 rounded-[16px] border border-dashed border-border px-6 py-10 text-center">
        <Wheat size={36} aria-hidden="true" className="text-txt3" />
        <b className="text-[16px] text-txt">Votre saison commence ici</b>
        <span className="max-w-[44ch] text-[13px] text-txt2">
          Aucun geste n’est encore noté {annee >= anneeEnCours ? 'cette année' : `en ${annee}`}. Dès votre premier semis ou votre première plantation, la culture apparaît ici, avec ce qu’elle donne.
        </span>
        <button
          type="button" onClick={() => ouvrirGastonSur({})}
          className="mt-1 inline-flex h-10 items-center gap-2 rounded-[12px] bg-brand px-4 text-[13.5px] font-bold text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand dark:text-bg"
        >
          <Mic size={16} aria-hidden="true" />Noter un premier geste
        </button>
        <small className="text-[12px] text-txt3">Comparer les saisons : il faut au moins deux saisons notées.</small>
      </div>
    </div>
  )

  const corps = (colonne) => (
    <>
      {colonne.cle === STATUT_A_CLORE && peutEcrire && colonne.cultures.some((c) => !c.ecartee) && (
        <button type="button" onClick={ouvrirRevue}
          className="flex min-h-[42px] w-full items-center justify-center gap-1.5 rounded-[10px] border border-due-bd bg-card text-[13px] font-bold text-due-tx hover:border-amber focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand">
          <Check size={16} aria-hidden="true" />Passer en revue
        </button>
      )}
      <CorpsDeColonne
        colonne={colonne} groupement={groupement} annee={annee} anneeEnCours={anneeEnCours}
        recherche={etat.q} onOuvrir={ouvrirCarte}
      />
    </>
  )
  const actif = colonnes.some((c) => c.cle === etat.colonne) ? etat.colonne : colonneInitiale(colonnes)
  const parPage = deuxParPage ? 2 : 1
  const pages = []
  for (let i = 0; i < colonnes.length; i += parPage) {
    const lot = colonnes.slice(i, i + parPage)
    pages.push({
      cle: lot[0].cle,
      libelle: lot.map((c) => c.titre).join(' · '),
      contenu: (
        <div className={`grid items-start gap-3.5 pb-2 ${parPage === 2 ? 'grid-cols-2' : 'grid-cols-1'}`}>
          {lot.map((c) => (
            <div key={c.cle} className={`${CADRE_COLONNE} ${c.cle === STATUT_A_CLORE ? CADRE_A_CLORE : CADRE_AUTRE}`}><EnTeteColonne colonne={c} masque />{corps(c)}</div>
          ))}
        </div>
      ),
    })
  }

  return (
    // Un geste lancé depuis la fiche relit la saison UNE FOIS au retour sur l'onglet.
    <RelectureAuRetourProvider relire={load}>
      <div className="@container/saison flex flex-col gap-3.5">
        <CadreDesKilos synthese={data?.synthese} onComparer={comparer} />
        <ChoixGroupement valeur={groupement} onChoisir={(g) => setEtat({ groupement: g })} />
        {etat.parcelle && (
          <p className="flex">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card-alt py-0.5 pl-3 pr-1 text-[12.5px] font-semibold text-txt">
              <MapPin size={14} aria-hidden="true" />Parcelle : {etat.parcelle}
              <button type="button" aria-label="Retirer le filtre de parcelle" title="Retirer le filtre" onClick={() => setEtat({ parcelle: null })}
                className="grid h-8 w-8 place-items-center rounded-full hover:bg-card focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand">
                <X size={14} aria-hidden="true" />
              </button>
            </span>
          </p>
        )}
        {bureau ? (
          <div className="grid items-start gap-3.5" style={{ gridTemplateColumns: `repeat(${colonnes.length}, minmax(0, 1fr))` }}>
            {colonnes.map((c) => (
              <section key={c.cle} aria-label={c.titre} className={`${CADRE_COLONNE} ${c.cle === STATUT_A_CLORE ? CADRE_A_CLORE : CADRE_AUTRE}`}>
                <EnTeteColonne colonne={c} collant />{corps(c)}
              </section>
            ))}
          </div>
        ) : (
          <PagerAimante etiquette="Statuts" barreCollante actif={actif} onChange={(cle) => setEtat({ colonne: cle })} pages={pages} />
        )}
      </div>
    </RelectureAuRetourProvider>
  )
}
