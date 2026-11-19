import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Save, X } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Checkbox } from "@/components/ui/checkbox";
import { api, errMsg } from "@/lib/api";
import { CANALI, FONTI, fmtDate } from "@/lib/format";
import { NSelect } from "@/components/ui-atelier";
import DateField from "@/components/DateField";

const EMPTY = { q: "", tipo: "", sede: "", fonte: "", nozze_entro: "", lead_giorni: "", campagna_meta: "", collezione_interesse: "", provincia: "",
  regione: "", appuntamento: "", evento_precedente: "", fascia_valore: "", consenso_whatsapp: false, consenso_newsletter: false, lead_senza_appuntamento: false };
const opts = (arr) => Object.fromEntries((arr || []).map((s) => [s, s]));
const Chk = ({ label, checked, onChange, testId }) => (
  <label className="flex items-center gap-2 text-sm"><Checkbox checked={checked} onCheckedChange={(v) => onChange(!!v)} data-testid={testId} />{label}</label>
);

const Filters = ({ f, set, meta }) => (
  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
    <input value={f.q} onChange={(e) => set("q")(e.target.value)} placeholder="Cerca nome" className="input-lux col-span-2" data-testid="invitees-search-input" />
    <NSelect value={f.tipo} onChange={set("tipo")} options={{ cliente: "Cliente", lead: "Lead" }} placeholder="Tutti i tipi" testId="invitees-filter-tipo" />
    <NSelect value={f.sede} onChange={set("sede")} options={opts(meta.sedi)} placeholder="Tutte le sedi" testId="invitees-filter-sede" />
    <NSelect value={f.fonte} onChange={set("fonte")} options={FONTI} placeholder="Tutte le fonti" testId="invitees-filter-fonte" />
    <NSelect value={f.provincia} onChange={set("provincia")} options={opts(meta.province)} placeholder="Provincia" testId="invitees-filter-provincia" />
    <NSelect value={f.regione} onChange={set("regione")} options={opts(meta.regioni)} placeholder="Regione" testId="invitees-filter-regione" />
    <NSelect value={f.fascia_valore} onChange={set("fascia_valore")} options={opts(meta.fasce)} placeholder="Fascia valore" testId="invitees-filter-fascia" />
    <NSelect value={f.campagna_meta} onChange={set("campagna_meta")} options={opts(meta.campagne)} placeholder="Campagna Meta" testId="invitees-filter-campagna" />
    <NSelect value={f.collezione_interesse} onChange={set("collezione_interesse")} options={opts(meta.collezioni)} placeholder="Collezione" testId="invitees-filter-collezione" />
    <NSelect value={f.lead_giorni} onChange={set("lead_giorni")} options={{ 30: "Lead ultimi 30 gg", 60: "Lead ultimi 60 gg", 90: "Lead ultimi 90 gg" }} placeholder="Acquisizione lead" testId="invitees-filter-lead-giorni" />
    <NSelect value={f.appuntamento} onChange={set("appuntamento")} options={{ si: "Appuntamento effettuato", no: "Senza appuntamento" }} placeholder="Appuntamento" testId="invitees-filter-appuntamento" />
    <NSelect value={f.evento_precedente} onChange={set("evento_precedente")} options={Object.fromEntries((meta.eventi || []).map((e) => [e.id, `Presenti a: ${e.nome}`]))} placeholder="Precedente evento" testId="invitees-filter-evento-precedente" className="col-span-2" />
    <label className="col-span-2 flex items-center gap-2 text-sm"><span className="eyebrow whitespace-nowrap">Nozze entro</span>
      <DateField value={f.nozze_entro} onChange={set("nozze_entro")} testId="invitees-filter-nozze-entro" compact className="flex-1" /></label>
    <Chk label="Consenso WhatsApp" checked={f.consenso_whatsapp} onChange={set("consenso_whatsapp")} testId="invitees-filter-consenso-whatsapp" />
    <Chk label="Consenso newsletter" checked={f.consenso_newsletter} onChange={set("consenso_newsletter")} testId="invitees-filter-consenso-newsletter" />
    <Chk label="Lead senza appuntamento" checked={f.lead_senza_appuntamento} onChange={set("lead_senza_appuntamento")} testId="invitees-filter-lead-senza-appuntamento" />
  </div>
);

const Counter = ({ label, value, testId, tone }) => (
  <div className="bg-white border border-[#EBE3D7] p-4"><div className="eyebrow mb-1">{label}</div><div className={`font-display text-3xl ${tone || ""}`} data-testid={testId}>{value}</div></div>
);

