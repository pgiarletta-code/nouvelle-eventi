import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Copy, ExternalLink, Mail, MessageCircle, Search, UserPlus } from "lucide-react";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { Checkbox } from "@/components/ui/checkbox";
import { api, errMsg } from "@/lib/api";
import { CANALI, INVITO_STATI, fmtDateTime } from "@/lib/format";
import { InvitoBadge } from "@/components/StatusBadge";
import { Empty, NSelect } from "@/components/ui-atelier";
import InviteWizard from "@/components/event/InviteWizard";
import InvitationDetailDialog from "@/components/event/InvitationDetailDialog";

const WhatsAppButton = ({ inv, onSent }) => {
  if (!inv.whatsapp_url) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>
          <span tabIndex={0} title="Telefono mancante" data-testid={`invitation-whatsapp-disabled-${inv.id}`}>
            <button className="btn-outline btn-sm pointer-events-none" disabled><MessageCircle size={12} />WhatsApp</button>
          </span>
        </TooltipTrigger>
        <TooltipContent>Telefono mancante</TooltipContent>
      </Tooltip>
    );
  }
  const click = () => api.post(`/invitations/${inv.id}/whatsapp`).then(onSent).catch((e) => toast.error(errMsg(e)));
  return (
    <a href={inv.whatsapp_url} target="_blank" rel="noreferrer" onClick={click} className="btn-outline btn-sm" data-testid={`invitation-whatsapp-button-${inv.id}`}>
      <MessageCircle size={12} />WhatsApp
    </a>
  );
};

const Row = ({ inv, selected, toggle, sendEmail, reload, openDetail }) => {
  const c = inv.contatto;
  const copy = () => navigator.clipboard?.writeText(inv.link).then(() => toast.success("Link copiato"));
  return (
    <tr className="border-t border-[#EBE3D7] align-top hover:bg-[#FAF8F5]" data-testid={`invitation-row-${inv.alt_code}`}>
      <td className="py-4 pl-4 pr-2"><Checkbox checked={selected} onCheckedChange={toggle} data-testid={`invitation-select-${inv.id}`} /></td>
      <td className="py-4 px-3">
        <Link to={`/contatti/${c.id}`} className="font-medium hover:underline underline-offset-4">{c.nome} {c.cognome}</Link>
        <div className="text-xs text-[#8C8379] mt-0.5">{c.email || "—"} · {c.telefono || "—"}</div>
      </td>
      <td className="py-4 px-3">
        <InvitoBadge stato={inv.stato} testId={`invitation-status-${inv.alt_code}`} />
        {inv.bloccato && <div className="mt-1 text-[10px] uppercase tracking-[0.14em] font-semibold text-[#991B1B]" data-testid={`invitation-blocked-${inv.alt_code}`}>Accesso bloccato</div>}
        {inv.fuori_lista && <div className="mt-1 text-[10px] uppercase tracking-[0.14em] font-semibold text-[#92400E]" data-testid={`invitation-unlisted-${inv.alt_code}`}>Fuori lista</div>}
        {inv.stato === "errore" && inv.errore_motivo && <div className="text-xs text-[#991B1B] mt-1.5" data-testid={`invitation-error-${inv.alt_code}`}>{inv.errore_motivo}</div>}
      </td>
      <td className="py-4 px-3 text-xs text-[#57514A]">
        <div data-testid={`invitation-channel-${inv.alt_code}`}>{CANALI[inv.canale] || "—"}</div>
        <div className="text-[#8C8379]">{inv.data_invio ? fmtDateTime(inv.data_invio) : ""}</div>
      </td>
      <td className="py-4 px-3 text-center">{inv.accompagnatori ? `+${inv.accompagnatori}` : "—"}</td>
      <td className="py-4 px-3 text-xs" data-testid={`invitation-session-${inv.alt_code}`}>{inv.sessione ? inv.sessione.split(" · ")[0] : "—"}
        {inv.assistenza_aperte > 0 && <button onClick={openDetail} className="block mt-1.5 text-[10px] uppercase tracking-[0.12em] font-semibold bg-[#FFFBEB] text-[#92400E] border border-[#FCD34D] px-2 py-0.5" data-testid={`invitation-assistance-badge-${inv.alt_code}`}>Richiesta assistenza</button>}
      </td>
      <td className="py-4 px-3 font-code text-xs tracking-widest" data-testid={`invitation-code-${inv.id}`}>{inv.alt_code}</td>
      <td className="py-4 px-3 text-xs text-[#57514A]">{inv.entrato_at ? fmtDateTime(inv.entrato_at) : "—"}</td>
      <td className="py-4 pr-4 pl-3">
        <div className="flex flex-nowrap gap-2 justify-end">
          <button className="btn-ghost btn-sm" onClick={openDetail} data-testid={`invitation-detail-button-${inv.id}`}>Dettagli</button>
          <button className="btn-outline btn-sm" onClick={() => sendEmail([inv.id])} data-testid={`invitation-email-button-${inv.id}`}><Mail size={12} />Invia email</button>
          <WhatsAppButton inv={inv} onSent={reload} />
          <button className="btn-ghost btn-sm" onClick={copy} title="Copia link" data-testid={`invitation-copy-link-${inv.id}`}><Copy size={13} /></button>
          <a className="btn-ghost btn-sm" href={inv.link} target="_blank" rel="noreferrer" title="Apri invito" data-testid={`invitation-open-link-${inv.id}`}><ExternalLink size={13} /></a>
        </div>
      </td>
    </tr>
  );
};

