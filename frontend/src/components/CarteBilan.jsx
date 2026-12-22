// [US-369] La carte bilan d'une culture de saison (niveau 2 de l'ÉPIC 22), d'après la maquette « Saison - Bilan EPIC 22 » :
// qui et où (en-tête de la fiche commune), d'où elle vient (le lot en une ligne), où elle en est, ce qu'elle a donné,
// son parcours, ce qui est à vérifier, puis son carnet mois par mois, repliés à l'ouverture.
//
// Elle vit dans le panneau partagé (feuille sur mobile, panneau droit sur ordinateur) et s'ouvre depuis la vue Saison,
// bientôt le Tableau de bord, la fiche et le Journal : conteneur `@container`, jamais un breakpoint de page.
// Deux lectures : `GET /saisons/{annee}/cultures/{id}` (US-367) pour la carte, `GET /plan/suivi?serie_id=…` (US-365)
// pour le carnet, qui réutilise `CarnetCulture` (US-355). Aucun chiffre n'est calculé ici.
import { useEffect, useState } from 'react'
import { Clock, MapPin, ShoppingBag, Sprout, TriangleAlert, X } from 'lucide-react'
import { api } from '../lib/api.js'
import { useDateRef } from '../context/AppContext.jsx'
import { usePotager } from '../context/PotagerContext.jsx'
import { useNavigation } from '../context/NavigationContext.jsx'
import { useCoquille } from '../context/CoquilleContext.jsx'
import { carnetDeCulture } from '../lib/ficheCommune.js'
import { symboleDeCulture } from '../lib/pictosCultures.js'
import { jourCourt, jourLong, quantiteEnTerreEnTexte, STATUT_A_CLORE, STATUT_VIVACE, STATUT_TERMINEE } from '../lib/saisonVue.js'
import {
  enteteDeCarte, origineEnTexte, parcoursDeBilan, entonnoir, recolteEnTexte, dureesDeCarte, donneesADire, signauxDeCarte, datePourLePlan,
} from '../lib/carteBilan.js'
import CarnetCulture from './CarnetCulture.jsx'
import RevueCloture from './RevueCloture.jsx'
import { SAISON_MODIFIEE } from '../lib/cloture.js'
import { peutEnregistrer } from '../lib/gestes.js'
import LoadingSkeleton from './LoadingSkeleton.jsx'
import ApiError from './ApiError.jsx'
import { PastilleEtape, IconeLot } from './ui'
import EnTeteDeFiche from './ui/EnTeteDeFiche.jsx'
import { lignesDeLots } from '../lib/suiviCulture.js'

const FOCUS = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand'
const PETIT_TITRE = 'block text-[11px] font-bold uppercase tracking-[.05em] text-txt2'
const TITRE_BLOC = 'mb-2 mt-4 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[.05em] text-txt2'

const BOUTON_SIGNAL = `mt-2.5 inline-flex h-9 items-center gap-1.5 rounded-[10px] border border-due-bd bg-card px-3 text-[12.5px] font-bold text-due-tx hover:border-amber disabled:opacity-60 ${FOCUS}`

/** [US-374] Ce qu'un signal propose de faire : clore la culture, ou corriger la date de sa fin (CA5). */
function ActionsDeSignal({ culture: c, dateMax, potagerId, onRevue, onCorrige }) {
  const [saisie, setSaisie] = useState(null)   // null : le champ n'est pas ouvert
  const [erreur, setErreur] = useState(null)
  const [envoi, setEnvoi] = useState(false)
  const codes = new Set((c.signaux ?? []).map((s) => s.code))

  async function corriger() {
    setEnvoi(true); setErreur(null)
    try {
      await api.corrigerDateDeFin(c.fin_id, saisie, potagerId)
      onCorrige()
    } catch (e) { setErreur(e?.message || 'Correction impossible') }
    finally { setEnvoi(false) }
  }

  if (codes.has('a_clore') && !c.ecartee) {
    return <button type="button" className={BOUTON_SIGNAL} onClick={onRevue}>Clore la culture</button>
  }
  if (!codes.has('fin_tardive') || !c.fin_id) return null
  if (saisie === null) {
    return <button type="button" className={BOUTON_SIGNAL} onClick={() => setSaisie(c.recolte?.derniere ?? c.fin)}>Corriger la date</button>
  }
  return (
    <div className="mt-2.5 flex flex-wrap items-end gap-2">
      <label className="text-[12px] text-txt2">
        Date de la fin
        <input type="date" value={saisie} min={c.recolte?.derniere ?? c.en_terre_le} max={dateMax} onChange={(e) => setSaisie(e.target.value)}
          className={`mt-1 block h-9 rounded-[10px] border border-border bg-card px-2 text-[13px] text-txt ${FOCUS}`} />
      </label>
      <button type="button" className={BOUTON_SIGNAL} disabled={!saisie || envoi} onClick={corriger}>Enregistrer la date</button>
      {erreur && <p role="alert" className="w-full text-[12.5px] text-due-tx">{erreur}</p>}
    </div>
  )
}