function Preview({ eventId, ids, setIds, sessions, onDone }) {
  const [canale, setCanale] = useState("email");
  const [sid, setSid] = useState("");
  const [escludi, setEscludi] = useState(false);
  const [p, setP] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.post(`/events/${eventId}/invitations/preview`, { contact_ids: ids, canale }).then((r) => setP(r.data)); }, [eventId, ids, canale]);
  if (!p) return <div className="p-8 eyebrow">Analisi destinatari…</div>;
  const c = p.conteggi;
  const finali = p.contatti.filter((r) => !r.gia_invitato && !r.duplicato_di && !(escludi && r.senza_consenso)).length;
  const add = async () => {
    setBusy(true);
    try {
      const { data } = await api.post(`/events/${eventId}/invitations`, { contact_ids: ids, canale_preferito: canale, session_id: sid || null, escludi_senza_consenso: escludi });
      toast.success(data.message); onDone();
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <div className="px-6 sm:px-8 pb-8 space-y-5" data-testid="invitees-preview">
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <Counter label="Totale destinatari" value={c.totale} testId="preview-count-totale" />
        <Counter label="Duplicati" value={c.duplicati} testId="preview-count-duplicati" tone="text-[#92400E]" />
        <Counter label="Già invitati" value={c.gia_invitati} testId="preview-count-gia-invitati" tone="text-[#8C7A5B]" />
        <Counter label="Senza consenso" value={c.senza_consenso} testId="preview-count-senza-consenso" tone="text-[#991B1B]" />
      </div>
      <div className="grid sm:grid-cols-3 gap-3 items-center">
        <NSelect value={canale} onChange={setCanale} options={CANALI} testId="preview-channel-select" />
        {sessions.length > 0 ? <NSelect value={sid} onChange={setSid} options={Object.fromEntries(sessions.map((s) => [s.id, s.nome]))} placeholder="Nessuna sessione assegnata" testId="preview-session-select" /> : <span />}
        <Chk label="Escludi senza consenso" checked={escludi} onChange={setEscludi} testId="preview-exclude-no-consent" />
      </div>
      <div className="max-h-[34vh] overflow-y-auto border border-[#EBE3D7] bg-white">
        {p.contatti.map((r) => (
          <div key={r.id} className="flex items-center gap-3 px-4 py-2.5 border-b border-[#F5EFE6] last:border-0 text-sm" data-testid={`preview-row-${r.id}`}>
            <span className="flex-1">{r.nome} {r.cognome} <span className="text-xs text-[#8C8379]">{r.email || r.telefono || ""}</span></span>
            {r.gia_invitato && <span className="text-[10px] uppercase tracking-[0.12em] text-[#8C7A5B]">Già invitato</span>}
            {r.duplicato_di && <span className="text-[10px] uppercase tracking-[0.12em] text-[#92400E]" data-testid={`preview-duplicate-${r.id}`}>Duplicato di {r.duplicato_di}</span>}
            {r.senza_consenso && <span className="text-[10px] uppercase tracking-[0.12em] text-[#991B1B]">Senza consenso</span>}
            <button onClick={() => setIds(ids.filter((x) => x !== r.id))} className="text-[#8C8379] hover:text-[#1A1816]" title="Rimuovi" data-testid={`preview-remove-${r.id}`}><X size={14} /></button>
          </div>
        ))}
      </div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div data-testid="invitees-recipient-count"><span className="font-display text-3xl">{finali}</span> <span className="text-sm text-[#57514A]">{finali === 1 ? "invito da creare" : "inviti da creare"}</span>
          {c.gia_invitati > 0 && <div className="text-xs text-[#B89758]" data-testid="invitees-already-invited-note">{c.gia_invitati} già invitati esclusi</div>}</div>
        <button className="btn-primary" disabled={!finali || busy} onClick={add} data-testid="add-invitees-submit-button">{busy ? "Aggiunta…" : "Conferma e aggiungi"}</button>
      </div>
    </div>
  );
}

