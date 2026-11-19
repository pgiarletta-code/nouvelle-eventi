import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Check } from "lucide-react";
import { api, errMsg } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { Empty, NSelect, PageHeader } from "@/components/ui-atelier";
import PromptDialog from "@/components/PromptDialog";
import DateField from "@/components/DateField";

export const FuStato = ({ f }) => (
  <span className={`whitespace-nowrap inline-block text-[10px] uppercase tracking-[0.14em] font-semibold px-2 py-1 border ${f.stato === "fatto" ? "border-[#A7F3D0] text-[#065F46] bg-[#ECFDF5]" : "border-[#FCD34D] text-[#92400E] bg-[#FFFBEB]"}`}
    data-testid={`followup-status-${f.id}`}>{f.stato_label}</span>
);

export default function FollowUp() {
  const [meta, setMeta] = useState({ tipi: {}, stati: {}, eventi: {} });
  const [filters, setFilters] = useState({ event_id: "", stato: "da_contattare", tipo: "" });
  const [rows, setRows] = useState(null);
  const [doneTarget, setDoneTarget] = useState(null);
  const load = useCallback(() => api.get("/followups", { params: filters }).then((r) => setRows(r.data)), [filters]);
  useEffect(() => { api.get("/followups/meta").then((r) => setMeta(r.data)); }, []);
  useEffect(() => { load(); }, [load]);
  const done = async (esito) => {
    try { await api.patch(`/followups/${doneTarget.id}`, { stato: "fatto", esito }); toast.success("Attività segnata come fatta"); setDoneTarget(null); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  const set = (k) => (v) => setFilters((cur) => ({ ...cur, [k]: v }));
  const sendDigest = async () => {
    try { toast.success((await api.post("/followups/digest/invia")).data.message); } catch (e) { toast.error(errMsg(e)); }
  };
  const setScadenza = async (f, v) => {
    if ((f.data_scadenza || "") === v) return;
    try { await api.patch(`/followups/${f.id}`, { data_scadenza: v }); toast.success("Scadenza aggiornata"); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div data-testid="followup-page">
      <PageHeader eyebrow="Attività commerciali post-evento" title="Follow-up">
        <button className="btn-outline" onClick={sendDigest} data-testid="followup-send-digest-button">Invia riepilogo ora</button>
      </PageHeader>
      <div className="grid sm:grid-cols-3 gap-4 mb-8">
        <NSelect value={filters.event_id} onChange={set("event_id")} options={meta.eventi} placeholder="Tutti gli eventi" testId="followup-filter-event" />
        <NSelect value={filters.stato} onChange={set("stato")} options={meta.stati} placeholder="Tutti gli stati" testId="followup-filter-stato" />
        <NSelect value={filters.tipo} onChange={set("tipo")} options={meta.tipi} placeholder="Tutti i tipi" testId="followup-filter-tipo" />
      </div>
      {rows === null ? <div className="eyebrow">Caricamento…</div> : rows.length === 0 ? <Empty text="Nessuna attività con questi filtri." testId="followup-empty" /> : (
        <div className="card-lux overflow-x-auto">
          <table className="w-full text-sm min-w-[900px]" data-testid="followup-table">
            <thead><tr className="text-left">{["Contatto", "Evento", "Tipo", "Data", "Scadenza", "Esito / nota", "Stato", ""].map((h) => <th key={h} className="py-3 px-4 eyebrow font-semibold">{h}</th>)}</tr></thead>
            <tbody>
              {rows.map((f) => (
                <tr key={f.id} className="border-t border-[#EBE3D7] align-top" data-testid={`followup-row-${f.id}`}>
                  <td className="py-4 px-4"><Link to={`/contatti/${f.contact_id}`} className="font-medium hover:underline underline-offset-4">{f.contatto}</Link></td>
                  <td className="py-4 px-4 text-[#57514A]">{f.evento || "—"}</td>
                  <td className="py-4 px-4">{f.tipo_label}</td>
                  <td className="py-4 px-4 whitespace-nowrap">{f.data ? fmtDate(f.data) : "—"}</td>
                  <td className="py-4 px-4 whitespace-nowrap" data-testid={`followup-scadenza-${f.id}`}>
                    <DateField value={f.data_scadenza || ""} onChange={(v) => setScadenza(f, v)} testId={`followup-scadenza-input-${f.id}`} compact className="w-44" />
                    {f.scaduto && <span className="block text-[10px] uppercase tracking-[0.14em] font-semibold text-[#B91C1C] mt-1">Scaduto</span>}
                    {f.in_scadenza_oggi && <span className="block text-[10px] uppercase tracking-[0.14em] font-semibold text-[#92400E] mt-1">Oggi</span>}
                  </td>
                  <td className="py-4 px-4 max-w-[340px]">{f.esito && <div className="font-medium">{f.esito}</div>}<div className="text-xs text-[#736B63]">{f.nota}</div></td>
                  <td className="py-4 px-4"><FuStato f={f} /></td>
                  <td className="py-4 px-4">{f.stato !== "fatto" && <button className="btn-outline btn-sm" onClick={() => setDoneTarget(f)} data-testid={`followup-done-button-${f.id}`}><Check size={12} />Segna come fatto</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <PromptDialog open={!!doneTarget} title="Segna come fatto" description={doneTarget ? `${doneTarget.tipo_label} · ${doneTarget.contatto}` : ""}
        label="Esito (facoltativo)" initial={doneTarget?.esito || ""} submitLabel="Conferma" onSubmit={done} onClose={() => setDoneTarget(null)} testId="followup-done-dialog" />
    </div>
  );
}
