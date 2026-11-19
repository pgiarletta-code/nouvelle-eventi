import { useAuth } from "@/context/AuthContext";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CalendarDays, MapPin, Plus, Search } from "lucide-react";
import { api, assetUrl } from "@/lib/api";
import { EVENT_STATI, fmtDateTime } from "@/lib/format";
import { EventBadge } from "@/components/StatusBadge";
import { Empty, PageHeader } from "@/components/ui-atelier";

const TABS = { "": "Tutti", ...EVENT_STATI };

const EventCard = ({ ev, i }) => {
  const c = ev.counters;
  const { user } = useAuth();
  const pct = ev.max_partecipanti ? Math.min(100, Math.round((c.posti_confermati / ev.max_partecipanti) * 100)) : null;
  return (
    <Link to={`/eventi/${ev.id}`} className="group card-lux block fade-up hover:border-[#DDD2C1]" style={{ animationDelay: `${i * 60}ms`, transition: "border-color .2s" }} data-testid={`event-card-${ev.codice}`}>
      <div className="aspect-[16/9] overflow-hidden bg-[#F5EFE6]">
        {ev.cover_url
          ? <img src={assetUrl(ev.cover_url)} alt={ev.nome} className="h-full w-full object-cover group-hover:scale-[1.03]" style={{ transition: "transform .8s" }} />
          : <div className="h-full grid place-items-center font-display text-3xl text-[#DDD2C1] tracking-[0.3em]">{(user?.tenant?.nome || "AS").split(" ").map((w) => w[0]).join("").slice(0, 3)}</div>}
      </div>
      <div className="p-6 sm:p-7">
        <div className="flex items-center justify-between gap-3 mb-4">
          <span className="eyebrow">{ev.tipologia_label} · {ev.codice}</span>
          <EventBadge stato={ev.stato} />
        </div>
        <h3 className="font-display text-2xl sm:text-3xl leading-tight mb-4">{ev.nome}</h3>
        <div className="space-y-1.5 text-sm text-[#57514A]">
          <div className="flex items-center gap-2"><CalendarDays size={14} className="text-[#B89758]" />{fmtDateTime(ev.data_inizio)}</div>
          <div className="flex items-center gap-2"><MapPin size={14} className="text-[#B89758]" />{ev.sede}</div>
        </div>
        <div className="mt-6 grid grid-cols-3 border-t border-[#EBE3D7] pt-4 text-center">
          {[["Invitati", c.invitati], ["Confermati", c.confermati], ["Entrati", c.entrati]].map(([l, v]) => (
            <div key={l}><div className="font-display text-2xl">{v}</div><div className="text-[10px] uppercase tracking-[0.16em] text-[#8C8379]">{l}</div></div>
          ))}
        </div>
        {pct !== null && (
          <div className="mt-4">
            <div className="h-[3px] bg-[#F5EFE6]"><div className="h-full bg-[#B89758]" style={{ width: `${pct}%` }} /></div>
            <div className="mt-1.5 text-[11px] text-[#8C8379]">{c.posti_confermati} / {ev.max_partecipanti} posti confermati</div>
          </div>
        )}
      </div>
    </Link>
  );
};

export default function Dashboard() {
  const [events, setEvents] = useState(null);
  const [stato, setStato] = useState("");
  const [q, setQ] = useState("");

  useEffect(() => {
    const t = setTimeout(() => api.get("/events", { params: { stato, q } }).then((r) => setEvents(r.data)), 200);
    return () => clearTimeout(t);
  }, [stato, q]);

  return (
    <div data-testid="dashboard-page">
      <PageHeader eyebrow="Calendario dell'atelier" title="Eventi">
        <Link to="/eventi/nuovo" className="btn-primary" data-testid="event-create-button"><Plus size={14} />Nuovo evento</Link>
      </PageHeader>
      <div className="flex flex-col lg:flex-row lg:items-center gap-4 mb-10">
        <div className="flex flex-wrap gap-1 flex-1">
          {Object.entries(TABS).map(([k, v]) => (
            <button key={k || "all"} onClick={() => setStato(k)} data-testid={`event-filter-${k || "tutti"}`}
              className={`whitespace-nowrap px-4 py-2 text-[11px] uppercase tracking-[0.14em] border ${stato === k ? "bg-[#1A1816] text-[#FAF8F5] border-[#1A1816]" : "border-transparent text-[#57514A] hover:border-[#DDD2C1]"}`}>{v}</button>
          ))}
        </div>
        <div className="relative lg:w-72">
          <Search size={14} className="absolute left-4 top-1/2 -translate-y-1/2 text-[#8C8379]" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Cerca per nome, codice, sede" className="input-lux pl-10" data-testid="event-search-input" />
        </div>
      </div>
      {events === null ? <div className="eyebrow">Caricamento…</div> : events.length === 0 ? <Empty text="Nessun evento trovato." testId="events-empty" /> : (
        <div className="grid gap-8 md:grid-cols-2 xl:grid-cols-3" data-testid="events-grid">
          {events.map((ev, i) => <EventCard key={ev.id} ev={ev} i={i} />)}
        </div>
      )}
    </div>
  );
}