export default function InviteWizard({ eventId, sessions, open, onOpenChange, onAdded }) {
  const [f, setF] = useState(EMPTY);
  const [meta, setMeta] = useState({});
  const [clusters, setClusters] = useState([]);
  const [list, setList] = useState([]);
  const [sel, setSel] = useState([]);
  const [step, setStep] = useState(1);
  const [autoSelect, setAutoSelect] = useState(false);

  useEffect(() => { if (open) { api.get("/contacts/meta").then((r) => setMeta(r.data)); api.get("/clusters").then((r) => setClusters(r.data)); } else { setF(EMPTY); setSel([]); setStep(1); } }, [open]);
  useEffect(() => {
    if (!open) return undefined;
    const params = Object.fromEntries(Object.entries(f).filter(([, v]) => v !== "" && v !== false));
    const t = setTimeout(() => api.get(`/events/${eventId}/candidates`, { params }).then((r) => {
      setList(r.data);
      if (autoSelect) { setSel(r.data.map((c) => c.id)); setAutoSelect(false); }
    }), 200);
    return () => clearTimeout(t);
  }, [open, eventId, f, autoSelect]);

  const set = (k) => (v) => setF((p) => ({ ...p, [k]: v }));
  const toggle = (id) => setSel((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]));
  const applyCluster = (cid) => { const c = clusters.find((x) => x.id === cid); if (c) { setF({ ...EMPTY, ...c.filtri }); setAutoSelect(true); } };
  const saveCluster = async () => {
    const nome = window.prompt("Nome del cluster");
    if (!nome) return;
    try { const { data } = await api.post("/clusters", { nome, filtri: f }); setClusters([...clusters.filter((c) => c.id !== data.id), data]); toast.success(`Cluster «${data.nome}» salvato`); }
    catch (e) { toast.error(errMsg(e)); }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl rounded-none bg-[#FAF8F5] p-0 gap-0 max-h-[94vh] overflow-y-auto" data-testid="add-invitees-dialog">
        <DialogHeader className="p-6 sm:p-8 pb-4">
          <p className="eyebrow">Passo {step} di 2 · {step === 1 ? "Selezione" : "Verifica destinatari"}</p>
          <DialogTitle className="font-display text-3xl font-normal">Aggiungi invitati</DialogTitle>
          <DialogDescription className="text-sm text-[#736B63]">Filtra per cluster, seleziona, poi verifica duplicati, già invitati e consensi prima di confermare.</DialogDescription>
        </DialogHeader>
        {step === 2 ? <Preview eventId={eventId} ids={sel} setIds={setSel} sessions={sessions} onDone={() => { onAdded(); onOpenChange(false); }} /> : (
          <>
            <div className="px-6 sm:px-8 flex flex-wrap gap-3 items-center mb-4">
              <NSelect value="" onChange={applyCluster} options={Object.fromEntries(clusters.map((c) => [c.id, c.nome]))} placeholder="Applica cluster salvato…" testId="cluster-apply-select" className="sm:w-72" />
              <button className="btn-ghost btn-sm" onClick={saveCluster} data-testid="cluster-save-button"><Save size={13} />Salva filtri come cluster</button>
              <button className="btn-ghost btn-sm text-[#8C8379]" onClick={() => setF(EMPTY)} data-testid="invitees-reset-filters">Azzera filtri</button>
            </div>
            <div className="px-6 sm:px-8"><Filters f={f} set={set} meta={meta} /></div>
            <div className="px-6 sm:px-8 mt-5 flex items-center justify-between text-xs">
              <span className="text-[#8C8379]" data-testid="invitees-filter-count">{list.length} contatti trovati</span>
              <div className="flex gap-3">
                <button className="underline underline-offset-4" onClick={() => setSel([...new Set([...sel, ...list.map((c) => c.id)])])} data-testid="invitees-select-all-button">Seleziona tutti</button>
                <button className="underline underline-offset-4 text-[#8C8379]" onClick={() => setSel([])} data-testid="invitees-clear-button">Deseleziona</button>
              </div>
            </div>
            <div className="mx-6 sm:mx-8 mt-3 max-h-[34vh] overflow-y-auto border border-[#EBE3D7] bg-white">
              {list.map((c) => (
                <label key={c.id} className="flex items-center gap-4 px-4 py-3 border-b border-[#F5EFE6] last:border-0 cursor-pointer hover:bg-[#FAF8F5]" data-testid={`candidate-row-${c.id}`}>
                  <Checkbox checked={sel.includes(c.id)} onCheckedChange={() => toggle(c.id)} data-testid={`candidate-checkbox-${c.id}`} />
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium">{c.nome} {c.cognome}</div>
                    <div className="text-xs text-[#8C8379] truncate">{c.tipo === "cliente" ? "Cliente" : "Lead"} · {c.sede || "—"} {c.provincia ? `(${c.provincia})` : ""} · {FONTI[c.fonte]}{c.fascia_valore ? ` · ${c.fascia_valore}` : ""}{c.data_nozze ? ` · nozze ${fmtDate(c.data_nozze)}` : ""}</div>
                  </div>
                  {c.gia_invitato && <span className="text-[10px] uppercase tracking-[0.14em] text-[#B89758]">Già invitato</span>}
                </label>
              ))}
            </div>
            <div className="p-6 sm:p-8 flex items-center justify-between gap-4">
              <div data-testid="invitees-selected-count"><span className="font-display text-3xl">{sel.length}</span> <span className="text-sm text-[#57514A]">selezionati</span></div>
              <button className="btn-primary" disabled={!sel.length} onClick={() => setStep(2)} data-testid="invitees-next-button">Verifica destinatari</button>
            </div>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}
