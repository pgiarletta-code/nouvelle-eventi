import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { MessageCircle } from "lucide-react";
import { api, errMsg } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import { Empty } from "@/components/ui-atelier";

export default function WhatsAppReminderPanel({ eventId }) {
  const [rows, setRows] = useState(null);
  const load = useCallback(() => api.get(`/events/${eventId}/promemoria-whatsapp`).then((r) => setRows(r.data)), [eventId]);
  useEffect(() => { load(); }, [load]);
  const send = async (r) => {
    window.open(r.wa_link, "_blank", "noopener");
    try { await api.post(`/events/${eventId}/promemoria-whatsapp/${r.id}`); toast.success("Promemoria WhatsApp segnato come inviato"); load(); }
    catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div data-testid="whatsapp-reminder-panel">
      <p className="text-sm text-[#736B63] mb-6">Invitati confermati con telefono ma senza email (o con promemoria email non riuscito). Il testo si modifica nella scheda «Testi invito» → «Promemoria WhatsApp».</p>
      {rows === null ? <div className="eyebrow">Caricamento…</div> : rows.length === 0 ? <Empty text="Nessun invitato da avvisare su WhatsApp." testId="whatsapp-reminder-empty" /> : (
        <div className="card-lux overflow-x-auto">
          <table className="w-full text-sm min-w-[760px]" data-testid="whatsapp-reminder-table">
            <thead><tr className="text-left">{["Ospite", "Telefono", "Sessione", "Motivo", "Promemoria WhatsApp", ""].map((h) => <th key={h} className="py-3 px-4 eyebrow font-semibold">{h}</th>)}</tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className="border-t border-[#EBE3D7]" data-testid={`whatsapp-reminder-row-${r.alt_code}`}>
                  <td className="py-4 px-4 font-medium">{r.nome} {r.cognome}</td>
                  <td className="py-4 px-4">{r.telefono}</td>
                  <td className="py-4 px-4 text-xs">{r.sessione || "—"}</td>
                  <td className="py-4 px-4 text-xs text-[#92400E]">{r.motivo}</td>
                  <td className="py-4 px-4 text-xs" data-testid={`whatsapp-reminder-sent-${r.alt_code}`}>{r.promemoria_whatsapp_at ? <span className="text-[#065F46]">Promemoria WhatsApp inviato · {fmtDateTime(r.promemoria_whatsapp_at)}</span> : "Da inviare"}</td>
                  <td className="py-4 px-4"><button className="btn-outline btn-sm" onClick={() => send(r)} data-testid={`whatsapp-reminder-button-${r.alt_code}`}><MessageCircle size={12} />{r.promemoria_whatsapp_at ? "Invia di nuovo" : "WhatsApp"}</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
