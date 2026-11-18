import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { KeyRound, LayoutGrid, LogOut, QrCode, Search } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { api, errMsg } from "@/lib/api";
import { fmtDateTime, INVITO_STATI } from "@/lib/format";
import { Brand } from "@/components/AdminLayout";
import QrScanner from "@/components/checkin/QrScanner";
import ResultBanner from "@/components/checkin/ResultBanner";

const TABS = [["qr", "Scansiona QR", QrCode], ["codice", "Codice", KeyRound], ["ricerca", "Cerca nome", Search]];

const NameSearch = ({ eventId, onRegister, version }) => {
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
            {r.stato === "entrato"
              ? <span className="text-[10px] uppercase tracking-[0.14em] font-semibold text-[#92400E]" data-testid={`checkin-already-entered-${r.alt_code}`}>Già entrato</span>
              : <button onClick={() => onRegister(r.id)} className="btn-primary btn-sm py-3" data-testid={`checkin-register-button-${r.alt_code}`}>Registra ingresso</button>}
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
  const bannerRef = useRef();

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

  const submit = useCallback(async (payload) => {
    if (!eventId) return toast.error("Seleziona un evento");
    setBusy(true);
    try {
      const { data } = await api.post("/checkin", { event_id: eventId, ...payload });
      setResult({ ...data, key: Date.now() });
      setStats(data.stats);
      navigator.vibrate?.(data.esito === "valido" ? 80 : [60, 60, 60]);
      setTimeout(() => bannerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  }, [eventId]);

  const submitCode = (e) => {
    e.preventDefault();
    if (!code.trim()) return;
    submit({ valore: code.trim(), metodo: "codice" });
    setCode("");
  };

  return (
    <div className="min-h-screen bg-[#FAF8F5]" data-testid="checkin-page">
      <header className="sticky top-0 z-20 bg-[#FAF8F5]/90 backdrop-blur-xl border-b border-[#EBE3D7]">
        <div className="max-w-xl mx-auto px-4 h-16 flex items-center justify-between gap-3">
          <Brand small />
          <div className="flex items-center gap-1">
            {user?.role === "admin" && <Link to="/" className="btn-ghost btn-sm" data-testid="checkin-admin-link"><LayoutGrid size={14} /><span className="hidden sm:inline">Pannello</span></Link>}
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
        <div className="bg-[#141311] text-[#FAF8F5] px-5 py-5 flex items-center justify-between gap-3" data-testid="checkin-counter">
          <span className="hidden sm:inline text-[10px] uppercase tracking-[0.24em] text-[#D9C291]">Presenze</span>
          <span className="font-display text-2xl sm:text-4xl whitespace-nowrap mx-auto sm:mx-0" data-testid="checkin-counter-text">Entrati: {stats?.entrati ?? 0} / Confermati: {stats?.confermati ?? 0}</span>
        </div>
        <div ref={bannerRef} className="scroll-mt-20"><ResultBanner result={result} onDismiss={() => setResult(null)} onAuthorize={() => submit({ invitation_id: result.invitation_id, metodo: "autorizzazione", forza: true })} /></div>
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
        {tab === "ricerca" && eventId && <NameSearch eventId={eventId} version={result?.key} onRegister={(id) => submit({ invitation_id: id, metodo: "ricerca" })} />}
      </main>
    </div>
  );
}
