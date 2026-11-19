import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, assetUrl, errMsg, fieldErrors } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import { brandLogo, useBrand, usePublicBase } from "@/lib/brand";
import { PoweredBy } from "@/components/PlatformBrand";
import DateField from "@/components/DateField";

const EMPTY = { nome: "", cognome: "", email: "", telefono: "", data_nozze: "", sede: "", session_id: "", accompagnatori: 0,
  consenso_privacy: false, consenso_whatsapp: false, consenso_newsletter: false };

const Box = ({ label, error, children }) => (
  <label className="block"><span className="eyebrow block mb-1.5">{label}</span>{children}
    {error && <span className="block text-xs text-[#B91C1C] mt-1" data-testid={`iscrizione-error-${label}`}>{error}</span>}</label>
);

const Check = ({ checked, onChange, children, testId, error }) => (
  <label className={`flex items-start gap-3 text-sm ${error ? "text-[#B91C1C]" : "text-[#2C2926]"}`}>
    <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="mt-1 accent-[#1A1816] w-4 h-4" data-testid={testId} />
    <span>{children}</span>
  </label>
);

const Notice = ({ title, text, children, testId }) => (
  <div className="border border-[#EBE3D7] bg-[#F9F5EC] p-6 space-y-3" data-testid={testId}>
    <p className="font-display text-2xl">{title}</p>{text && <p className="text-sm text-[#57514A]">{text}</p>}{children}
  </div>
);

