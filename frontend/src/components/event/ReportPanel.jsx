import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "@/lib/api";
import { fmtPct, FU_TIPI } from "@/lib/format";
import { NSelect } from "@/components/ui-atelier";

const CARDS = [["invitati", "Invitati"], ["inviati_email", "Inviati email"], ["inviati_whatsapp", "Inviati WhatsApp"], ["aperture_email", "Email aperte"],
  ["click_email", "Click email"], ["confermati", "Confermati"], ["annullati", "Annullati"], ["in_attesa", "In lista d'attesa"], ["entrati", "Entrati"],
  ["mancata_partecipazione", "Mancata partecipazione"], ["fuori_lista", "Fuori lista"], ["presenti", "Presenti in sala"], ["tasso_partecipazione", "Partecipazione"]];

const Breakdown = ({ label, rows, dim }) => (
  <div className="card-lux overflow-x-auto" data-testid={`report-breakdown-${dim}`}>
    <p className="font-display text-xl px-5 pt-5">Per {label.toLowerCase()}</p>
    <table className="w-full text-sm min-w-[520px] mt-2">
      <thead><tr className="text-left">{[label, "Invitati", "Confermati", "Entrati", "Mancata part.", "Fuori lista", "Part. %"].map((h) => <th key={h} className="py-2 px-5 eyebrow font-semibold">{h}</th>)}</tr></thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.chiave} className="border-t border-[#EBE3D7]" data-testid={`report-row-${dim}-${r.chiave}`}>
            <td className="py-3 px-5 font-medium">{r.chiave}</td><td className="py-3 px-5">{r.invitati}</td><td className="py-3 px-5">{r.confermati}</td>
            <td className="py-3 px-5">{r.entrati}</td><td className="py-3 px-5">{r.mancata_partecipazione}</td><td className="py-3 px-5">{r.fuori_lista}</td>
            <td className="py-3 px-5">{fmtPct(r.tasso_partecipazione)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

const SegmentFollowUp = ({ eventId, segmenti }) => {
  const [seg, setSeg] = useState("mancata_partecipazione");
  const [tipo, setTipo] = useState("chiamata");
  const [busy, setBusy] = useState(false);
  const opts = Object.fromEntries(Object.entries(segmenti).map(([k, v]) => [k, `${v.label} (${v.count})`]));
  const create = async () => {
    setBusy(true);
    try { const { data } = await api.post(`/events/${eventId}/followup`, { segmento: seg, tipo }); toast.success(data.message); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <div className="card-lux p-6 sm:p-8 flex flex-col lg:flex-row lg:items-end gap-4" data-testid="report-segment-followup">
      <div className="flex-1"><p className="font-display text-2xl mb-1">Crea follow-up da segmento</p><p className="text-sm text-[#736B63]">Un'attività «da contattare» per ogni contatto del segmento (saltati quelli già in attesa).</p></div>
      <label className="min-w-[260px]"><span className="eyebrow block mb-2">Segmento</span><NSelect value={seg} onChange={setSeg} options={opts} testId="report-segment-select" /></label>
      <label className="min-w-[180px]"><span className="eyebrow block mb-2">Tipo</span><NSelect value={tipo} onChange={setTipo} options={FU_TIPI} testId="report-followup-type-select" /></label>
      <button className="btn-primary" onClick={create} disabled={busy || !segmenti[seg]?.count} data-testid="report-create-followup-button">{busy ? "Creazione…" : "Crea follow-up"}</button>
    </div>
  );
};

export default function ReportPanel({ eventId }) {
  const [r, setR] = useState(null);
  useEffect(() => { api.get(`/events/${eventId}/report`).then((res) => setR(res.data)); }, [eventId]);
  if (!r) return <div className="eyebrow">Caricamento…</div>;
  return (
    <div className="space-y-10" data-testid="report-panel">
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 border border-[#EBE3D7] bg-white">
        {CARDS.map(([k, label]) => (
          <div key={k} className="p-5 border-[#EBE3D7] border-b border-r">
            <div className="eyebrow mb-2">{label}</div>
            <div className="font-display text-4xl font-normal" data-testid={`report-counter-${k}`}>{k === "tasso_partecipazione" ? fmtPct(r.counters[k]) : r.counters[k]}</div>
          </div>
        ))}
      </div>
      <p className="text-xs text-[#8C8379] -mt-6">Partecipazione = entrati in lista / confermati. Mancata partecipazione = confermati non entrati. Gli ospiti fuori lista sono conteggiati negli entrati ma non tra gli invitati.</p>
      <SegmentFollowUp eventId={eventId} segmenti={r.segmenti} />
      <div className="grid xl:grid-cols-2 gap-6">
        {Object.entries(r.dimensioni).map(([dim, label]) => <Breakdown key={dim} dim={dim} label={label} rows={r.breakdown[dim]} />)}
      </div>
    </div>
  );
}
