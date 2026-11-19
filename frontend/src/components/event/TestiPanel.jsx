import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Eye } from "lucide-react";
import { api, errMsg } from "@/lib/api";
import { Field } from "@/components/ui-atelier";

const LABELS = { whatsapp: "Messaggio WhatsApp", email_oggetto: "Email · oggetto", email_intestazione: "Email · intestazione", email_corpo: "Email · corpo",
  email_condizioni: "Email · condizioni di partecipazione", landing: "Pagina invito · testo di benvenuto", whatsapp_promemoria: "Promemoria WhatsApp (senza email)" };

export default function TestiPanel({ eventId }) {
  const [t, setT] = useState(null);
  const [meta, setMeta] = useState({ predefiniti: {}, segnaposto: [] });
  const [prev, setPrev] = useState(null);
  const dirty = useRef(false);
  const saved = useRef({});
  useEffect(() => {
    let alive = true;
    dirty.current = false;
    api.get(`/events/${eventId}/testi`).then((r) => {
      if (!alive) return;
      saved.current = r.data.testi;
      setMeta(r.data);
      setT((cur) => (cur && dirty.current ? cur : r.data.testi));
    });
    return () => { alive = false; };
  }, [eventId]);
  const edit = (k, v) => { dirty.current = true; setT((cur) => ({ ...cur, [k]: v })); };
  const isEmpty = (o) => Object.keys(LABELS).every((k) => !(o?.[k] || "").trim());

  const save = async () => {
    if (isEmpty(t) && !isEmpty(saved.current) && !window.confirm("Tutti i campi sono vuoti: verranno ripristinati i testi predefiniti. Continuare?")) return false;
    try {
      await api.put(`/events/${eventId}/testi`, t);
      saved.current = t; dirty.current = false;
      toast.success("Testi salvati"); return true;
    } catch (e) { toast.error(errMsg(e)); return false; }
  };
  const preview = async () => { if (await save()) setPrev((await api.get(`/events/${eventId}/anteprima`)).data); };
  if (!t) return <div className="eyebrow">Caricamento…</div>;
  return (
    <div className="grid xl:grid-cols-2 gap-10" data-testid="testi-panel">
      <div className="card-lux p-6 sm:p-8 space-y-5">
        <p className="text-xs text-[#57514A]">Segnaposto: <span className="font-code">{meta.segnaposto.join(" ")}</span>. Lasci vuoto per usare il testo predefinito.</p>
        {Object.entries(LABELS).map(([k, label]) => (
          <Field key={k} label={label}>
            {k === "email_oggetto" || k === "email_intestazione"
              ? <input value={t[k] || ""} onChange={(e) => edit(k, e.target.value)} placeholder={meta.predefiniti[k]} className="input-lux" data-testid={`testi-${k}-input`} />
              : <textarea value={t[k] || ""} onChange={(e) => edit(k, e.target.value)} placeholder={meta.predefiniti[k]} rows={k === "whatsapp" ? 4 : 3} className="input-lux text-sm" data-testid={`testi-${k}-input`} />}
          </Field>
        ))}
        <div className="flex gap-3">
          <button className="btn-outline" onClick={save} data-testid="testi-save-button">Salva testi</button>
          <button className="btn-primary" onClick={preview} data-testid="testi-preview-button"><Eye size={13} />Anteprima</button>
        </div>
      </div>
      {prev && (
        <div className="space-y-6" data-testid="testi-preview">
          <p className="eyebrow">Anteprima per {prev.ospite}{prev.sessione ? ` · ${prev.sessione}` : ""}</p>
          <div>
            <p className="text-xs text-[#8C8379] mb-2">WhatsApp</p>
            <div className="bg-[#E7F7DC] border border-[#CDE8BC] p-4 text-sm whitespace-pre-line max-w-md rounded-sm" data-testid="testi-preview-whatsapp">{prev.whatsapp}</div>
          </div>
          <div>
            <p className="text-xs text-[#8C8379] mb-2">Email · <span className="text-[#1A1816]" data-testid="testi-preview-subject">{prev.email_oggetto}</span></p>
            <iframe title="Anteprima email" srcDoc={prev.email_html} className="w-full h-[640px] border border-[#EBE3D7] bg-white" data-testid="testi-preview-email" />
          </div>
          <div>
            <p className="text-xs text-[#8C8379] mb-2">Pagina invito</p>
            <div className="bg-white border border-[#EBE3D7] p-4 text-sm whitespace-pre-line" data-testid="testi-preview-landing">{prev.landing}</div>
          </div>
        </div>
      )}
    </div>
  );
}
