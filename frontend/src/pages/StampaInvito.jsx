import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Printer } from "lucide-react";
import { api, assetUrl } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import { brandLogo, useBrand } from "@/lib/brand";

export default function StampaInvito() {
  const { token } = useParams();
  const brand = useBrand();
  const [d, setD] = useState(null);
  const [nf, setNf] = useState(false);
  useEffect(() => { api.get(`/public/invitations/${token}`).then((r) => setD(r.data)).catch(() => setNf(true)); }, [token]);
  if (nf) return <div className="p-16 text-center font-display text-3xl" data-testid="print-not-found">Invito non trovato</div>;
  if (!d) return <div className="p-16 text-center eyebrow">Caricamento…</div>;
  const ev = d.evento;
  return (
    <div className="min-h-screen bg-[#EFEAE2] print:bg-white py-10 print:py-0 px-4" data-testid="print-page">
      <style>{"@page { size: A5; margin: 10mm } @media print { .no-print { display: none !important } }"}</style>
      <div className="no-print max-w-[148mm] mx-auto mb-4 flex justify-between items-center">
        <span className="eyebrow">Formato A5 · stampabile anche su A4</span>
        <button onClick={() => window.print()} className="btn-primary btn-sm" data-testid="print-button"><Printer size={13} />Stampa</button>
      </div>
      <article className="max-w-[148mm] mx-auto bg-white border border-[#DDD2C1] print:border-0 px-10 py-12 text-center">
        <img src={brandLogo(brand)} alt={brand?.nome || "Atelier Signore"} className="h-9 w-auto mx-auto object-contain" data-testid="print-logo" />
        <div className="gold-rule w-16 mx-auto my-8" />
        <p className="eyebrow mb-3">{ev.tipologia_label} · Invito personale</p>
        <h1 className="font-display text-4xl leading-tight" data-testid="print-event-name">{ev.nome}</h1>
        <p className="font-display text-2xl italic mt-6" data-testid="print-guest-name">{d.ospite.nome} {d.ospite.cognome}</p>
        <div className="mt-6 text-sm text-[#2C2926] space-y-1">
          <p data-testid="print-session">{d.sessione ? `Sessione: ${d.sessione}` : fmtDateTime(ev.data_inizio)}</p>
          <p>{ev.sede}{ev.indirizzo ? ` · ${ev.indirizzo}` : ""}</p>
          {d.accompagnatori > 0 && <p>Accompagnatori: {d.accompagnatori}</p>}
        </div>
        {d.qr_url ? <>
          <img src={assetUrl(d.qr_url)} alt="QR personale" className="w-44 h-44 mx-auto mt-8" data-testid="print-qr" />
          <p className="text-[10px] uppercase tracking-[0.24em] text-[#8C8379] mt-4">Codice alternativo</p>
          <p className="font-code text-2xl tracking-[0.3em]" data-testid="print-alt-code">{d.alt_code}</p>
        </> : <p className="mt-8 text-sm text-[#8C8379]" data-testid="print-pending">Il QR personale sarà disponibile dopo la conferma della partecipazione.</p>}
        <p className="text-[10px] uppercase tracking-[0.2em] text-[#8C8379] mt-8">Invito personale e non cedibile · presentare all'ingresso</p>
      </article>
    </div>
  );
}
