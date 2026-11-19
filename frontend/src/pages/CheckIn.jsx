import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { AlertOctagon, KeyRound, LayoutGrid, LogIn, LogOut, QrCode, Search, StickyNote, UserPlus } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { api, errMsg } from "@/lib/api";
import { fmtDateTime, INVITO_STATI } from "@/lib/format";
import { Brand } from "@/components/AdminLayout";
import { ImpersonationBanner, TenantSwitcher } from "@/components/TenantSwitcher";
import { ChangePasswordButton } from "@/components/ChangePasswordDialog";
import QrScanner from "@/components/checkin/QrScanner";
import ResultBanner from "@/components/checkin/ResultBanner";
import { AnomalyDialog, NoteDialog, UnlistedDialog } from "@/components/checkin/CheckinDialogs";

const TABS = [["qr", "Scansiona QR", QrCode], ["codice", "Codice", KeyRound], ["ricerca", "Cerca nome", Search]];

const NameSearch = ({ eventId, onRegister, version, modalita }) => {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState([]);
  useEffect(() => {
    const t = setTimeout(() => api.get(`/checkin/events/${eventId}/search`, { params: { q } }).then((r) => setRows(r.data)), 200);
    return () => clearTimeout(t);
  }, [q, eventId, version]);
  return (
    <div>
      <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Nome o cognome dell'ospite" className="input-lux text-lg py-4" data-testid="checkin-search-input" />
      <div className="mt-4 divide-y divide-[#EBE3D7] border border-[#EBE3D7] bg-white">
        {q.trim().length >= 2 && rows.length === 0 && <div className="p-5 text-sm text-[#8C8379]" data-testid="checkin-search-empty">Nessun invitato trovato</div>}
        {rows.map((r) => (
          <div key={r.id} className="flex items-center gap-3 p-4" data-testid={`checkin-search-result-${r.alt_code}`}>
            <div className="flex-1 min-w-0">
              <div className="font-medium truncate">{r.nome} {r.cognome}</div>
              <div className="text-xs text-[#8C8379]">{INVITO_STATI[r.stato]}{r.sessione ? ` · ${r.sessione}` : ""}{r.accompagnatori ? ` · +${r.accompagnatori}` : ""}{r.entrato_at ? ` · ${fmtDateTime(r.entrato_at)}` : ""}</div>
            </div>
            {modalita === "uscita"
              ? <button onClick={() => onRegister(r.id)} className="btn-outline btn-sm py-3" data-testid={`checkin-checkout-button-${r.alt_code}`}>Registra uscita</button>
              : r.stato === "entrato" && !r.uscito_at
              ? <span className="text-[10px] uppercase tracking-[0.14em] font-semibold text-[#92400E]" data-testid={`checkin-already-entered-${r.alt_code}`}>Già entrato</span>
              : <button onClick={() => onRegister(r.id)} className="btn-primary btn-sm py-3" data-testid={`checkin-register-button-${r.alt_code}`}>{r.uscito_at ? "Registra rientro" : "Registra ingresso"}</button>}
          </div>
        ))}
      </div>
    </div>
  );
};

