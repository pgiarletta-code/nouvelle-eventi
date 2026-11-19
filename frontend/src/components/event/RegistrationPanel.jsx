import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Copy, ExternalLink } from "lucide-react";
import { Switch } from "@/components/ui/switch";
import { api, currentSlug, errMsg } from "@/lib/api";

const copy = async (text, ok) => {
  try { await navigator.clipboard.writeText(text); toast.success(ok); } catch { toast.error("Copia non riuscita: seleziona il testo manualmente"); }
};

export default function RegistrationPanel({ ev, onChange }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/events/${ev.id}/iscrizione`).then((r) => setD(r.data)); }, [ev.id]);
  if (!d) return <div className="eyebrow">Caricamento…</div>;
  const url = `${window.location.origin}/${currentSlug()}/iscrizione/${d.codice}`;
  const example = `${url}?fonte=meta&campagna=sposa27`;
  const snippet = `<iframe src="${url}" title="Iscrizione ${ev.nome}" width="100%" height="1200" style="border:0;max-width:640px" loading="lazy"></iframe>`;
  const toggle = async (attiva) => {
    try { setD((await api.put(`/events/${ev.id}/iscrizione`, { attiva })).data); toast.success(attiva ? "Iscrizione pubblica attivata" : "Iscrizione pubblica disattivata"); onChange?.(); }
    catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="grid xl:grid-cols-2 gap-8" data-testid="registration-panel">
      <div className="card-lux p-6 sm:p-8 space-y-6">
        <label className="flex items-center gap-3"><Switch checked={d.iscrizione_pubblica} onCheckedChange={toggle} data-testid="registration-toggle" />
          <span className="font-display text-2xl">Iscrizione pubblica</span></label>
        <p className="text-sm text-[#736B63]">Chi compila il modulo diventa lead (o viene collegato al contatto esistente), riceve l'invito confermato con QR e la pagina personale. Iscritti dal modulo: <b data-testid="registration-count">{d.iscritti_modulo}</b>.</p>
        <div>
          <p className="eyebrow mb-2">Link pubblico</p>
          <div className="flex gap-2">
            <input readOnly value={url} className="input-lux font-code text-xs" data-testid="registration-link-input" onFocus={(e) => e.target.select()} />
            <button className="btn-outline btn-sm" onClick={() => copy(url, "Link copiato")} data-testid="registration-copy-link-button"><Copy size={12} />Copia</button>
            <a className="btn-ghost btn-sm" href={url} target="_blank" rel="noreferrer" data-testid="registration-open-link"><ExternalLink size={12} /></a>
          </div>
          <p className="text-xs text-[#8C8379] mt-2">Per tracciare la provenienza aggiungi fonte e campagna, es. <span className="font-code">{example.replace(window.location.origin, "")}</span> (fonti: meta, google_form, sito, landing_page).</p>
        </div>
      </div>
      <div className="card-lux p-6 sm:p-8 space-y-3">
        <p className="eyebrow">Codice da incorporare (iframe)</p>
        <textarea readOnly value={snippet} rows={5} className="input-lux font-code text-xs" data-testid="registration-iframe-snippet" onFocus={(e) => e.target.select()} />
        <button className="btn-outline btn-sm" onClick={() => copy(snippet, "Codice iframe copiato")} data-testid="registration-copy-iframe-button"><Copy size={12} />Copia codice</button>
        {!d.iscrizione_pubblica && <p className="text-xs text-[#92400E]" data-testid="registration-disabled-note">Con l'iscrizione disattivata il modulo mostra «Iscrizioni chiuse».</p>}
      </div>
    </div>
  );
}
