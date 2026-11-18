import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus, X } from "lucide-react";
import { Switch } from "@/components/ui/switch";
import { api, errMsg } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import { Empty } from "@/components/ui-atelier";

const PointsEditor = ({ ev, onChange }) => {
  const [punti, setPunti] = useState(ev.punti_accesso || []);
  const [checkout, setCheckout] = useState(!!ev.checkout_attivo);
  const [nuovo, setNuovo] = useState("");
  const add = () => { const v = nuovo.trim(); if (v && !punti.includes(v)) setPunti([...punti, v]); setNuovo(""); };
  const save = async () => {
    try { await api.put(`/events/${ev.id}/accesso`, { punti_accesso: punti, checkout_attivo: checkout }); toast.success("Impostazioni di accesso salvate"); onChange(); }
    catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="card-lux p-6 sm:p-8 space-y-6" data-testid="access-settings">
      <div>
        <p className="eyebrow mb-3">Punti di accesso</p>
        <div className="flex flex-wrap gap-2 mb-3" data-testid="access-points-list">
          {punti.length === 0 && <span className="text-sm text-[#8C8379]">Nessun punto definito: il check-in non chiederà il punto di accesso.</span>}
          {punti.map((p) => (
            <span key={p} className="inline-flex items-center gap-2 border border-[#DDD2C1] bg-white px-3 py-2 text-sm" data-testid={`access-point-${p}`}>
              {p}<button onClick={() => setPunti(punti.filter((x) => x !== p))} aria-label={`Rimuovi ${p}`} data-testid={`access-point-remove-${p}`}><X size={12} /></button>
            </span>
          ))}
        </div>
        <div className="flex gap-2 max-w-md">
          <input value={nuovo} onChange={(e) => setNuovo(e.target.value)} onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), add())} placeholder="Es. Ingresso VIP" className="input-lux" data-testid="access-point-input" />
          <button className="btn-outline" onClick={add} data-testid="access-point-add-button"><Plus size={13} />Aggiungi</button>
        </div>
      </div>
      <label className="flex items-center gap-3 text-sm"><Switch checked={checkout} onCheckedChange={setCheckout} data-testid="checkout-toggle" />Abilita modalità check-out (registrazione uscite)</label>
      <button className="btn-primary" onClick={save} data-testid="access-settings-save-button">Salva impostazioni</button>
    </div>
  );
};

const Anomalies = ({ eventId }) => {
  const [rows, setRows] = useState(null);
  useEffect(() => { api.get(`/events/${eventId}/anomalie`).then((r) => setRows(r.data)); }, [eventId]);
  return (
    <div data-testid="anomalies-section">
      <p className="font-display text-2xl mb-4">Anomalie segnalate</p>
      {rows === null ? <div className="eyebrow">Caricamento…</div> : rows.length === 0 ? <Empty text="Nessuna anomalia segnalata." testId="anomalies-empty" /> : (
        <ul className="card-lux divide-y divide-[#EBE3D7]" data-testid="anomalies-list">
          {rows.map((a) => (
            <li key={a.id} className="p-5" data-testid={`anomaly-${a.id}`}>
              <div className="flex flex-wrap items-center gap-3 mb-1">
                <span className="text-[10px] uppercase tracking-[0.14em] font-semibold text-[#991B1B]">{a.tipo_label}</span>
                <span className="text-xs text-[#8C8379]">{fmtDateTime(a.at)} · {a.operatore}{a.ospite ? ` · ${a.ospite}` : ""}</span>
              </div>
              {a.testo && <p className="text-sm">{a.testo}</p>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default function AccessPanel({ ev, onChange }) {
  return (
    <div className="grid xl:grid-cols-2 gap-10" data-testid="access-panel">
      <PointsEditor ev={ev} onChange={onChange} />
      <Anomalies eventId={ev.id} />
    </div>
  );
}
