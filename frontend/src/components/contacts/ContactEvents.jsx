import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "@/lib/api";
import { CANALI, fmtDateTime } from "@/lib/format";
import { InvitoBadge } from "@/components/StatusBadge";
import { Empty } from "@/components/ui-atelier";
import TrackingCells from "@/components/TrackingCells";

const NoteEditor = ({ row }) => {
  const [value, setValue] = useState(row.note_operatore || "");
  const [saved, setSaved] = useState(row.note_operatore || "");
  const save = async () => {
    try {
      await api.patch(`/invitations/${row.invitation_id}/note`, { note_operatore: value });
      setSaved(value);
      toast.success("Nota salvata");
    } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="flex flex-col gap-2 min-w-[200px]">
      <textarea value={value} onChange={(e) => setValue(e.target.value)} rows={2} placeholder="Aggiungi una nota…" className="input-lux text-xs py-2" data-testid={`contact-event-note-input-${row.invitation_id}`} />
      {value !== saved && <button onClick={save} className="btn-primary btn-sm self-start" data-testid={`contact-event-note-save-${row.invitation_id}`}>Salva nota</button>}
    </div>
  );
};

export default function ContactEvents({ contactId }) {
  const [rows, setRows] = useState(null);
  useEffect(() => { api.get(`/contacts/${contactId}/events`).then((r) => setRows(r.data)); }, [contactId]);

  return (
    <section data-testid="contact-events-section">
      <p className="eyebrow mb-2">Storico partecipazioni</p>
      <h2 className="font-display text-3xl sm:text-4xl mb-6">Eventi</h2>
      {rows === null ? <div className="eyebrow">Caricamento…</div> : rows.length === 0 ? <Empty text="Nessun invito per questo contatto." testId="contact-events-empty" /> : (
        <div className="card-lux overflow-x-auto">
          <table className="w-full text-sm min-w-[980px]" data-testid="contact-events-table">
            <thead><tr className="text-left">{["Evento", "Data invio", "Canale", "Stato consegna", "Accesso", "Partecipazione", "Note operatore"].map((h) => <th key={h} className="py-3 px-4 eyebrow font-semibold">{h}</th>)}</tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.invitation_id} className="border-t border-[#EBE3D7] align-top" data-testid={`contact-event-row-${r.codice}`}>
                  <td className="py-4 px-4">
                    <Link to={`/eventi/${r.event_id}`} className="font-display text-lg hover:underline underline-offset-4">{r.evento}</Link>
                    <div className="text-xs text-[#8C8379]">{fmtDateTime(r.data_evento)} · {r.stato_evento_label}</div>
                    {r.sessione && <div className="text-xs text-[#57514A]" data-testid={`contact-event-session-${r.codice}`}>Sessione: {r.sessione}</div>}
                    {r.canale === "email" || r.tracking_summary?.click?.prima ? <div className="mt-2 max-w-[340px]"><TrackingCells summary={r.tracking_summary} compact testId={`contact-event-tracking-${r.codice}`} /></div> : null}
                  </td>
                  <td className="py-4 px-4 whitespace-nowrap" data-testid={`contact-event-send-date-${r.codice}`}>{r.data_invio ? fmtDateTime(r.data_invio) : "—"}</td>
                  <td className="py-4 px-4" data-testid={`contact-event-channel-${r.codice}`}>{CANALI[r.canale] || "—"}</td>
                  <td className="py-4 px-4">
                    <InvitoBadge stato={r.stato} testId={`contact-event-status-${r.codice}`} />
                    {r.stato_invio === "errore" && r.errore_motivo && <div className="text-xs text-[#991B1B] mt-1">{r.errore_motivo}</div>}
                  </td>
                  <td className="py-4 px-4 whitespace-nowrap" data-testid={`contact-event-access-${r.codice}`}>
                    {r.entrato_at ? <>{fmtDateTime(r.entrato_at)}<div className="text-xs text-[#8C8379]">Operatore: {r.checkin_operatore}</div>
                      {r.tentativi_ripetuti > 0 && <div className="text-xs text-[#92400E]">{r.tentativi_ripetuti === 1 ? "1 tentativo ripetuto" : `${r.tentativi_ripetuti} tentativi ripetuti`}</div>}
                      {r.fuori_fascia && <div className="text-[10px] uppercase tracking-[0.12em] font-semibold text-[#92400E]" data-testid={`contact-event-fuori-fascia-${r.codice}`}>Fuori fascia</div>}
                      {r.autorizzato_manualmente && <div className="text-[10px] uppercase tracking-[0.12em] font-semibold text-[#92400E]" data-testid={`contact-event-manual-${r.codice}`}>Accesso manualmente autorizzato</div>}</>  : "—"}
                  </td>
                  <td className="py-4 px-4" data-testid={`contact-event-attendance-${r.codice}`}>
                    {r.mancata_partecipazione ? <span className="text-[10px] uppercase tracking-[0.14em] font-semibold text-[#991B1B]">Mancata partecipazione</span>
                      : r.stato === "entrato" ? <span className="text-[10px] uppercase tracking-[0.14em] font-semibold text-[#065F46]">Presente</span> : "—"}
                  </td>
                  <td className="py-4 px-4"><NoteEditor row={r} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
