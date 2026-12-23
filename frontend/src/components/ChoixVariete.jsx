/**
 * [US-376] Le choix du calendrier affiché par une fiche : celui de la culture, ou celui d'une de ses variétés.
 * Rien ne s'affiche quand aucune variété n'a son calendrier et qu'aucune n'est demandée. `propre` : la variété
 * demandée a le sien ; sinon la fiche dit qu'elle montre celui de la culture (le repli se dit, il ne se devine pas).
 */
export default function ChoixVariete({ varietes = [], choix = '', propre = false, onChoisir }) {
  const cle = (v) => (v || '').toLowerCase().normalize('NFD').replace(/[^a-z0-9]/g, '')
  const connue = varietes.find((v) => cle(v) === cle(choix))
  if (!varietes.length) return null
  return (
    <div className="mb-2 flex flex-col gap-1">
      <label className="flex flex-wrap items-center gap-2 text-[12.5px] text-txt2">
        Variété
        <select
          value={connue || choix} onChange={(e) => onChoisir(e.target.value)}
          className="min-h-[36px] max-w-full rounded-[10px] border border-border bg-card px-2.5 text-[13px] text-txt focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand"
        >
          <option value="">Toute la culture</option>
          {choix && !connue && <option value={choix}>{choix}</option>}
          {varietes.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>
      </label>
      {choix && !propre && (
        <span className="text-[11.5px] text-txt3">Pas de calendrier propre à cette variété : celui de la culture est affiché.</span>
      )}
    </div>
  )
}