export default function CheckIn() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [events, setEvents] = useState([]);
  const [eventId, setEventId] = useState(params.get("evento") || localStorage.getItem("as_checkin_event") || "");
  const [stats, setStats] = useState(null);
  const [tab, setTab] = useState("qr");
  const [code, setCode] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [punto, setPunto] = useState("");
  const [modalita, setModalita] = useState("ingresso");
  const [noteTarget, setNoteTarget] = useState(null);
  const [anomalyTarget, setAnomalyTarget] = useState(null);
  const [unlistedOpen, setUnlistedOpen] = useState(false);
  const bannerRef = useRef();
  const cur = events.find((e) => e.id === eventId);
  const punti = cur?.punti_accesso || [];

  useEffect(() => {
    if (!cur) return;
    const saved = localStorage.getItem(`as_checkin_punto_${cur.id}`);
    setPunto(cur.punti_accesso.includes(saved) ? saved : cur.punti_accesso[0] || "");
    if (!cur.checkout_attivo) setModalita("ingresso");
  }, [cur]);
  const choosePunto = (v) => { setPunto(v); localStorage.setItem(`as_checkin_punto_${eventId}`, v); };

  useEffect(() => {
    api.get("/checkin/events").then(({ data }) => {
      setEvents(data);
      setEventId((cur) => (data.some((e) => e.id === cur) ? cur : data.find((e) => e.stato === "evento_aperto")?.id || data[0]?.id || ""));
    });
  }, []);
  useEffect(() => {
    if (!eventId) return;
    localStorage.setItem("as_checkin_event", eventId);
    setResult(null);
    api.get(`/checkin/events/${eventId}/stats`).then((r) => setStats(r.data));
  }, [eventId]);

  const showResult = (data) => {
    setResult({ ...data, key: Date.now() });
    setStats(data.stats);
    navigator.vibrate?.(["valido", "uscita_registrata"].includes(data.esito) ? 80 : [60, 60, 60]);
    setTimeout(() => bannerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  };

  const submit = useCallback(async (payload) => {
    if (!eventId) return toast.error("Seleziona un evento");
    setBusy(true);
    try {
      const { data } = await api.post("/checkin", { event_id: eventId, modalita, punto_accesso: punto || null, ...payload });
      showResult(data);
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  }, [eventId, modalita, punto]);

  const submitCode = (e) => {
    e.preventDefault();
    if (!code.trim()) return;
    submit({ valore: code.trim(), metodo: "codice" });
    setCode("");
  };

  return (
    <div className="min-h-screen bg-[#FAF8F5]" data-testid="checkin-page">
      <ImpersonationBanner />
      <header className="sticky top-0 z-20 bg-[#FAF8F5]/90 backdrop-blur-xl border-b border-[#EBE3D7]">
        <div className="max-w-xl mx-auto px-4 h-16 flex items-center justify-between gap-3">
          <Brand small />
          <div className="flex items-center gap-1">
            <TenantSwitcher />
            {user?.role === "admin" && <Link to="/eventi" className="btn-ghost btn-sm" data-testid="checkin-admin-link"><LayoutGrid size={14} /><span className="hidden sm:inline">Pannello</span></Link>}
            <ChangePasswordButton className="btn-ghost btn-sm" label={false} testId="checkin-change-password-button" />
            <button onClick={() => { logout(); navigate("/login"); }} className="btn-ghost btn-sm" data-testid="checkin-logout-button"><LogOut size={14} /><span className="hidden sm:inline">Esci</span></button>
          </div>
        </div>
      </header>
      <main className="max-w-xl mx-auto px-4 py-6 space-y-5">
        <div>
          <p className="eyebrow mb-2">Evento</p>
          <select value={eventId} onChange={(e) => setEventId(e.target.value)} className="input-lux text-base py-4 font-medium" data-testid="checkin-event-select">
            {events.length === 0 && <option value="">Nessun evento disponibile</option>}
            {events.map((e) => <option key={e.id} value={e.id}>{e.nome} · {fmtDateTime(e.data_inizio).slice(0, 10)}</option>)}
          </select>
        </div>
        {(punti.length > 0 || cur?.checkout_attivo) && (
          <div className="grid gap-3 sm:grid-cols-2">
            {punti.length > 0 && (
              <label><span className="eyebrow block mb-2">Punto di accesso</span>
                <select value={punto} onChange={(e) => choosePunto(e.target.value)} className="input-lux py-3" data-testid="checkin-access-point-select">
                  {punti.map((p) => <option key={p} value={p}>{p}</option>)}
                </select></label>
            )}
            {cur?.checkout_attivo && (
              <div><span className="eyebrow block mb-2">Modalità</span>
                <div className="grid grid-cols-2 border border-[#DDD2C1]" data-testid="checkin-mode-toggle">
                  {[["ingresso", "Ingresso", LogIn], ["uscita", "Check-out", LogOut]].map(([k, label, Icon]) => (
                    <button key={k} onClick={() => { setModalita(k); setResult(null); }} data-testid={`checkin-mode-${k}`}
                      className={`py-3 flex items-center justify-center gap-2 text-[11px] uppercase tracking-[0.16em] ${modalita === k ? "bg-[#1A1816] text-[#FAF8F5]" : "bg-white text-[#57514A]"}`}><Icon size={14} />{label}</button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
        <div className="bg-[#141311] text-[#FAF8F5] px-5 py-5 flex flex-col sm:flex-row items-center justify-between gap-1 sm:gap-3" data-testid="checkin-counter">
          <span className="hidden sm:inline text-[10px] uppercase tracking-[0.24em] text-[#D9C291]">{modalita === "uscita" ? "Check-out" : "Presenze"}</span>
          <span className="font-display text-2xl sm:text-4xl whitespace-nowrap" data-testid="checkin-counter-text">Entrati: {stats?.entrati ?? 0} / Confermati: {stats?.confermati ?? 0}</span>
          {cur?.checkout_attivo && <span className="text-xs uppercase tracking-[0.18em] text-[#D9C291]" data-testid="checkin-counter-presenti">In sala: {stats?.presenti ?? 0}</span>}
        </div>
        <div ref={bannerRef} className="scroll-mt-20"><ResultBanner result={result} onDismiss={() => setResult(null)} onAuthorize={() => submit({ invitation_id: result.invitation_id, metodo: "autorizzazione", forza: true })} /></div>
        {result?.invitation_id && result?.ospite && (
          <div className="grid grid-cols-2 gap-3" data-testid="checkin-result-actions">
            <button className="btn-outline py-3" onClick={() => setNoteTarget(result)} data-testid="checkin-add-note-button"><StickyNote size={14} />Aggiungi nota</button>
            <button className="btn-outline py-3" onClick={() => setAnomalyTarget(result)} data-testid="checkin-result-anomaly-button"><AlertOctagon size={14} />Segnala anomalia</button>
          </div>
        )}
        <div className="grid grid-cols-3 border border-[#DDD2C1]" role="tablist">
          {TABS.map(([k, label, Icon]) => (
            <button key={k} role="tab" onClick={() => setTab(k)} data-testid={`checkin-tab-${k}`}
              className={`py-4 flex flex-col items-center gap-1.5 text-[10px] uppercase tracking-[0.16em] ${tab === k ? "bg-[#1A1816] text-[#FAF8F5]" : "bg-white text-[#57514A]"}`}>
              <Icon size={18} />{label}
            </button>
          ))}
        </div>
        {tab === "qr" && <QrScanner onScan={(text) => submit({ valore: text, metodo: "qr" })} />}
        {tab === "codice" && (
          <form onSubmit={submitCode} className="space-y-3" data-testid="checkin-code-form">
            <input value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} placeholder="ES. K7M2Q9X" autoCapitalize="characters" autoComplete="off" maxLength={64}
              className="input-lux font-code text-2xl tracking-[0.3em] text-center py-5" data-testid="checkin-code-input" />
            <button type="submit" disabled={busy || !code.trim()} className="btn-primary w-full py-5 text-sm" data-testid="checkin-submit-button">{busy ? "Verifica…" : "Verifica codice"}</button>
          </form>
        )}
        {tab === "ricerca" && eventId && <NameSearch eventId={eventId} version={result?.key} modalita={modalita} onRegister={(id) => submit({ invitation_id: id, metodo: "ricerca" })} />}
        <div className="flex flex-wrap gap-3 pt-4 border-t border-[#EBE3D7]">
          {user?.puo_fuori_lista && modalita === "ingresso" && (
            <button className="btn-gold flex-1 py-4" onClick={() => setUnlistedOpen(true)} disabled={!eventId} data-testid="checkin-unlisted-button"><UserPlus size={14} />Registra ospite fuori lista</button>
          )}
          <button className="btn-ghost flex-1 py-4" onClick={() => setAnomalyTarget({})} disabled={!eventId} data-testid="checkin-anomaly-button"><AlertOctagon size={14} />Segnala anomalia</button>
        </div>
      </main>
      <NoteDialog target={noteTarget} onClose={() => setNoteTarget(null)} />
      <AnomalyDialog target={anomalyTarget} eventId={eventId} onClose={() => setAnomalyTarget(null)} />
      <UnlistedDialog open={unlistedOpen} onOpenChange={setUnlistedOpen} eventId={eventId} punto={punto} onDone={showResult} />
    </div>
  );
}