/** La pastille du statut : forme et texte, jamais la couleur seule (D1). */
const PASTILLE_STATUT = {
  [STATUT_TERMINEE]: 'bg-card-alt text-txt',
  [STATUT_A_CLORE]: 'bg-due-bg text-due-tx ring-1 ring-inset ring-due-bd',
  [STATUT_VIVACE]: 'bg-brand-soft text-brand-text',
}

/** Une ligne de « Parcelle » ou d'« Origine » : intitulé, valeur, précision, et ce que l'appui ouvre. */
function LigneIdentite({ Icone, intitule, valeur, precision, lien, onClick, teinte = 'text-txt2' }) {
  const corps = (
    <>
      <Icone size={18} aria-hidden="true" className={teinte} />
      <span className="min-w-0">
        <small className={PETIT_TITRE}>{intitule}</small>
        <b className="block text-[13.5px] font-semibold leading-snug text-txt">{valeur}</b>
        {precision && <span className="block text-[12px] text-txt2">{precision}</span>}
      </span>
      {lien ? <em className="whitespace-nowrap text-[12.5px] font-bold not-italic text-brand-text">{lien}</em> : <span />}
    </>
  )
  const classe = 'grid w-full min-h-[52px] grid-cols-[22px_1fr_auto] items-center gap-2.5 px-3 py-2 text-left text-[13px] [&+&]:border-t [&+&]:border-border'
  return onClick
    ? <button type="button" onClick={onClick} className={`${classe} hover:bg-card-alt ${FOCUS}`}>{corps}</button>
    : <div className={classe}>{corps}</div>
}

/**
 * `annee` : la saison dans laquelle la carte est lue ; `id` : « série-parcelle » (le serveur le donne).
 */
