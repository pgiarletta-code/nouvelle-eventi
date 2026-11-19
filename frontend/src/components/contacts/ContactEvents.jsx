import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Plus } from "lucide-react";
import { api, errMsg } from "@/lib/api";
import { CANALI, fmtDate, fmtDateTime } from "@/lib/format";
import { InvitoBadge } from "@/components/StatusBadge";
import { Empty } from "@/components/ui-atelier";
import TrackingCells from "@/components/TrackingCells";
import FollowUpDialog from "@/components/contacts/FollowUpDialog";
import { FuStato } from "@/pages/FollowUp";

const Tag = ({ children, tone = "amber", testId }) => (
  <span className={`inline-block mr-1 mb-1 text-[9px] uppercase tracking-[0.12em] font-semibold px-1.5 py-0.5 border ${tone === "green" ? "border-[#A7F3D0] text-[#065F46]" : tone === "dark" ? "border-[#1A1816] text-[#1A1816]" : "border-[#FCD34D] text-[#92400E]"}`} data-testid={testId}>{children}</span>
);

const AccessCell = ({ r }) => {
  if (!r.accessi?.length) return "—";
  return (
    <div className="space-y-2">
      {r.accessi.map((a, i) => (
        <div key={i} data-testid={`contact-event-accesso-${r.codice}-${i}`}>
          <div>{fmtDateTime(a.ingresso_at)}{a.punto ? <span className="text-xs text-[#8C8379]"> · {a.punto}</span> : null}</div>
          <div className="text-xs text-[#8C8379]">Operatore: {a.operatore}</div>
          <div className="mt-1">
            <Tag tone={a.tipo === "accesso_ripetuto" ? "amber" : "green"} testId={`contact-event-tag-${a.tipo}-${r.codice}`}>{a.tipo === "accesso_ripetuto" ? "Accesso ripetuto" : "Primo accesso"}</Tag>
            {a.fuori_fascia && <Tag testId={`contact-event-fuori-fascia-${r.codice}`}>Fuori fascia</Tag>}
            {a.autorizzato_manualmente && <Tag testId={`contact-event-manual-${r.codice}`}>Autorizzato manualmente</Tag>}
            {a.fuori_lista && <Tag tone="dark" testId={`contact-event-fuori-lista-${r.codice}`}>Fuori lista</Tag>}
          </div>
          {a.uscita_at && <div className="text-xs text-[#57514A]" data-testid={`contact-event-checkout-${r.codice}-${i}`}>Check-out: {fmtDateTime(a.uscita_at)}</div>}
        </div>
      ))}
      {r.tentativi_ripetuti > 0 && <div className="text-xs text-[#92400E]">{r.tentativi_ripetuti === 1 ? "1 tentativo ripetuto" : `${r.tentativi_ripetuti} tentativi ripetuti`}</div>}
    </div>
  );
};

const CheckinNotes = ({ r }) => r.note_checkin?.length ? (
  <ul className="mt-3 space-y-1.5" data-testid={`contact-event-checkin-notes-${r.codice}`}>
    {r.note_checkin.map((n, i) => <li key={i} className="text-xs border-l-2 border-[#B89758] pl-2"><span className="text-[#8C8379]">{fmtDateTime(n.at)} · {n.operatore}</span><br />{n.testo}</li>)}
  </ul>
) : null;

const FollowUps = ({ r, onAdd }) => (
  <div className="min-w-[220px] space-y-2" data-testid={`contact-event-followups-${r.codice}`}>
    {r.followups.map((f) => (
      <div key={f.id} className="text-xs border border-[#EBE3D7] bg-white p-2" data-testid={`contact-event-followup-${f.id}`}>
        <div className="flex items-center justify-between gap-2 mb-1"><span className="font-semibold">{f.tipo_label}{f.data ? ` · ${fmtDate(f.data)}` : ""}</span><FuStato f={f} /></div>
        {f.esito && <div>{f.esito}</div>}
        {f.data_scadenza && f.stato !== "fatto" && <div className={f.scaduto ? "text-[#B91C1C]" : "text-[#92400E]"} data-testid={`contact-event-followup-scadenza-${f.id}`}>Scadenza {fmtDate(f.data_scadenza)}{f.scaduto ? " · scaduto" : ""}</div>}
        {f.nota && <div className="text-[#8C8379]">{f.nota}</div>}
      </div>
    ))}
    <button className="btn-ghost btn-sm" onClick={onAdd} data-testid={`contact-event-add-followup-${r.codice}`}><Plus size={12} />Follow-up</button>
  </div>
);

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
  const [fuTarget, setFuTarget] = useState(null);
  const scrollRef = useRef();
  const load = useCallback(() => api.get(`/contacts/${contactId}/events`).then((r) => setRows(r.data)), [contactId]);
  useEffect(() => { load(); }, [load]);

  return (
    <section data-testid="contact-events-section">
      <p className="eyebrow mb-2">Storico partecipazioni</p>
      <h2 className="font-display text-3xl sm:text-4xl mb-6">Eventi</h2>
      {rows === null ? <div className="eyebrow">Caricamento…</div> : rows.length === 0 ? <Empty text="Nessun invito per questo contatto." testId="contact-events-empty" /> : (
        <div className="card-lux overflow-x-auto" ref={scrollRef}>
          <table className="w-full text-sm min-w-[1240px]" data-testid="contact-events-table">
            <thead><tr className="text-left">{["Evento", "Data invio", "Canale", "Stato consegna", "Accessi", "Partecipazione", "Note", "Follow-up"].map((h) => <th key={h} className="py-3 px-4 eyebrow font-semibold">{h}</th>)}</tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.invitation_id} className="border-t border-[#EBE3D7] align-top" data-testid={`contact-event-row-${r.codice}`}>
                  <td className="py-4 px-4 min-w-[260px] sticky left-0 z-[1] bg-white shadow-[1px_0_0_#EBE3D7]">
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
                  <td className="py-4 px-4 whitespace-nowrap" data-testid={`contact-event-access-${r.codice}`}><AccessCell r={r} /></td>
                  <td className="py-4 px-4" data-testid={`contact-event-attendance-${r.codice}`}>
                    {r.mancata_partecipazione ? <span className="text-[10px] uppercase tracking-[0.14em] font-semibold text-[#991B1B]">Mancata partecipazione</span>
                      : r.stato === "entrato" ? <span className="text-[10px] uppercase tracking-[0.14em] font-semibold text-[#065F46]">Presente</span> : "—"}
                  </td>
                  <td className="py-4 px-4"><NoteEditor row={r} /><CheckinNotes r={r} /></td>
                  <td className="py-4 px-4"><FollowUps r={r} onAdd={() => setFuTarget(r)} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <FollowUpDialog target={fuTarget} contactId={contactId} onClose={() => { setFuTarget(null); requestAnimationFrame(() => scrollRef.current?.scrollTo({ left: 0, behavior: "smooth" })); }} onSaved={load} />
    </section>
  );
}
