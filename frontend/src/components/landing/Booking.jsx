import { useEffect, useState } from "react";
import { Hourglass } from "lucide-react";
import { fmtDateTime } from "@/lib/format";

const Companions = ({ value, onChange }) => (
  <div className="grid grid-cols-6 gap-2" data-testid="landing-companions-selector">
    {[0, 1, 2, 3, 4, 5].map((n) => (
      <button key={n} type="button" onClick={() => onChange(n)} data-testid={`landing-companions-${n}`}
        className={`py-3 border text-lg font-display ${value === n ? "bg-[#1A1816] text-[#FAF8F5] border-[#1A1816]" : "bg-white border-[#DDD2C1]"}`}>{n}</button>
    ))}
  </div>
);

const SessionPicker = ({ sessions, value, onChange }) => (
  <div className="space-y-2" data-testid="landing-session-picker">
    {sessions.map((s) => {
      const full = s.posti_disponibili === 0;
      return (
        <button key={s.id} type="button" onClick={() => onChange(s.id)} data-testid={`landing-session-option-${s.id}`}
          className={`w-full text-left px-4 py-3 border flex items-center justify-between gap-3 ${value === s.id ? "border-[#1A1816] bg-white" : "border-[#DDD2C1] bg-white/60"}`}>
          <span><span className="block font-medium">{s.nome}</span><span className="text-xs text-[#57514A]">{s.label.split(" · ")[1]}</span></span>
          <span className={`text-[10px] uppercase tracking-[0.14em] ${full ? "text-[#991B1B]" : "text-[#8C7A5B]"}`}>
            {full ? "Al completo" : s.posti_disponibili == null ? "Disponibile" : `${s.posti_disponibili} posti`}
          </span>
        </button>
      );
    })}
  </div>
);

export default function Booking({ data, post }) {
  const [editing, setEditing] = useState(false);
  const [acc, setAcc] = useState(data.accompagnatori || 0);
  const [sid, setSid] = useState(data.session_id || "");
  const [error, setError] = useState("");
  const [canWait, setCanWait] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => { setAcc(data.accompagnatori || 0); setSid(data.session_id || ""); }, [data.accompagnatori, data.session_id]);

  const run = async (path, body) => {
    setBusy(true); setError("");
    const res = await post(path, body);
    setBusy(false);
    if (res.ok) { setEditing(false); setCanWait(false); return; }
    setError(res.message);
    setCanWait(!!res.detail?.waitlist);
  };
  const confirm = () => {
    if (data.sessioni.length && !sid) { setError("Seleziona una sessione"); return; }
    run("confirm", { accompagnatori: acc, session_id: sid || null });
  };

  const offer = data.offerta_scadenza;
  const showForm = data.can_confirm && (data.stato !== "confermato" || editing) && (data.stato !== "in_attesa" || offer || editing);
  return (
    <div className="space-y-5">
      {data.stato === "confermato" && !editing && (
        <p className="text-sm text-center text-[#57514A]" data-testid="landing-confirmed-companions">
          {data.accompagnatori ? `Con ${data.accompagnatori} accompagnator${data.accompagnatori === 1 ? "e" : "i"}` : "Senza accompagnatori"}
        </p>
      )}
      {data.stato === "in_attesa" && (
        <div className="border border-[#E6D7B8] bg-[#F9F5EC] p-5 text-sm" data-testid="landing-waitlist-card">
          <div className="flex items-center gap-2 font-medium mb-1"><Hourglass size={15} className="text-[#B89758]" />Lista d'attesa · posizione {data.posizione_attesa}</div>
          {offer ? <p data-testid="landing-offer-message">Si è liberato un posto! È riservato per Lei fino al {fmtDateTime(offer)}: confermi qui sotto.</p>
            : <p className="text-[#57514A]">La avviseremo via email non appena si libera un posto.</p>}
        </div>
      )}
      {showForm && (
        <div className="space-y-4" data-testid="landing-confirm-form">
          {data.sessioni.length > 0 && <><p className="eyebrow">Scelga la sessione</p><SessionPicker sessions={data.sessioni} value={sid} onChange={setSid} /></>}
          <p className="eyebrow">Accompagnatori</p>
          <Companions value={acc} onChange={setAcc} />
          <button onClick={confirm} disabled={busy} className="btn-primary w-full py-5 text-sm" data-testid="landing-confirm-button">
            {editing ? "Salva modifiche" : offer ? "Conferma il posto" : "Conferma partecipazione"}
          </button>
          {editing && <button onClick={() => setEditing(false)} className="btn-ghost w-full" data-testid="landing-edit-cancel">Annulla modifica</button>}
        </div>
      )}
      {error && <div className="border-l-2 border-[#EF4444] bg-[#FEF2F2] px-4 py-3 text-sm text-[#991B1B]" data-testid="landing-error">{error}</div>}
      {canWait && (
        <button onClick={() => run("waitlist", { accompagnatori: acc, session_id: sid || null })} disabled={busy} className="btn-gold w-full py-4" data-testid="landing-waitlist-button">
          Mettimi in lista d'attesa
        </button>
      )}
      {data.stato === "confermato" && data.can_confirm && !editing && (
        <button onClick={() => setEditing(true)} className="btn-outline w-full py-4" data-testid="landing-modify-button">Modifica prenotazione</button>
      )}
      {data.can_cancel && !editing && (
        <button onClick={() => run("cancel")} disabled={busy} className="btn-ghost w-full py-3" data-testid="landing-decline-button">
          {data.stato === "in_attesa" ? "Esci dalla lista d'attesa" : "Annulla partecipazione"}
        </button>
      )}
    </div>
  );
}
