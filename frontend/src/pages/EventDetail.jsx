import { useAuth } from "@/context/AuthContext";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { CalendarDays, Camera, ExternalLink, FileSpreadsheet, MapPin, MonitorPlay, Pencil, ScanLine } from "lucide-react";
import { api, assetUrl, errMsg } from "@/lib/api";
import { downloadFile, EVENT_STATI, fmtDateTime } from "@/lib/format";
import { EventBadge } from "@/components/StatusBadge";
import { NSelect } from "@/components/ui-atelier";
import EventTabs from "@/components/event/EventTabs";

const Counters = ({ c, max }) => (
  <div className="grid grid-cols-2 sm:grid-cols-6 border border-[#EBE3D7] bg-white" data-testid="event-counters">
    {[["Invitati", c.invitati, "invitati"], ["Inviati", c.inviati, "inviati"], ["Confermati", c.confermati, "confermati"], ["Annullati", c.annullati, "annullati"], ["Entrati", c.entrati, "entrati"], ["In attesa", c.in_attesa || 0, "in_attesa"]].map(([l, v, k], i) => (
      <div key={k} className={`p-6 sm:p-8 ${i ? "sm:border-l" : ""} border-[#EBE3D7] ${i > 1 ? "border-t sm:border-t-0" : ""}`}>
        <div className="eyebrow mb-3">{l}</div>
        <div className="font-display text-4xl sm:text-5xl font-normal" data-testid={`counter-${k}`}>{v}</div>
        {k === "confermati" && max ? <div className="text-[11px] text-[#8C8379] mt-1">{c.posti_confermati} / {max} posti</div> : null}
        {k === "entrati" && c.fuori_lista ? <div className="text-[11px] text-[#8C8379] mt-1" data-testid="counter-entrati-fuori-lista">di cui {c.fuori_lista} fuori lista</div> : null}
      </div>
    ))}
  </div>
);

const Detail = ({ label, children }) => children ? (
  <div><div className="eyebrow mb-1.5">{label}</div><div className="text-sm text-[#2C2926] whitespace-pre-line leading-relaxed">{children}</div></div>
) : null;

export default function EventDetail() {
  const { user } = useAuth();
  const { id } = useParams();
  const [ev, setEv] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const fileRef = useRef();

  const exportXlsx = async () => {
    setExporting(true);
    try { await downloadFile(api, `/events/${id}/export.xlsx`, `${ev.codice}-report.xlsx`); toast.success("Excel esportato"); }
    catch (e) { toast.error(errMsg(e, "Esportazione non riuscita")); } finally { setExporting(false); }
  };

  const load = useCallback(() => api.get(`/events/${id}`).then((r) => setEv(r.data)), [id]);
  useEffect(() => { load(); }, [load]);

  const changeStato = async (stato) => {
    try {
      const { data } = await api.patch(`/events/${id}/stato`, { stato });
      setEv(data);
      toast.success(`Stato aggiornato: ${EVENT_STATI[stato]}`);
    } catch (e) { toast.error(errMsg(e)); }
  };

  const uploadCover = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    setUploading(true);
    try {
      const { data } = await api.post(`/events/${id}/cover`, fd);
      setEv(data);
      toast.success("Copertina aggiornata");
    } catch (err) { toast.error(errMsg(err)); } finally { setUploading(false); }
  };

  if (!ev) return <div className="eyebrow">Caricamento…</div>;
  return (
    <div data-testid="event-detail-page">
      <section className="grid lg:grid-cols-[1.25fr_1fr] gap-10 lg:gap-16 mb-14 fade-up">
        <div className="relative aspect-[16/10] bg-[#F5EFE6] overflow-hidden">
          {ev.cover_url ? <img src={assetUrl(ev.cover_url)} alt={ev.nome} className="h-full w-full object-cover" data-testid="event-cover-image" />
            : <div className="h-full grid place-items-center font-display text-5xl text-[#DDD2C1] tracking-[0.3em]">{(user?.tenant?.nome || "AS").split(" ").map((w) => w[0]).join("").slice(0, 3)}</div>}
          <button onClick={() => fileRef.current?.click()} className="absolute bottom-4 right-4 btn-sm btn bg-white/90 backdrop-blur text-[#1A1816] hover:bg-white" data-testid="event-cover-upload-button">
            <Camera size={13} />{uploading ? "Caricamento…" : "Cambia copertina"}
          </button>
          <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={uploadCover} data-testid="event-detail-cover-input" />
        </div>
        <div className="flex flex-col">
          <p className="eyebrow mb-4" data-testid="event-code">{ev.tipologia_label} · {ev.codice}</p>
          <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl leading-[1.05] mb-6" data-testid="event-title">{ev.nome}</h1>
          <div className="space-y-2 text-sm text-[#57514A] mb-8">
            <div className="flex items-center gap-2"><CalendarDays size={15} className="text-[#B89758]" />{fmtDateTime(ev.data_inizio)}{ev.data_fine && ` – ${fmtDateTime(ev.data_fine)}`}</div>
            <div className="flex items-center gap-2"><MapPin size={15} className="text-[#B89758]" />{ev.sede}{ev.indirizzo && ` · ${ev.indirizzo}`}</div>
          </div>
          <div className="flex items-center gap-4 mb-8">
            <EventBadge stato={ev.stato} testId="event-stato-badge" />
            <NSelect value={ev.stato} onChange={changeStato} options={EVENT_STATI} testId="event-stato-change-select" className="max-w-[230px] py-2" />
          </div>
          <div className="flex flex-wrap gap-3 mt-auto">
            <Link to={`/eventi/${id}/modifica`} className="btn-outline" data-testid="event-edit-button"><Pencil size={13} />Modifica</Link>
            <Link to={`/check-in?evento=${id}`} className="btn-gold" data-testid="event-open-checkin-button"><ScanLine size={13} />Apri check-in</Link>
            <a href={`/live/${id}`} target="_blank" rel="noreferrer" className="btn-outline" data-testid="event-live-screen-button"><MonitorPlay size={13} />Schermo live</a>
            <button className="btn-outline" onClick={exportXlsx} disabled={exporting} data-testid="event-export-excel-button"><FileSpreadsheet size={13} />{exporting ? "Esportazione…" : "Esporta Excel"}</button>
          </div>
        </div>
      </section>
      <Counters c={ev.counters} max={ev.max_partecipanti} />
      <div className="space-y-14 mt-14">
        <aside className="card-lux p-6 sm:p-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3" data-testid="event-info-panel">
          <p className="font-display text-2xl sm:col-span-2 lg:col-span-3">Dettagli</p>
          <Detail label="Descrizione">{ev.descrizione}</Detail>
          <Detail label="Istruzioni">{ev.istruzioni}</Detail>
          <Detail label="Contatti organizzativi">{ev.contatti_organizzativi}</Detail>
          <Detail label="Max partecipanti">{ev.max_partecipanti ? String(ev.max_partecipanti) : null}</Detail>
          {ev.link_mappa && <a href={ev.link_mappa} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 text-sm underline underline-offset-4 decoration-[#B89758]" data-testid="event-map-link">Apri mappa <ExternalLink size={12} /></a>}
          {ev.note_riservate && <div className="bg-[#F9F5EC] border-l-2 border-[#B89758] p-4"><Detail label="Note riservate">{ev.note_riservate}</Detail></div>}
        </aside>
        <EventTabs ev={ev} onChange={load} />
      </div>
    </div>
  );
}
