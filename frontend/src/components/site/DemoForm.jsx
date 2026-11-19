import { useState } from "react";
import { CheckCircle2, Send } from "lucide-react";
import { motion } from "framer-motion";
import { api, errMsg, fieldErrors } from "@/lib/api";
import { fade } from "@/components/site/Hero";

const EMPTY = { nome: "", cognome: "", azienda: "", email: "", telefono: "", settore: "", messaggio: "", consenso_privacy: false };
const SETTORI = ["Atelier sposa", "Moda e showroom", "Eventi e hospitality", "Altro"];
const EMAIL_RX = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

const validate = (f) => {
  const e = {};
  if (!f.nome.trim()) e.nome = "Il nome è obbligatorio";
  if (!f.azienda.trim()) e.azienda = "L'azienda è obbligatoria";
  if (!EMAIL_RX.test(f.email.trim())) e.email = "Email non valida";
  if (!f.consenso_privacy) e.consenso_privacy = "Il consenso privacy è obbligatorio";
  return e;
};

const Field = ({ k, label, f, set, errs, type = "text", full }) => (
  <label className={`block ${full ? "sm:col-span-2" : ""}`}>
    <span className="block text-sm font-medium text-[#1B2A5E] mb-2">{label}</span>
    <input type={type} value={f[k]} onChange={(e) => set(k, e.target.value)} className={`lp-input ${errs[k] ? "!border-[#DC2626]" : ""}`} data-testid={`demo-${k}-input`} />
    {errs[k] && <span className="block mt-1.5 text-sm text-[#DC2626]" data-testid={`demo-${k}-error`}>{errs[k]}</span>}
  </label>
);

export function DemoForm() {
  const [f, setF] = useState(EMPTY);
  const [errs, setErrs] = useState({});
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState("");
  const [err, setErr] = useState("");
  const set = (k, v) => { setF({ ...f, [k]: v }); if (errs[k]) setErrs({ ...errs, [k]: undefined }); };
  const submit = async (e) => {
    e.preventDefault();
    setErr("");
    const v = validate(f);
    setErrs(v);
    if (Object.keys(v).length) return;
    setBusy(true);
    try {
      const { data } = await api.post("/public/demo-requests", f, { noTenant: true });
      setDone(data.message);
      setF(EMPTY);
    } catch (x) { setErrs(fieldErrors(x)); setErr(errMsg(x)); } finally { setBusy(false); }
  };
  return (
    <section id="demo" className="scroll-mt-20 py-24 md:py-32 bg-white" data-testid="landing-demo">
      <div className="max-w-7xl mx-auto px-5 sm:px-8 grid lg:grid-cols-[0.9fr_1.1fr] gap-14 items-start">
        <motion.div {...fade()}>
          <p className="lp-eyebrow">Richiedi una demo</p>
          <h2 className="lp-h2">Vediamo insieme il tuo prossimo evento.</h2>
          <p className="lp-lead">Raccontaci chi sei e che tipo di eventi organizzi: ti mostreremo Nouvelle Eventi configurata con il tuo brand.</p>
          <ul className="mt-8 space-y-3 text-[15px] text-[#374151]">
            {["Demo personalizzata di 30 minuti", "Configurazione del tuo brand inclusa", "Nessun impegno"].map((t) => (
              <li key={t} className="flex items-center gap-3"><CheckCircle2 size={18} className="text-[#12B886]" />{t}</li>
            ))}
          </ul>
        </motion.div>
        <motion.div {...fade(0.1)} className="rounded-3xl border border-[#E6ECF5] bg-[#F7F9FC] p-6 sm:p-10">
          {done ? (
            <div className="py-16 text-center" data-testid="demo-success">
              <CheckCircle2 size={44} className="mx-auto text-[#12B886] mb-5" />
              <p className="text-2xl font-semibold text-[#1B2A5E]">{done}</p>
              <button className="mt-8 text-sm font-medium text-[#1B2A5E] underline underline-offset-4" onClick={() => setDone("")} data-testid="demo-new-request">Invia un'altra richiesta</button>
            </div>
          ) : (
            <form onSubmit={submit} noValidate className="grid sm:grid-cols-2 gap-5" data-testid="demo-form">
              <Field k="nome" label="Nome *" f={f} set={set} errs={errs} />
              <Field k="cognome" label="Cognome" f={f} set={set} errs={errs} />
              <Field k="azienda" label="Azienda *" f={f} set={set} errs={errs} full />
              <Field k="email" label="Email *" type="email" f={f} set={set} errs={errs} />
              <Field k="telefono" label="Telefono" type="tel" f={f} set={set} errs={errs} />
              <label className="block sm:col-span-2">
                <span className="block text-sm font-medium text-[#1B2A5E] mb-2">Settore</span>
                <select value={f.settore} onChange={(e) => set("settore", e.target.value)} className="lp-input" data-testid="demo-settore-select">
                  <option value="">Seleziona…</option>
                  {SETTORI.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </label>
              <label className="block sm:col-span-2">
                <span className="block text-sm font-medium text-[#1B2A5E] mb-2">Messaggio</span>
                <textarea rows={4} value={f.messaggio} onChange={(e) => set("messaggio", e.target.value)} className="lp-input resize-y" data-testid="demo-messaggio-input" />
              </label>
              <label className="sm:col-span-2 flex items-start gap-3 text-sm text-[#374151] cursor-pointer">
                <input type="checkbox" checked={f.consenso_privacy} onChange={(e) => set("consenso_privacy", e.target.checked)} className="mt-0.5 h-5 w-5 accent-[#12B886]" data-testid="demo-consenso-checkbox" />
                <span>Acconsento al trattamento dei miei dati per essere ricontattato da Studio Nouvelle, come descritto nell'<a href="#privacy" className="underline underline-offset-2 text-[#1B2A5E]">informativa privacy</a>. *
                  {errs.consenso_privacy && <span className="block mt-1 text-[#DC2626]" data-testid="demo-consenso_privacy-error">{errs.consenso_privacy}</span>}
                </span>
              </label>
              {err && <p className="sm:col-span-2 rounded-xl bg-[#FEF2F2] px-4 py-3 text-sm text-[#991B1B]" data-testid="demo-error">{err}</p>}
              <button type="submit" disabled={busy} className="lp-btn-primary sm:col-span-2 justify-center py-4" data-testid="demo-submit-button">
                {busy ? "Invio in corso…" : "Richiedi una demo"} <Send size={15} />
              </button>
            </form>
          )}
        </motion.div>
      </div>
    </section>
  );
}