export default function Iscrizione() {
  const { codice } = useParams();
  const [qs] = useSearchParams();
  const navigate = useNavigate();
  const brand = useBrand();
  const base = usePublicBase();
  const utm = useMemo(() => ({ fonte: qs.get("fonte") || qs.get("utm_source") || "", campagna: qs.get("campagna") || qs.get("utm_campaign") || "" }), [qs]);
  const [info, setInfo] = useState(null);
  const [f, setF] = useState(EMPTY);
  const [errs, setErrs] = useState({});
  const [msg, setMsg] = useState("");
  const [state, setState] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get(`/public/iscrizione/${codice}`).then((r) => setInfo(r.data)).catch(() => setInfo({ notFound: true })); }, [codice]);
  const set = (k) => (v) => setF((c) => ({ ...c, [k]: v }));

  const submit = async (lista_attesa = false) => {
    setBusy(true); setErrs({}); setMsg("");
    try {
      const { data } = await api.post(`/public/iscrizione/${codice}`, { ...f, ...utm, data_nozze: f.data_nozze || null, session_id: f.session_id || null,
        accompagnatori: Number(f.accompagnatori) || 0, lista_attesa });
      navigate(`${base}/invito/${data.token}`);
    } catch (e) {
      const d = e.response?.data?.detail;
      if (d?.code === "gia_iscritto") setState("gia_iscritto");
      else if (d?.waitlist) setState("pieno");
      else if (d?.code === "chiuse") setInfo((i) => ({ ...i, aperta: false }));
      setErrs(fieldErrors(e)); setMsg(errMsg(e));
    } finally { setBusy(false); }
  };
  const resend = async () => {
    try { setMsg((await api.post(`/public/iscrizione/${codice}/reinvia`, { email: f.email, telefono: f.telefono })).data.message); setState("reinviato"); }
    catch (e) { setMsg(errMsg(e)); }
  };

  if (!info) return <div className="min-h-screen grid place-items-center eyebrow">Caricamento…</div>;
  const ev = info.evento;
  return (
    <div className="min-h-screen bg-[#FAF8F5] text-[#1A1816]" data-testid="iscrizione-page">
      <div className="max-w-xl mx-auto px-5 sm:px-8 py-10">
        <img src={brandLogo(brand)} alt={brand?.nome || "Atelier Signore"} className="h-8 w-auto max-w-[220px] object-contain mb-10" data-testid="iscrizione-logo" />
        {info.notFound ? <Notice title="Evento non trovato" testId="iscrizione-not-found" /> : (<>
          {ev.cover_url && <img src={assetUrl(ev.cover_url)} alt={ev.nome} className="w-full aspect-[16/9] object-cover mb-8" />}
          <p className="eyebrow text-[#B89758] mb-3">{ev.tipologia_label} · Iscrizione</p>
          <h1 className="font-display text-4xl sm:text-5xl font-normal leading-tight" data-testid="iscrizione-event-name">{ev.nome}</h1>
          <p className="text-sm text-[#57514A] mt-3 mb-10">{fmtDateTime(ev.data_inizio)} · {ev.sede}{ev.indirizzo ? `, ${ev.indirizzo}` : ""}</p>
          {!info.aperta ? <Notice title="Iscrizioni chiuse" text="Le iscrizioni a questo evento non sono al momento disponibili. Per informazioni contatti l'atelier." testId="iscrizione-closed" /> : (
            <form onSubmit={(e) => { e.preventDefault(); submit(); }} className="space-y-5" data-testid="iscrizione-form">
              <div className="grid sm:grid-cols-2 gap-4">
                <Box label="Nome *" error={errs.nome}><input value={f.nome} onChange={(e) => set("nome")(e.target.value)} className="input-lux" data-testid="iscrizione-nome-input" /></Box>
                <Box label="Cognome *" error={errs.cognome}><input value={f.cognome} onChange={(e) => set("cognome")(e.target.value)} className="input-lux" data-testid="iscrizione-cognome-input" /></Box>
              </div>
              <Box label="Email *" error={errs.email}><input type="email" value={f.email} onChange={(e) => set("email")(e.target.value)} className="input-lux" data-testid="iscrizione-email-input" /></Box>
              <Box label="Telefono" error={errs.telefono}><input type="tel" value={f.telefono} onChange={(e) => set("telefono")(e.target.value)} className="input-lux" data-testid="iscrizione-telefono-input" /></Box>
              <div className="grid sm:grid-cols-2 gap-4">
                <Box label="Data delle nozze" error={errs.data_nozze}><DateField value={f.data_nozze} onChange={set("data_nozze")} testId="iscrizione-data-nozze-input" /></Box>
                {info.sedi.length > 0 && <Box label="Sede preferita">
                  <select value={f.sede} onChange={(e) => set("sede")(e.target.value)} className="input-lux" data-testid="iscrizione-sede-select">
                    <option value="">Nessuna preferenza</option>{info.sedi.map((s) => <option key={s} value={s}>{s}</option>)}
                  </select></Box>}
              </div>
              {info.sessioni.length > 0 && (
                <Box label="Sessione *" error={errs.session_id}>
                  <div className="space-y-2" data-testid="iscrizione-sessions">
                    {info.sessioni.map((s) => (
                      <button type="button" key={s.id} onClick={() => set("session_id")(s.id)} data-testid={`iscrizione-session-${s.id}`}
                        className={`w-full text-left px-4 py-3 border flex justify-between gap-3 ${f.session_id === s.id ? "border-[#1A1816] bg-white" : "border-[#DDD2C1] bg-white/60"}`}>
                        <span>{s.label}</span><span className="text-xs text-[#8C8379] whitespace-nowrap">{s.posti_disponibili === null ? "" : s.posti_disponibili ? `${s.posti_disponibili} posti` : "Al completo"}</span>
                      </button>
                    ))}
                  </div></Box>
              )}
              <Box label="Accompagnatori" error={errs.accompagnatori}>
                <select value={f.accompagnatori} onChange={(e) => set("accompagnatori")(e.target.value)} className="input-lux" data-testid="iscrizione-accompagnatori-select">
                  {[0, 1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n === 0 ? "Nessuno" : n}</option>)}
                </select></Box>
              <div className="space-y-3 pt-2">
                <Check checked={f.consenso_privacy} onChange={set("consenso_privacy")} testId="iscrizione-privacy-checkbox" error={errs.consenso_privacy}>
                  Ho letto e accetto l'<Link to={`${base}/privacy`} target="_blank" className="underline underline-offset-4">informativa privacy</Link> *</Check>
                {errs.consenso_privacy && <p className="text-xs text-[#B91C1C] -mt-1 ml-7" data-testid="iscrizione-privacy-error">{errs.consenso_privacy}</p>}
                <Check checked={f.consenso_whatsapp} onChange={set("consenso_whatsapp")} testId="iscrizione-whatsapp-checkbox">Acconsento a essere contattata su WhatsApp</Check>
                <Check checked={f.consenso_newsletter} onChange={set("consenso_newsletter")} testId="iscrizione-newsletter-checkbox">Desidero ricevere la newsletter dell'atelier</Check>
              </div>
              {state === "gia_iscritto" && (
                <Notice title="Sei già iscritto a questo evento" text="Possiamo inviarLe di nuovo il link alla Sua pagina personale con il QR." testId="iscrizione-already">
                  <button type="button" className="btn-outline" onClick={resend} data-testid="iscrizione-resend-button">Reinvia il link personale</button>
                </Notice>
              )}
              {state === "pieno" && (
                <Notice title="Posti esauriti" text="Può iscriversi alla lista d'attesa: la avviseremo via email se si libera un posto." testId="iscrizione-full">
                  <button type="button" className="btn-gold" onClick={() => submit(true)} disabled={busy} data-testid="iscrizione-waitlist-button">Iscriviti alla lista d'attesa</button>
                </Notice>
              )}
              {msg && !["gia_iscritto", "pieno"].includes(state) && <p className="text-sm text-[#B91C1C]" data-testid="iscrizione-message">{msg}</p>}
              {state === "reinviato" && <p className="text-sm text-[#065F46]" data-testid="iscrizione-resend-message">{msg}</p>}
              <button type="submit" disabled={busy} className="btn-primary w-full py-4" data-testid="iscrizione-submit-button">{busy ? "Invio…" : "Conferma l'iscrizione"}</button>
            </form>
          )}
        </>)}
        <p className="text-[11px] text-[#8C8379] mt-12">{brand?.slug && brand.slug !== "atelier-signore" ? brand.nome : "Atelier Signore · Casagiove · Napoli"}</p>
        <PoweredBy className="mt-6" />
      </div>
    </div>
  );
}
