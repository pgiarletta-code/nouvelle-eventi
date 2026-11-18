import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import { Empty } from "@/components/ui-atelier";

export default function WaitlistPanel({ eventId, onChange }) {
  const [list, setList] = useState(null);
  const load = useCallback(() => api.get(`/events/${eventId}/waitlist`).then((r) => setList(r.data)), [eventId]);
  useEffect(() => { load(); }, [load]);
  const expire = async (id) => {
    try { const { data } = await api.post(`/invitations/${id}/simula-scadenza-offerta`); setList(data.lista); toast.success("Offerta scaduta: posto offerto al successivo"); onChange?.(); }
    catch (e) { toast.error(errMsg(e)); }
  };
  if (list === null) return <div className="eyebrow">Caricamento…</div>;
  if (!list.length) return <Empty text="Nessun invitato in lista d'attesa." testId="waitlist-empty" />;
  return (
    <div className="card-lux overflow-x-auto" data-testid="waitlist-panel">
      <table className="w-full text-sm min-w-[760px]">
        <thead><tr className="text-left">{["Pos.", "Ospite", "Sessione", "Acc.", "In attesa dal", "Offerta", ""].map((h) => <th key={h} className="py-3 px-4 eyebrow font-semibold">{h}</th>)}</tr></thead>
        <tbody>
          {list.map((w) => (
            <tr key={w.id} className="border-t border-[#EBE3D7]" data-testid={`waitlist-row-${w.alt_code}`}>
              <td className="py-4 px-4 font-display text-2xl" data-testid={`waitlist-position-${w.alt_code}`}>{w.posizione}</td>
              <td className="py-4 px-4 font-medium">{w.nome} {w.cognome}</td>
              <td className="py-4 px-4 text-[#57514A]">{w.sessione || "—"}</td>
              <td className="py-4 px-4">{w.accompagnatori ? `+${w.accompagnatori}` : "—"}</td>
              <td className="py-4 px-4 text-xs">{fmtDateTime(w.attesa_dal)}</td>
              <td className="py-4 px-4 text-xs" data-testid={`waitlist-offer-${w.alt_code}`}>
                {w.offerta_attiva ? <span className="text-[#065F46]">Posto offerto · scade {fmtDateTime(w.offerta_scadenza)}</span> : "In coda"}
                {w.offerta_attiva && w.offerta_email_errore && <div className="text-[#991B1B] mt-1" data-testid={`waitlist-email-error-${w.alt_code}`}>Email non inviata: {w.offerta_email_errore}</div>}
              </td>
              <td className="py-4 px-4 text-right">
                {w.offerta_attiva && <button className="btn-ghost btn-sm" onClick={() => expire(w.id)} data-testid={`waitlist-expire-${w.alt_code}`}>Simula scadenza 24h</button>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
