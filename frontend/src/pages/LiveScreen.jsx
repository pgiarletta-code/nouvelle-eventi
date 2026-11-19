import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Maximize2 } from "lucide-react";
import { api } from "@/lib/api";
import { brandLogo, useBrand } from "@/lib/brand";
import { ImpersonationBanner } from "@/components/TenantSwitcher";
import { fmtDateTime, fmtTime } from "@/lib/format";

const POLL_MS = 4000;

const Big = ({ label, value, testId, accent }) => (
  <div className="border-t border-[#3A3631] pt-6">
    <div className="text-xs uppercase tracking-[0.32em] text-[#D9C291] mb-4">{label}</div>
    <div className={`font-display font-light leading-none text-7xl sm:text-8xl xl:text-[9rem] ${accent ? "text-[#E8D5A8]" : ""}`} data-testid={testId}>{value}</div>
  </div>
);

export default function LiveScreen() {
  const { id } = useParams();
  const [d, setD] = useState(null);
  const brand = useBrand();
  const [err, setErr] = useState(false);
  useEffect(() => {
    let alive = true;
    const tick = () => api.get(`/events/${id}/live`).then((r) => { if (alive) { setD(r.data); setErr(false); } }).catch(() => alive && setErr(true));
    tick();
    const t = setInterval(tick, POLL_MS);
    return () => { alive = false; clearInterval(t); };
  }, [id]);
  if (!d) return <div className="min-h-screen bg-[#141311] text-[#D9C291] grid place-items-center eyebrow">Caricamento…</div>;
  return (
    <>
    <ImpersonationBanner />
    <div className="min-h-screen bg-[#141311] text-[#FAF8F5] px-6 sm:px-12 xl:px-20 py-10 flex flex-col" data-testid="live-screen">
      <header className="flex items-start justify-between gap-6 mb-12">
        <div>
          {brand?.slug && brand.slug !== "atelier-signore" ? <img src={brandLogo(brand)} alt={brand.nome} className="h-8 w-auto mb-6 opacity-90 brightness-0 invert" data-testid="live-logo" /> : <img src="/brand/logo-light.svg" alt="Atelier Signore" className="h-8 w-auto mb-6 opacity-90" data-testid="live-logo" />}
          <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-normal" data-testid="live-event-name">{d.evento.nome}</h1>
          <p className="text-sm text-[#A59C90] mt-3">{d.evento.sede} · {fmtDateTime(d.evento.data_inizio)}</p>
        </div>
        <div className="flex items-center gap-2 text-[#A59C90]">
          <span className={`inline-block w-2 h-2 rounded-full ${err ? "bg-[#EF4444]" : "bg-[#10B981] animate-pulse"}`} />
          <span className="text-[10px] uppercase tracking-[0.24em] mr-4" data-testid="live-updated-at">{err ? "Connessione persa" : `Aggiornato ${fmtTime(d.aggiornato_at)}`}</span>
          <button className="p-2 hover:text-white" onClick={() => document.documentElement.requestFullscreen?.()} title="Schermo intero" data-testid="live-fullscreen-button"><Maximize2 size={18} /></button>
          <Link to={`/eventi/${id}`} className="p-2 hover:text-white" title="Torna all'evento" data-testid="live-back-link"><ArrowLeft size={18} /></Link>
        </div>
      </header>
      <section className="grid sm:grid-cols-3 gap-10 mb-14">
        <Big label="Entrati" value={d.entrati} testId="live-entrati" />
        <Big label="Confermati" value={d.confermati} testId="live-confermati" />
        <Big label="Presenti in sala" value={d.presenti} testId="live-presenti" accent />
      </section>
      <section className="grid lg:grid-cols-[1fr_1.4fr] gap-12 flex-1">
        <div>
          <p className="text-xs uppercase tracking-[0.32em] text-[#D9C291] mb-6">Per sessione</p>
          {d.sessioni.length === 0 ? <p className="text-[#736B63]">Evento senza sessioni.</p> : (
            <ul className="space-y-5" data-testid="live-sessions">
              {d.sessioni.map((s) => (
                <li key={s.id} className="border-b border-[#2A2724] pb-4" data-testid={`live-session-${s.id}`}>
                  <div className="font-display text-2xl">{s.nome} <span className="text-sm text-[#736B63] font-sans">{fmtTime(s.inizio)}–{fmtTime(s.fine)}</span></div>
                  <div className="text-sm text-[#A59C90] mt-1">Entrati {s.entrati} · Confermati {s.confermati} · In sala {s.presenti}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.32em] text-[#D9C291] mb-6">Ultimi arrivi</p>
          <ol className="space-y-1" data-testid="live-arrivals">
            {d.ultimi_arrivi.length === 0 && <li className="text-[#736B63]">Nessun arrivo registrato.</li>}
            {d.ultimi_arrivi.map((a, i) => (
              <li key={`${a.ora}-${i}`} className={`flex items-baseline gap-6 py-3 border-b border-[#2A2724] ${i === 0 ? "fade-up" : ""}`} data-testid={`live-arrival-${i}`}>
                <span className="font-code text-lg text-[#D9C291] w-16 shrink-0">{fmtTime(a.ora)}</span>
                <span className={`font-display ${i === 0 ? "text-4xl" : "text-2xl"}`}>{a.nome}{a.accompagnatori ? <span className="text-[#A59C90] text-lg"> +{a.accompagnatori}</span> : null}</span>
                <span className="ml-auto text-[10px] uppercase tracking-[0.18em] text-[#736B63] text-right">{[a.sessione, a.punto, a.ripetuto && "Rientro", a.fuori_lista && "Fuori lista"].filter(Boolean).join(" · ")}</span>
              </li>
            ))}
          </ol>
        </div>
      </section>
    </div>
    </>
  );
}
