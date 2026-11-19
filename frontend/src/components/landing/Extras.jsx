import { useState } from "react";
import { CalendarPlus, ChevronDown, Download, LifeBuoy, UserRoundPen } from "lucide-react";
import { assetUrl } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import DateField from "@/components/DateField";

export const Pass = ({ data }) => {
  const download = async () => {
    const res = await fetch(assetUrl(data.qr_url));
    const url = URL.createObjectURL(await res.blob());
    Object.assign(document.createElement("a"), { href: url, download: `invito-${data.alt_code}.png` }).click();
    URL.revokeObjectURL(url);
  };
  return (
    <div className="border border-[#B89758] p-1 bg-white" data-testid="landing-qr-card">
      <div className="border border-[#EBE3D7] px-6 py-8 text-center">
        <p className="eyebrow mb-5">Il Suo pass personale</p>
        <img src={assetUrl(data.qr_url)} alt="QR code personale" className="mx-auto w-56 h-56" data-testid="landing-qr-image" />
        <p className="text-[10px] uppercase tracking-[0.24em] text-[#8C8379] mt-5">Codice alternativo</p>
        <p className="font-code text-2xl tracking-[0.3em] mt-1" data-testid="landing-alt-code">{data.alt_code}</p>
        <button onClick={download} className="btn-outline mt-6" data-testid="landing-download-qr-button"><Download size={13} />Scarica QR</button>
      </div>
    </div>
  );
};

const Fold = ({ icon: Icon, title, testId, children }) => {
  const [open, setOpen] = useState(false);
  return (
    <div className="border border-[#EBE3D7] bg-white">
      <button onClick={() => setOpen(!open)} className="w-full flex items-center gap-3 px-5 py-4 text-sm" data-testid={`${testId}-toggle`}>
        <Icon size={16} className="text-[#B89758]" /><span className="flex-1 text-left font-medium">{title}</span>
        <ChevronDown size={15} className={open ? "rotate-180" : ""} style={{ transition: "transform .2s" }} />
      </button>
      {open && <div className="px-5 pb-5" data-testid={testId}>{children}</div>}
    </div>
  );
};

const gDate = (iso) => new Date(iso).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");

export const CalendarLinks = ({ data, token }) => {
  const ev = data.evento;
  const s = data.sessioni.find((x) => x.id === data.session_id);
  const start = s?.inizio || ev.data_inizio;
  const end = s?.fine || ev.data_fine || new Date(new Date(start).getTime() + 7200000).toISOString();
  const g = new URL("https://calendar.google.com/calendar/render");
  g.search = new URLSearchParams({ action: "TEMPLATE", text: ev.nome, dates: `${gDate(start)}/${gDate(end)}`, ctz: "Europe/Rome",
    details: `${s ? `Sessione: ${data.sessione}\n` : ""}Invito personale: ${window.location.href.split("?")[0]}`, location: [ev.sede, ev.indirizzo].filter(Boolean).join(", ") }).toString();
  return (
    <Fold icon={CalendarPlus} title="Aggiungi al calendario" testId="landing-calendar">
      <div className="grid grid-cols-2 gap-3">
        <a href={assetUrl(`/api/public/invitations/${token}/calendar.ics`)} className="btn-outline btn-sm py-3" data-testid="landing-ics-download">File .ics</a>
        <a href={g.toString()} target="_blank" rel="noreferrer" className="btn-outline btn-sm py-3" data-testid="landing-google-calendar">Google Calendar</a>
      </div>
    </Fold>
  );
};

export const Assistenza = ({ data, post }) => {
  const [msg, setMsg] = useState("");
  const [state, setState] = useState("");
  const send = async () => {
    if (!msg.trim()) return;
    const r = await post("assistenza", { messaggio: msg });
    setState(r.ok ? "Richiesta inviata: l'atelier La contatterà a breve." : r.message);
    if (r.ok) setMsg("");
  };
  return (
    <Fold icon={LifeBuoy} title="Richiedi assistenza" testId="landing-assistance">
      {data.assistenza.length > 0 && <ul className="mb-3 space-y-1 text-xs text-[#57514A]">{data.assistenza.map((a, i) => <li key={i}>{fmtDateTime(a.at)} · {a.messaggio}</li>)}</ul>}
      <textarea value={msg} onChange={(e) => setMsg(e.target.value)} rows={3} maxLength={1000} placeholder="Scriva qui la Sua richiesta…" className="input-lux" data-testid="landing-assistance-input" />
      <button onClick={send} disabled={!msg.trim()} className="btn-primary w-full mt-3" data-testid="landing-assistance-submit">Invia richiesta</button>
      {state && <p className="text-xs mt-2 text-[#57514A]" data-testid="landing-assistance-result">{state}</p>}
    </Fold>
  );
};

export const DatiForm = ({ data, post }) => {
  const [f, setF] = useState(data.contatto);
  const [state, setState] = useState("");
  const save = async () => {
    const r = await post("dati", f);
    setState(r.ok ? (r.data.modifiche ? "Dati aggiornati, grazie." : "Nessuna modifica da salvare.") : r.message);
  };
  const inp = (k, label, type = "text") => (
    <label className="block"><span className="eyebrow block mb-1.5">{label}</span>
      <input type={type} value={f[k] || ""} onChange={(e) => setF({ ...f, [k]: e.target.value })} className="input-lux" data-testid={`landing-dati-${k}`} /></label>
  );
  return (
    <Fold icon={UserRoundPen} title="Aggiorna i Suoi dati" testId="landing-dati">
      <div className="space-y-3">
        {inp("telefono", "Telefono", "tel")}
        {inp("email", "Email", "email")}
        <label className="block"><span className="eyebrow block mb-1.5">Data delle nozze</span>
          <DateField value={f.data_nozze || ""} onChange={(v) => setF({ ...f, data_nozze: v })} testId="landing-dati-data_nozze" /></label>
        <button onClick={save} className="btn-primary w-full" data-testid="landing-dati-submit">Salva dati</button>
        {state && <p className="text-xs text-[#57514A]" data-testid="landing-dati-result">{state}</p>}
      </div>
    </Fold>
  );
};
