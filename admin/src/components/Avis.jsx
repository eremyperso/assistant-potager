/**
 * L'encart ambre de Pilotage : une panne, ou ce qui fausse la lecture des chiffres. Un titre qui dit le fait,
 * une phrase qui dit quoi faire. `role` : `alert` quand il interrompt, `status` ou `note` sinon.
 */
export default function Avis({ role = 'note', Icone, titre, children }) {
  return (
    <section role={role} className="flex items-start gap-2.5 rounded-xl border border-amber bg-amber-soft px-3 py-2.5 text-[13px] text-txt">
      <Icone size={18} className="mt-px shrink-0 text-amber" aria-hidden="true" />
      <span className="min-w-0 max-w-[75ch] [overflow-wrap:anywhere]"><b className="block">{titre}</b>{children}</span>
    </section>
  )
}
