import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Printer } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { api, currentSlug, errMsg } from "@/lib/api";
import { CANALI, fmtDateTime } from "@/lib/format";
import { NSelect } from "@/components/ui-atelier";
import TrackingCells from "@/components/TrackingCells";

const BlockBox = ({ d, onUpdate }) => {
  const [motivo, setMotivo] = useState("");
  const act = async (path, body, ok) => {
    try { onUpdate((await api.post(`/invitations/${d.id}/${path}`, body)).data); toast.success(ok); setMotivo(""); } catch (e) { toast.error(errMsg(e)); }
  };
  if (d.bloccato) return (
    <div className="bg-[#FEF2F2] border-l-2 border-[#EF4444] px-4 py-3 flex flex-wrap items-center gap-3" data-testid="invitation-detail-blocked">
      <div className="flex-1 text-[#991B1B]"><div className="font-semibold">Accesso bloccato · {fmtDateTime(d.bloccato_at)}</div>{d.bloccato_motivo && <div className="text-xs">{d.bloccato_motivo}</div>}</div>
      <button className="btn-outline btn-sm" onClick={() => act("sblocca", {}, "Accesso sbloccato")} data-testid="invitation-unblock-button">Sblocca accesso</button>
    </div>
  );
  return (
    <div className="flex flex-wrap gap-2 items-center">
      <input value={motivo} onChange={(e) => setMotivo(e.target.value)} placeholder="Motivo (facoltativo)" className="input-lux py-2 flex-1 min-w-[200px]" data-testid="invitation-block-reason-input" />
      <button className="btn-sm btn bg-[#991B1B] text-white hover:bg-[#7F1D1D]" onClick={() => act("blocca", { motivo }, "Accesso bloccato")} data-testid="invitation-block-button">Blocca accesso</button>
    </div>
  );
};

export default function InvitationDetailDialog({ inv, sessions, onClose, onChange }) {
  const [d, setD] = useState(null);
  useEffect(() => { if (inv) api.get(`/invitations/${inv.id}`).then((r) => setD(r.data)); else setD(null); }, [inv]);
  if (!inv) return null;
  const patch = async (body) => {
    try { await api.patch(`/invitations/${inv.id}`, body); setD((await api.get(`/invitations/${inv.id}`)).data); onChange(); toast.success("Invito aggiornato"); }
    catch (e) { toast.error(errMsg(e)); }
  };
  const resolve = async (i) => { setD((await api.patch(`/invitations/${inv.id}/assistenza/${i}`)).data); onChange(); };
  const sessionOpts = Object.fromEntries(sessions.map((s) => [s.id, s.nome]));
  return (
    <Dialog open={!!inv} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-2xl rounded-none bg-[#FAF8F5] max-h-[90vh] overflow-y-auto" data-testid="invitation-detail-dialog">
        <DialogHeader>
          <p className="eyebrow">Invito · {inv.alt_code}</p>
          <DialogTitle className="font-display text-3xl font-normal">{inv.contatto.nome} {inv.contatto.cognome}</DialogTitle>
          <DialogDescription className="text-sm text-[#736B63]">Stato, assegnazioni, richieste e tracciamento email.</DialogDescription>
        </DialogHeader>
        {!d ? <div className="eyebrow">Caricamento…</div> : (
          <div className="space-y-8 text-sm">
            <div className="grid sm:grid-cols-2 gap-4">
              {sessions.length > 0 && (
                <label><span className="eyebrow block mb-2">Sessione assegnata</span>
                  <NSelect value={d.session_id || ""} onChange={(v) => patch({ session_id: v || null })} options={sessionOpts} placeholder="Nessuna" testId="invitation-detail-session-select" /></label>
              )}
              <label><span className="eyebrow block mb-2">Canale preferito</span>
                <NSelect value={d.canale_preferito || ""} onChange={(v) => patch({ canale_preferito: v || null })} options={CANALI} placeholder="Non indicato" testId="invitation-detail-channel-select" /></label>
            </div>
            <BlockBox d={d} onUpdate={(nd) => { setD(nd); onChange(); }} />
            {(d.checkin_fuori_fascia || d.checkin_autorizzato_manualmente) && (
              <div className="bg-[#FFFBEB] border-l-2 border-[#F59E0B] px-4 py-3 text-[#92400E]" data-testid="invitation-detail-checkin-flags">
                {d.checkin_autorizzato_manualmente && <div>Accesso manualmente autorizzato</div>}
                {d.checkin_fuori_fascia && <div>Ingresso fuori fascia</div>}
              </div>
            )}
            <div>
              <p className="eyebrow mb-3">Tracciamento email</p>
              <TrackingCells summary={d.tracking_summary} testId="invitation-detail-tracking" />
            </div>
            <div>
              <p className="eyebrow mb-3">Richieste di assistenza</p>
              {d.richieste_assistenza.length === 0 ? <p className="text-[#8C8379]">Nessuna richiesta.</p> : (
                <ul className="space-y-2" data-testid="invitation-detail-assistance">
                  {d.richieste_assistenza.map((r, i) => (
                    <li key={i} className={`p-3 border ${r.gestita ? "border-[#EBE3D7] text-[#8C8379]" : "border-[#F59E0B] bg-white"}`}>
                      <div className="text-xs text-[#8C8379] mb-1">{fmtDateTime(r.at)}{r.gestita ? " · gestita" : ""}</div>{r.messaggio}
                      {!r.gestita && <button className="btn-ghost btn-sm mt-2" onClick={() => resolve(i)} data-testid={`assistance-resolve-${i}`}>Segna come gestita</button>}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <p className="eyebrow mb-3">Storico invii</p>
              <ul className="space-y-1 text-xs" data-testid="invitation-detail-sends">
                {d.invii.length === 0 && <li className="text-[#8C8379]">Nessun invio.</li>}
                {d.invii.map((s, i) => <li key={i}>{fmtDateTime(s.at)} · {CANALI[s.canale]} · {s.tipo || "invito"} · {s.esito}{s.motivo ? ` (${s.motivo})` : ""}</li>)}
              </ul>
            </div>
            <a href={`/${currentSlug()}/invito/${inv.token}/stampa`} target="_blank" rel="noreferrer" className="btn-outline" data-testid="invitation-detail-print-link"><Printer size={13} />Versione stampabile</a>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