export default function InvitationsPanel({ eventId, sessions = [], onChange }) {
  const [detail, setDetail] = useState(null);
  const [invs, setInvs] = useState(null);
  const [q, setQ] = useState("");
  const [stato, setStato] = useState("");
  const [sel, setSel] = useState(new Set());
  const [open, setOpen] = useState(false);
  const [sending, setSending] = useState(false);

  const load = useCallback(() => api.get(`/events/${eventId}/invitations`, { params: { q, stato } }).then((r) => setInvs(r.data)), [eventId, q, stato]);
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t); }, [load]);
  const reload = () => { load(); onChange(); };

  const sendEmail = async (ids) => {
    setSending(true);
    try {
      const { data } = await api.post("/invitations/send-email", { invitation_ids: ids });
      data.errori ? toast.warning(data.message) : toast.success(data.message);
      setSel(new Set());
      reload();
    } catch (e) { toast.error(errMsg(e)); } finally { setSending(false); }
  };

  const toggle = (id) => setSel((p) => { const n = new Set(p); n.has(id) ? n.delete(id) : n.add(id); return n; });
  const allSel = invs?.length > 0 && invs.every((i) => sel.has(i.id));

  return (
    <TooltipProvider delayDuration={100}>
      <section data-testid="invitations-panel">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-6">
          <div><p className="eyebrow mb-2">Lista ospiti</p><h2 className="font-display text-3xl sm:text-4xl">Inviti</h2></div>
          <div className="flex flex-wrap gap-3">
            <button className="btn-outline" disabled={!sel.size || sending} onClick={() => sendEmail([...sel])} data-testid="invitations-bulk-email-button">
              <Mail size={13} />{sending ? "Invio…" : `Invia email${sel.size ? ` (${sel.size})` : ""}`}
            </button>
            <button className="btn-primary" onClick={() => setOpen(true)} data-testid="open-add-invitees-button"><UserPlus size={13} />Aggiungi invitati</button>
          </div>
        </div>
        <div className="flex flex-col sm:flex-row gap-3 mb-4">
          <div className="relative flex-1">
            <Search size={14} className="absolute left-4 top-1/2 -translate-y-1/2 text-[#8C8379]" />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Cerca ospite o codice" className="input-lux pl-10" data-testid="invitations-search-input" />
          </div>
          <NSelect value={stato} onChange={setStato} options={INVITO_STATI} placeholder="Tutti gli stati" testId="invitations-status-filter" className="sm:w-56" />
        </div>
        {invs === null ? <div className="eyebrow">Caricamento…</div> : invs.length === 0 ? <Empty text="Nessun invito. Aggiungi gli invitati per iniziare." testId="invitations-empty" /> : (
          <div className="card-lux overflow-x-auto">
            <table className="w-full text-sm min-w-[980px]" data-testid="invitations-table">
              <thead><tr className="text-left">
                <th className="py-3 pl-4 pr-2 w-8"><Checkbox checked={allSel} onCheckedChange={() => setSel(allSel ? new Set() : new Set(invs.map((i) => i.id)))} data-testid="invitations-select-all" /></th>
                {["Ospite", "Stato", "Canale / invio", "Acc.", "Sessione", "Codice", "Ingresso", ""].map((h) => <th key={h} className="py-3 px-3 eyebrow font-semibold">{h}</th>)}
              </tr></thead>
              <tbody>{invs.map((inv) => <Row key={inv.id} inv={inv} selected={sel.has(inv.id)} toggle={() => toggle(inv.id)} sendEmail={sendEmail} reload={reload} openDetail={() => setDetail(inv)} />)}</tbody>
            </table>
          </div>
        )}
        <InviteWizard eventId={eventId} sessions={sessions} open={open} onOpenChange={setOpen} onAdded={reload} />
        <InvitationDetailDialog inv={detail} sessions={sessions} onClose={() => setDetail(null)} onChange={reload} />
      </section>
    </TooltipProvider>
  );
}
