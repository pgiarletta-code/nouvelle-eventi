import { useState } from "react";
import { toast } from "sonner";
import { BellRing } from "lucide-react";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { api, errMsg } from "@/lib/api";
import { toRomeInput } from "@/lib/format";
import InvitationsPanel from "@/components/event/InvitationsPanel";
import SessionsPanel from "@/components/event/SessionsPanel";
import WaitlistPanel from "@/components/event/WaitlistPanel";
import TestiPanel from "@/components/event/TestiPanel";
import AccessPanel from "@/components/event/AccessPanel";
import ReportPanel from "@/components/event/ReportPanel";
import RegistrationPanel from "@/components/event/RegistrationPanel";
import WhatsAppReminderPanel from "@/components/event/WhatsAppReminderPanel";

const Promemoria = ({ ev, onChange }) => {
  const [on, setOn] = useState(ev.promemoria_attivo !== false);
  const [busy, setBusy] = useState(false);
  const toggle = async (v) => {
    setOn(v);
    try { await api.patch(`/events/${ev.id}/promemoria`, { attivo: v }); toast.success(v ? "Promemoria automatico attivo" : "Promemoria automatico disattivato"); }
    catch (e) { setOn(!v); toast.error(errMsg(e)); }
  };
  const sendNow = async () => {
    setBusy(true);
    try { const { data } = await api.post(`/events/${ev.id}/promemoria/invia`); toast.success(data.message); onChange(); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <div className="card-lux p-5 flex flex-col sm:flex-row sm:items-center gap-4 mb-8" data-testid="reminder-card">
      <BellRing size={18} className="text-[#B89758]" />
      <div className="flex-1 text-sm"><span className="font-medium">Promemoria email</span> · inviato automaticamente alle 09:00 del giorno prima ai confermati con email (una sola volta per invito).</div>
      <label className="flex items-center gap-2 text-xs uppercase tracking-[0.14em]"><Switch checked={on} onCheckedChange={toggle} data-testid="reminder-toggle" />{on ? "Attivo" : "Disattivo"}</label>
      <button className="btn-outline btn-sm py-3" onClick={sendNow} disabled={busy} data-testid="reminder-send-now-button">{busy ? "Invio…" : "Invia promemoria ora"}</button>
    </div>
  );
};

const trig = "rounded-none px-5 py-3 text-[11px] uppercase tracking-[0.16em] data-[state=active]:bg-[#1A1816] data-[state=active]:text-[#FAF8F5] data-[state=active]:shadow-none";

export default function EventTabs({ ev, onChange }) {
  return (
    <section>
      <Promemoria ev={ev} onChange={onChange} />
      <Tabs defaultValue="inviti">
        <TabsList className="bg-transparent border border-[#DDD2C1] rounded-none p-0 h-auto mb-8 flex-wrap justify-start">
          <TabsTrigger value="inviti" className={trig} data-testid="event-tab-inviti">Inviti</TabsTrigger>
          <TabsTrigger value="sessioni" className={trig} data-testid="event-tab-sessioni">Sessioni ({ev.sessioni?.length || 0})</TabsTrigger>
          <TabsTrigger value="attesa" className={trig} data-testid="event-tab-attesa">Lista d'attesa ({ev.counters.in_attesa || 0})</TabsTrigger>
          <TabsTrigger value="testi" className={trig} data-testid="event-tab-testi">Testi invito</TabsTrigger>
          <TabsTrigger value="accessi" className={trig} data-testid="event-tab-accessi">Accessi</TabsTrigger>
          <TabsTrigger value="report" className={trig} data-testid="event-tab-report">Report</TabsTrigger>
          <TabsTrigger value="iscrizione" className={trig} data-testid="event-tab-iscrizione">Iscrizione pubblica</TabsTrigger>
          <TabsTrigger value="promemoria-wa" className={trig} data-testid="event-tab-promemoria-whatsapp">Promemoria WhatsApp</TabsTrigger>
        </TabsList>
        <TabsContent value="inviti"><InvitationsPanel eventId={ev.id} sessions={ev.sessioni || []} onChange={onChange} /></TabsContent>
        <TabsContent value="sessioni"><SessionsPanel eventId={ev.id} eventStart={toRomeInput(ev.data_inizio).slice(0, 10)} onChange={onChange} /></TabsContent>
        <TabsContent value="attesa"><WaitlistPanel eventId={ev.id} onChange={onChange} /></TabsContent>
        <TabsContent value="testi"><TestiPanel eventId={ev.id} /></TabsContent>
        <TabsContent value="accessi"><AccessPanel ev={ev} onChange={onChange} /></TabsContent>
        <TabsContent value="report"><ReportPanel eventId={ev.id} /></TabsContent>
        <TabsContent value="iscrizione"><RegistrationPanel ev={ev} onChange={onChange} /></TabsContent>
        <TabsContent value="promemoria-wa"><WhatsAppReminderPanel eventId={ev.id} /></TabsContent>
      </Tabs>
    </section>
  );
}