export default function CarteBilan({ annee, id }) {
  const { dateRef, setDateRef } = useDateRef()
  const { potagerId } = usePotager()
  const { aller } = useNavigation()
  const { fermerPanneau, ouvrirPanneau } = useCoquille()
  const { potagerActif } = usePotager()
  const peutEcrire = peutEnregistrer(potagerActif?.role)
  // [US-374] La revue s'ouvre à la place de la carte, dans le même panneau.
  const ouvrirRevue = () => ouvrirPanneau({ cle: 'cloture', commune: true, titre: 'Cultures à clore', contenu: <RevueCloture /> })

  const [c, setC] = useState(null)
  const [erreur, setErreur] = useState(null)
  const [carnet, setCarnet] = useState(null)
  const [carnetEchoue, setCarnetEchoue] = useState(false)

  async function charger() {
    setErreur(null)
    setC(null)
    setCarnet(null)
    try {
      setC(await api.cultureDeSaison(annee, id, dateRef, potagerId))
    } catch (e) { setErreur(e?.message || 'Lecture impossible') }
  }
  useEffect(() => { charger() }, [annee, id, dateRef, potagerId]) // eslint-disable-line react-hooks/exhaustive-deps

  async function chargerCarnet() {
    setCarnetEchoue(false)
    setCarnet(null)
    try {
      const s = await api.suiviCulture({ serieId: c.serie_id, parcelleId: c.parcelle_id, dateRef, potagerId })
      setCarnet(s.carnet || [])
    } catch { setCarnetEchoue(true); setCarnet([]) }
  }
  useEffect(() => { if (c) chargerCarnet() }, [c]) // eslint-disable-line react-hooks/exhaustive-deps

  if (erreur) return <div className="px-4 py-6"><ApiError message={erreur} onRetry={charger} /></div>
  if (!c) return <div className="px-4 py-6"><LoadingSkeleton lines={5} /></div>

  const tete = enteteDeCarte(c)
  const nom = tete.titre.split(' · ')[0]
  const pieds = quantiteEnTerreEnTexte(c)
  const parcours = parcoursDeBilan(c)
  const funnel = entonnoir(c)
  const recolte = recolteEnTexte(c)
  const durees = dureesDeCarte(c)
  const averts = [...donneesADire(c), ...signauxDeCarte(c)]
  const jourRef = dateRef || new Date().toISOString().slice(0, 10)   // sans date de référence : aujourd'hui
  const anneeEnCours = Number(jourRef.slice(0, 4))
  const jourDuPlan = datePourLePlan(c, annee, anneeEnCours)
  const achat = c.origine?.type === 'plant_achete'

  const ouvrirLot = (numero = tete.numeroLot) => { fermerPanneau(); aller('pepiniere', { onglet: 'parcours', lot: String(numero) }) }
  const voirAuPlan = () => {
    fermerPanneau()
    if (jourDuPlan) setDateRef(jourDuPlan)   // règle des temps : la parcelle telle qu'elle était à la date de la culture
    aller('plan', c.parcelle_id != null ? { parcelle: c.parcelle_id } : undefined)
  }
  const voirLeJournal = (iso) => { fermerPanneau(); aller('journal', { culture: c.culture, ...(c.parcelle ? { parcelle: c.parcelle } : {}), ...(iso ? { date: iso } : {}) }) }

  const lignes = carnet ? carnetDeCulture(carnet, { variete: null }) : []
  const etapesParMois = {}
  for (const x of c.etapes?.etapes || []) {
    if (!x.date || x.statut === 'prevue' || x.statut === 'non_notee') continue
    ;(etapesParMois[String(x.date).slice(0, 7)] ||= []).push(x.code)
  }

  return (
    <article aria-label={`Bilan : ${tete.titre}`} className="@container relative px-4 pb-6 pt-0 text-txt">
      <div className="sticky top-0 z-30 h-0">
        <button type="button" onClick={fermerPanneau} aria-label="Fermer la carte bilan"
          className={`absolute -right-1 top-3 grid h-9 w-9 place-items-center rounded-full bg-card-alt text-txt2 ${FOCUS}`}>
          <X size={16} aria-hidden="true" />
        </button>
      </div>

      {/* CA1 — l'en-tête de la fiche commune : vignette, culture, puis variété et quantité en puces */}
      <EnTeteDeFiche symbole={symboleDeCulture(c.culture)} titre={nom} puces={[c.variete, pieds].filter(Boolean)} />

      {/* CA1 + CA3 + CA6 — la parcelle (→ Plan), l'origine (→ lot) et l'entonnoir de pépinière en une ligne */}
      <div className="mt-3.5 overflow-hidden rounded-[14px] border border-border bg-card">
        <LigneIdentite Icone={MapPin} intitule="Parcelle" valeur={tete.parcelle ?? 'Parcelle non notée'}
          precision={jourDuPlan ? `au ${jourLong(jourDuPlan)}` : null}
          lien={jourDuPlan ? 'Au plan, à cette date ›' : 'Au plan ›'} onClick={voirAuPlan} />
        {(c.lots_d_origine?.length ?? 0) > 1 ? lignesDeLots(c.lots_d_origine).map((l) => (
          <LigneIdentite key={l.numeroLot} Icone={IconeLot} teinte="text-[color:var(--parcelle-pep-t)]" intitule="Origine"
            valeur={l.titre} precision={l.precision} lien="Voir le lot ›" onClick={() => ouvrirLot(l.numeroLot)} />
        )) : tete.lot ? (
          <LigneIdentite Icone={IconeLot} teinte="text-[color:var(--parcelle-pep-t)]" intitule="Origine" valeur={tete.lot}
            precision={funnel?.texte ?? null} lien="Voir le lot ›" onClick={() => ouvrirLot()} />
        ) : (
          <LigneIdentite Icone={achat ? ShoppingBag : Sprout} intitule="Origine"
            valeur={origineEnTexte(c)} />
        )}
      </div>

      {/* CA1 — le statut à la date de la saison */}
      <div className="mt-3.5">
        <small className={`${PETIT_TITRE} mb-1.5`}>Saison {annee}{tete.statut && annee === anneeEnCours ? ` · au ${jourCourt(jourRef)}` : ''}</small>
        <div className="flex flex-wrap items-center gap-2 text-[13px] text-txt2">
          <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[11.5px] font-bold ${PASTILLE_STATUT[tete.statut] ?? 'bg-card-alt text-txt'}`}>{tete.statutLibelle}</span>
          <span>{c.statut === STATUT_TERMINEE && c.fin ? `le ${jourCourt(c.fin)}` : c.en_terre_le ? `depuis le ${jourCourt(c.en_terre_le)}` : ''}</span>
        </div>
      </div>

      {/* CA4 — la récolte : kilos d'un côté, pièces et bottes à part ; une récolte absente est dite */}
      {recolte.quantite || recolte.recoltes ? (
        <>
          <div className="mt-2.5 flex items-center gap-2.5 rounded-xl bg-[color-mix(in_srgb,var(--etape-recolte)_16%,var(--card))] px-3 py-2.5">
            <PastilleEtape etape="en_recolte" petite />
            <b className="text-[20px] font-bold leading-none">{recolte.quantite || recolte.recoltes}</b>
            <span className="text-[12.5px] leading-snug text-txt2">
              {recolte.quantite && recolte.recoltes && <strong className="font-semibold text-txt">{recolte.recoltes}</strong>}
              {recolte.quantite && recolte.recoltes && recolte.rendement && <br />}
              {recolte.rendement}
            </span>
          </div>
          {recolte.avecKgEtAutres && <p className="mt-1.5 text-[12px] text-txt2">Pièces et bottes comptées à part, jamais converties en kg.</p>}
        </>
      ) : (
        <p className="mt-2.5 flex items-center gap-2 rounded-xl bg-due-bg px-3 py-2.5 text-[13px] italic text-due-tx">
          <TriangleAlert size={16} aria-hidden="true" />Aucune récolte notée
        </p>
      )}
      {durees.length > 0 && (
        <ul className="mt-2 flex flex-col gap-1 text-[12.5px] text-txt2">
          {durees.map((d) => <li key={d} className="flex items-center gap-1.5"><Clock size={14} aria-hidden="true" />{d}</li>)}
        </ul>
      )}

      {/* CA2 — son parcours : les pastilles des étapes de la fiche ; une étape non notée est dite */}
      <h3 className={TITRE_BLOC}>Son parcours</h3>
      <ol aria-label="Étapes de la culture" className="flex flex-col">
        {parcours.map((e, i) => (
          <li key={e.cle} className={`relative grid grid-cols-[30px_1fr_auto] items-center gap-2.5 py-[5px] text-[13px] ${e.note ? 'text-txt2' : ''} ${i ? 'before:absolute before:left-[14.5px] before:top-[-6px] before:h-3 before:border-l-[1.5px] before:border-border' : ''}`}>
            <PastilleEtape etape={e.cle} petite prevue={!!e.note} />
            <span>{e.nom}</span>
            {e.date ? <time dateTime={e.iso} className="text-[12px] text-txt2">{e.date}</time> : <span className="text-[12px] italic text-txt2">{e.note}</span>}
          </li>
        ))}
      </ol>

      {/* CA5 — le manquant et le deviné, dits en clair, avec les signaux d'US-373 quand le serveur en donne */}
      {averts.length > 0 && (
        <aside aria-label="À vérifier" className="mt-4 rounded-[14px] border border-due-bd bg-due-bg px-3 py-2.5">
          <h3 className="mb-2 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[.05em] text-due-tx">
            <TriangleAlert size={14} aria-hidden="true" />À vérifier
          </h3>
          <ul className="flex flex-col gap-2">
            {averts.map((m) => <li key={m.texte} className="text-[13px] text-txt">{m.texte}</li>)}
          </ul>
          {peutEcrire && <ActionsDeSignal culture={c} dateMax={jourRef} potagerId={potagerId} onRevue={ouvrirRevue} onCorrige={() => { window.dispatchEvent(new CustomEvent(SAISON_MODIFIEE)); charger() }} />}
        </aside>
      )}

      {/* CA6 — le carnet de la culture, mois par mois, chaque geste ouvre le Journal à son jour */}
      <div className="mt-4">
        {carnet === null
          ? <LoadingSkeleton lines={3} />
          : <CarnetCulture lignes={lignes} etapesParMois={etapesParMois} echoue={carnetEchoue} onReessayer={chargerCarnet}
              onOuvrir={voirLeJournal} classeTitre={`${PETIT_TITRE} mb-0`} />}
      </div>
    </article>
  )
}
