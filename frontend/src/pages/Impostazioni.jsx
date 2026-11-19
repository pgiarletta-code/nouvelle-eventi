import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { ImagePlus, RotateCcw } from "lucide-react";
import { api, assetUrl, errMsg, fieldErrors } from "@/lib/api";
import { resetBrandCache } from "@/lib/brand";
import { Field, PageHeader } from "@/components/ui-atelier";
import { Switch } from "@/components/ui/switch";

const FIELDS = [["sender_name", "Nome mittente email *"], ["reply_to", "Email di risposta (reply-to)"], ["atelier_email", "Email atelier"], ["atelier_telefono", "Telefono"], ["atelier_orari", "Orari"], ["colore_primario", "Colore primario (#RRGGBB)"], ["colore_accento", "Colore accento (#RRGGBB)"]];

export default function Impostazioni() {
  const [s, setS] = useState(null);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const ref = useRef();
  const [digest, setDigest] = useState(null);
  useEffect(() => { api.get("/settings").then((r) => setS(r.data)); api.get("/users/me/digest").then((r) => setDigest(r.data)); }, []);
  const saveDigest = async (d) => {
    try { setDigest((await api.put("/users/me/digest", d)).data); toast.success("Preferenze riepilogo salvate"); } catch (e) { toast.error(errMsg(e)); }
  };
  const sendDigest = async () => {
    try { toast.success((await api.post("/followups/digest/invia")).data.message); } catch (e) { toast.error(errMsg(e)); }
  };
  const set = (k) => (e) => setS({ ...s, [k]: e.target.value });

  const save = async () => {
    setBusy(true); setErrors({});
    try {
      const { sender_name, privacy_text, atelier_indirizzi, atelier_telefono, atelier_email, atelier_orari, colore_primario, colore_accento, reply_to } = s;
      setS((await api.put("/settings", { sender_name, privacy_text, atelier_indirizzi, atelier_telefono, atelier_email, atelier_orari, colore_primario, colore_accento, reply_to })).data);
      resetBrandCache();
      toast.success("Impostazioni salvate");
    } catch (e) { setErrors(fieldErrors(e)); toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const upload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try { setS((await api.post("/settings/logo", fd)).data); resetBrandCache(); toast.success("Logo aggiornato"); } catch (err) { toast.error(errMsg(err)); }
  };
  const reset = async () => { setS((await api.delete("/settings/logo")).data); resetBrandCache(); toast.success("Ripristinato il logo ufficiale"); };

  if (!s) return <div className="eyebrow">Caricamento…</div>;
  const logo = s.logo_url.startsWith("/api/") ? assetUrl(s.logo_url) : s.logo_url;
  return (
    <div data-testid="settings-page">
      <PageHeader eyebrow="Brand e comunicazioni" title="Impostazioni">
        <button className="btn-primary" onClick={save} disabled={busy} data-testid="settings-save-button">{busy ? "Salvataggio…" : "Salva impostazioni"}</button>
      </PageHeader>
      <div className="grid lg:grid-cols-[1fr_380px] gap-10">
        <div className="space-y-10">
          <section className="card-lux p-6 sm:p-10 grid sm:grid-cols-2 gap-6">
            <p className="font-display text-2xl sm:col-span-2">Mittente e contatti</p>
            {FIELDS.map(([k, label]) => (
              <Field key={k} label={label} error={errors[k]}><input value={s[k] || ""} onChange={set(k)} className={`input-lux ${errors[k] ? "input-error" : ""}`} data-testid={`settings-${k}-input`} /></Field>
            ))}
            <div className="sm:col-span-2"><Field label="Indirizzi sedi"><textarea value={s.atelier_indirizzi || ""} onChange={set("atelier_indirizzi")} rows={2} className="input-lux" data-testid="settings-atelier_indirizzi-input" /></Field></div>
          </section>
          <section className="card-lux p-6 sm:p-10">
            <p className="font-display text-2xl mb-6">Informativa privacy</p>
            <textarea value={s.privacy_text || ""} onChange={set("privacy_text")} rows={14} className="input-lux text-sm leading-relaxed" data-testid="settings-privacy-input" />
            <p className="text-xs text-[#8C8379] mt-2">Mostrata agli invitati dalla pagina personale (link «Informativa privacy»).</p>
          </section>
        </div>
        <aside className="space-y-8">
          <div className="card-lux p-6">
            <p className="eyebrow mb-4">Logo per inviti</p>
            <div className="bg-[#FAF8F5] border border-[#EBE3D7] h-32 grid place-items-center px-6">
              <img src={logo} alt="Logo" className="max-h-16 max-w-full w-auto object-contain" data-testid="settings-logo-preview" />
            </div>
            <p className="text-xs text-[#8C8379] mt-3">{s.logo_personalizzato ? "Logo personalizzato in uso." : (s.slug === "atelier-signore" ? "In uso il logo ufficiale da ateliersignore.it." : "Nessun logo caricato: in uso il logotipo testuale con il nome del cliente.")} Usato in email, pagina invito e versione stampabile.</p>
            <div className="flex gap-2 mt-4">
              <button className="btn-outline btn-sm" onClick={() => ref.current?.click()} data-testid="settings-logo-upload-button"><ImagePlus size={13} />Carica logo</button>
              {s.logo_personalizzato && <button className="btn-ghost btn-sm" onClick={reset} data-testid="settings-logo-reset-button"><RotateCcw size={13} />Ufficiale</button>}
            </div>
            <input ref={ref} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={upload} data-testid="settings-logo-input" />
          </div>
          <div className="card-lux p-6" data-testid="settings-digest">
            <p className="eyebrow mb-4">Riepilogo follow-up (ore 08:00)</p>
            {digest && <>
              <label className="flex items-center gap-3 text-sm mb-4"><Switch checked={digest.digest_attivo} onCheckedChange={(v) => saveDigest({ ...digest, digest_attivo: v })} data-testid="settings-digest-toggle" />Ricevi il riepilogo giornaliero</label>
              <Field label="Email di ricezione"><input value={digest.digest_email} onChange={(e) => setDigest({ ...digest, digest_email: e.target.value })} onBlur={() => saveDigest(digest)} className="input-lux" data-testid="settings-digest-email-input" /></Field>
            </>}
            <p className="text-xs text-[#8C8379] mt-3 leading-relaxed">Ogni mattina alle 08:00 (ora italiana) ogni amministratore attivo riceve i follow-up «da contattare» in scadenza oggi o scaduti. Nessuna email se non ce ne sono; al massimo una al giorno.</p>
            <button className="btn-outline btn-sm mt-4" onClick={sendDigest} data-testid="settings-digest-send-button">Invia riepilogo ora</button>
          </div>
          <div className="card-lux p-6" data-testid="settings-tracking-capabilities">
            <p className="eyebrow mb-4">Tracciamento email</p>
            <ul className="space-y-2 text-sm">
              {s.tracking.map((t) => (
                <li key={t.tipo} className="flex justify-between gap-3" data-testid={`settings-tracking-${t.tipo}`}>
                  <span>{t.label}</span><span className={t.disponibile ? "text-[#065F46]" : "italic text-[#8C8379]"}>{t.disponibile ? "Attivo" : "Non disponibile"}</span>
                </li>
              ))}
            </ul>
            <p className="text-xs text-[#8C8379] mt-4 leading-relaxed">Apertura (pixel), click (link personale) e disiscrizione sono rilevati dall'app. Consegna, bounce e segnalazioni spam richiedono i webhook del provider, non esposti dal servizio email gestito.</p>
          </div>
        </aside>
      </div>
    </div>
  );
}
