import { useEffect, useState } from "react";
import { toast } from "sonner";
import { FileSpreadsheet } from "lucide-react";
import { api, errMsg } from "@/lib/api";
import { downloadFile, fmtDate, fmtNum, fmtPct } from "@/lib/format";
import { PageHeader } from "@/components/ui-atelier";
import DateField from "@/components/DateField";

const cellVal = (k, v) => (k === "tasso_partecipazione" ? fmtPct(v) : fmtNum(v));

const MainTable = ({ d }) => (
  <div className="card-lux overflow-x-auto" data-testid="confronto-table">
    <table className="w-full text-sm min-w-[640px]">
      <thead><tr className="text-left"><th className="py-3 px-5 eyebrow font-semibold">Voce</th>
        {d.eventi.map((e) => <th key={e.id} className="py-3 px-5 align-bottom"><div className="font-display text-lg font-normal">{e.nome}</div><div className="text-xs text-[#8C8379] font-normal">{fmtDate(e.data_inizio)} · {e.sede}</div></th>)}</tr></thead>
      <tbody>
        {Object.entries(d.colonne).map(([k, label]) => (
          <tr key={k} className="border-t border-[#EBE3D7]">
            <td className="py-3 px-5 eyebrow">{label}</td>
            {d.eventi.map((e) => <td key={e.id} className="py-3 px-5 font-display text-2xl font-normal" data-testid={`confronto-${k}-${e.codice}`}>{cellVal(k, e.counters[k])}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

const DimTable = ({ d, dim, label }) => (
  <div className="card-lux overflow-x-auto" data-testid={`confronto-breakdown-${dim}`}>
    <p className="font-display text-xl px-5 pt-5">Per {label}</p>
    <table className="w-full text-sm min-w-[640px] mt-2">
      <thead><tr className="text-left"><th className="py-2 px-5 eyebrow font-semibold">{label}</th>{d.eventi.map((e) => <th key={e.id} className="py-2 px-5 eyebrow font-semibold">{e.codice}</th>)}</tr></thead>
      <tbody>
        {d.chiavi[dim].map((key) => (
          <tr key={key} className="border-t border-[#EBE3D7] align-top">
            <td className="py-3 px-5 font-medium">{key}</td>
            {d.eventi.map((e) => {
              const r = e.breakdown[dim].find((x) => x.chiave === key);
              return (
                <td key={e.id} className="py-3 px-5 text-xs leading-relaxed" data-testid={`confronto-${dim}-${key}-${e.codice}`}>
                  {r ? <>Invitati {fmtNum(r.invitati)} · Entrati {fmtNum(r.entrati)}<br />Mancata part. {fmtNum(r.mancata_partecipazione)} · <b>{fmtPct(r.tasso_partecipazione)}</b></> : <span className="text-[#B5ACA1]">—</span>}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

export default function Confronto() {
  const [events, setEvents] = useState([]);
  const [sel, setSel] = useState([]);
  const [range, setRange] = useState({ da: "", a: "" });
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.get("/events").then((r) => setEvents(r.data)); }, []);
  const params = () => (sel.length ? { ids: sel.join(",") } : { da: range.da, a: range.a });
  const run = async () => {
    setErr("");
    if (sel.length === 1 || (!sel.length && !range.da && !range.a)) { setD(null); return setErr("Seleziona almeno due eventi"); }
    try { setD((await api.get("/confronto", { params: params() })).data); } catch (e) { setD(null); setErr(errMsg(e)); }
  };
  const toggle = (id) => setSel((cur) => (cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id]));
  const exportXlsx = async () => {
    try { await downloadFile(api, `/confronto/export.xlsx?${new URLSearchParams(params())}`, "confronto-eventi.xlsx"); toast.success("Excel esportato"); }
    catch (e) { toast.error(errMsg(e, "Esportazione non riuscita")); }
  };
  return (
    <div data-testid="confronto-page">
      <PageHeader eyebrow="Analisi" title="Confronto eventi">
        {d && <button className="btn-outline" onClick={exportXlsx} data-testid="confronto-export-button"><FileSpreadsheet size={13} />Esporta Excel</button>}
      </PageHeader>
      <div className="card-lux p-6 sm:p-8 mb-10 grid lg:grid-cols-[1fr_320px] gap-8">
        <div>
          <p className="eyebrow mb-3">Seleziona gli eventi</p>
          <div className="flex flex-wrap gap-2" data-testid="confronto-event-list">
            {events.map((e) => (
              <button key={e.id} onClick={() => toggle(e.id)} data-testid={`confronto-event-${e.codice}`}
                className={`px-3 py-2 border text-sm text-left ${sel.includes(e.id) ? "bg-[#1A1816] text-[#FAF8F5] border-[#1A1816]" : "bg-white border-[#DDD2C1] hover:border-[#1A1816]"}`}>
                {e.nome}<span className="block text-[10px] uppercase tracking-[0.14em] opacity-70">{fmtDate(e.data_inizio)} · {e.codice}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="space-y-3">
          <p className="eyebrow">Oppure un intervallo di date</p>
          <DateField value={range.da} onChange={(v) => setRange((r) => ({ ...r, da: v }))} disabled={sel.length > 0} testId="confronto-da-input" />
          <DateField value={range.a} onChange={(v) => setRange((r) => ({ ...r, a: v }))} disabled={sel.length > 0} testId="confronto-a-input" />
          <button className="btn-primary w-full" onClick={run} data-testid="confronto-run-button">Confronta</button>
        </div>
      </div>
      {err && <p className="text-[#B91C1C] mb-8" data-testid="confronto-error">{err}</p>}
      {d && (
        <div className="space-y-8">
          <MainTable d={d} />
          <div className="grid xl:grid-cols-2 gap-6"><DimTable d={d} dim="canale" label="canale" /><DimTable d={d} dim="sede" label="sede" /></div>
          <p className="text-xs text-[#8C8379]">Stessi criteri del Report evento: partecipazione = entrati in lista / confermati; mancata partecipazione = confermati non entrati.</p>
        </div>
      )}
    </div>
  );
}
