import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CalendarDays, Clock, MapPin, Navigation, Phone, Printer } from "lucide-react";
import { api, assetUrl, errMsg } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import { brandLogo, useBrand, usePublicBase } from "@/lib/brand";
import { Assistenza, CalendarLinks, DatiForm, Pass } from "@/components/landing/Extras";
import Booking from "@/components/landing/Booking";
import { PoweredBy } from "@/components/PlatformBrand";

export const PublicShell = ({ children, brand }) => (
  <div className="min-h-screen bg-[#FAF8F5] overflow-x-hidden">
    <header className="py-6 flex justify-center border-b border-[#EBE3D7]">
      <img src={brandLogo(brand)} alt={brand?.nome || "Atelier Signore"} className="h-8 w-auto max-w-[220px] object-contain" data-testid="public-brand-logo" />
    </header>
    <main className="max-w-lg mx-auto">{children}</main>
    <footer className="py-8 flex justify-center print:hidden"><PoweredBy /></footer>
  </div>
);

const STATUS_COPY = {
  da_inviare: "In attesa di conferma", inviato: "In attesa di conferma", errore: "In attesa di conferma",
  confermato: "Partecipazione confermata", annullato: "Partecipazione annullata", entrato: "Ingresso registrato", in_attesa: "In lista d'attesa",
};

const Info = ({ ev, data }) => (
  <section className="mx-6 border-y border-[#EBE3D7] py-6 space-y-4 text-sm">
    <div className="flex gap-3" data-testid="landing-event-date"><CalendarDays size={16} className="text-[#B89758] shrink-0 mt-0.5" /><span>{fmtDateTime(ev.data_inizio)}{ev.data_fine && ` – ${fmtDateTime(ev.data_fine).slice(11)}`}</span></div>
    {data.sessione && <div className="flex gap-3" data-testid="landing-session"><Clock size={16} className="text-[#B89758] shrink-0 mt-0.5" /><span>Sessione: {data.sessione}</span></div>}
    <div className="flex gap-3" data-testid="landing-event-place"><MapPin size={16} className="text-[#B89758] shrink-0 mt-0.5" /><span>{ev.sede}{ev.indirizzo && <><br /><span className="text-[#57514A]">{ev.indirizzo}</span></>}</span></div>
    {ev.link_mappa && <a href={ev.link_mappa} target="_blank" rel="noreferrer" className="flex gap-3 underline underline-offset-4 decoration-[#B89758]" data-testid="landing-map-link"><Navigation size={16} className="text-[#B89758]" />Apri mappa</a>}
    {ev.contatti_organizzativi && <div className="flex gap-3"><Phone size={16} className="text-[#B89758] shrink-0 mt-0.5" /><span className="text-[#57514A]">{ev.contatti_organizzativi}</span></div>}
  </section>
);

export default function Invito() {
  const { token } = useParams();
  const brand = useBrand();
  const base = usePublicBase();
  const [data, setData] = useState(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    let stale = false;
    api.get(`/public/invitations/${token}`).then((r) => !stale && setData(r.data)).catch(() => !stale && setNotFound(true));
    return () => { stale = true; };
  }, [token]);

  const post = async (path, body) => {
    try { const r = await api.post(`/public/invitations/${token}/${path}`, body); setData(r.data); return { ok: true, data: r.data }; }
    catch (e) { return { ok: false, message: errMsg(e), detail: e?.response?.data?.detail }; }
  };

  if (notFound) return <PublicShell brand={brand}><div className="px-6 py-24 text-center" data-testid="landing-not-found"><h1 className="font-display text-4xl mb-4">Invito non trovato</h1><p className="text-sm text-[#736B63]">Il link non è valido o è stato rimosso. Per assistenza contatti l'atelier.</p></div></PublicShell>;
  if (!data) return <PublicShell brand={brand}><div className="py-24 text-center eyebrow">Caricamento…</div></PublicShell>;

  const ev = data.evento;
  const closed = ["evento_annullato", "evento_concluso", "evento_archiviato"].includes(ev.stato);
  return (
    <PublicShell brand={brand}>
      <div data-testid="landing-page">
        {ev.cover_url || !brand?.slug || brand.slug === "atelier-signore"
          ? <img src={ev.cover_url ? assetUrl(ev.cover_url) : "/brand/collezione-selection.jpg"} alt={ev.nome} className="w-full aspect-[4/3] object-cover" data-testid="landing-cover" />
          : <div className="w-full aspect-[4/3] grid place-items-center bg-[var(--brand-primary)] text-white font-display text-4xl tracking-[0.2em] px-6 text-center" data-testid="landing-cover">{brand.nome}</div>}
        <section className="px-6 pt-10 pb-8 fade-up">
          <p className="eyebrow mb-4">{ev.tipologia_label} · Invito personale</p>
          <h1 className="font-display text-4xl sm:text-5xl leading-[1.05] mb-6" data-testid="landing-event-name">{ev.nome}</h1>
          <p className="text-base leading-relaxed text-[#2C2926] whitespace-pre-line" data-testid="landing-guest-name">
            <span className="font-display text-xl">{data.ospite.nome} {data.ospite.cognome}</span>
            <span className="block mt-2" data-testid="landing-custom-text">{data.landing_testo}</span>
          </p>
          {ev.descrizione && <p className="mt-4 text-sm leading-relaxed text-[#57514A]">{ev.descrizione}</p>}
        </section>
        <Info ev={ev} data={data} />
        {ev.istruzioni && <section className="px-6 py-6"><p className="eyebrow mb-2">Istruzioni</p><p className="text-sm leading-relaxed text-[#57514A] whitespace-pre-line">{ev.istruzioni}</p></section>}
        <section className="px-6 pb-10 pt-4 space-y-6">
          <div className="flex items-center justify-between bg-[#F5EFE6] px-5 py-4" data-testid="landing-status">
            <span className="eyebrow">Stato</span>
            <span className="text-sm font-medium text-right" data-testid="landing-status-text">
              {closed ? ev.stato_label : STATUS_COPY[data.stato]}{data.stato === "in_attesa" && data.posizione_attesa ? ` · posizione ${data.posizione_attesa}` : ""}
            </span>
          </div>
          {data.annullato_motivo && <p className="text-sm text-[#92400E]" data-testid="landing-cancel-reason">{data.annullato_motivo}</p>}
          {closed && <p className="text-sm text-[#57514A]" data-testid="landing-closed-message">Questo evento risulta «{ev.stato_label.toLowerCase()}». Non è possibile confermare la partecipazione.</p>}
          {data.show_pass && <Pass data={data} />}
          {data.show_pass && <Link to={`${base}/invito/${token}/stampa`} target="_blank" className="btn-outline w-full" data-testid="landing-print-link"><Printer size={13} />Versione stampabile</Link>}
          <Booking data={data} post={post} />
        </section>
        <section className="px-6 pb-12 space-y-4">
          <CalendarLinks data={data} token={token} />
          <Assistenza data={data} post={post} />
          <DatiForm data={data} post={post} />
        </section>
        <footer className="text-center pb-10 space-y-3">
          <Link to={`${base}/privacy`} className="text-xs underline underline-offset-4 text-[#57514A]" data-testid="landing-privacy-link">Informativa privacy</Link>
          <p className="text-[10px] uppercase tracking-[0.24em] text-[#8C8379]">Invito personale e non cedibile</p>
        </footer>
      </div>
    </PublicShell>
  );
}
