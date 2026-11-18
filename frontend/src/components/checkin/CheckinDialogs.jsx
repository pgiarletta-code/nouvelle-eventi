import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { api, errMsg, fieldErrors } from "@/lib/api";
import { ANOMALIE } from "@/lib/format";
import { Field, NSelect } from "@/components/ui-atelier";

const Shell = ({ open, onOpenChange, title, desc, testId, children }) => (
  <Dialog open={open} onOpenChange={onOpenChange}>
    <DialogContent className="max-w-lg rounded-none bg-[#FAF8F5] max-h-[92vh] overflow-y-auto" data-testid={testId}>
      <DialogHeader>
        <DialogTitle className="font-display text-3xl font-normal">{title}</DialogTitle>
        <DialogDescription className="text-sm text-[#736B63]">{desc}</DialogDescription>
      </DialogHeader>
      {children}
    </DialogContent>
  </Dialog>
);

export const NoteDialog = ({ target, onClose }) => {
  const [testo, setTesto] = useState("");
  useEffect(() => setTesto(""), [target]);
  const save = async () => {
    try { await api.post("/checkin/note", { invitation_id: target.invitation_id, testo }); toast.success("Nota salvata"); onClose(); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <Shell open={!!target} onOpenChange={(o) => !o && onClose()} title="Aggiungi nota" desc={target?.ospite} testId="checkin-note-dialog">
      <textarea value={testo} onChange={(e) => setTesto(e.target.value)} rows={4} className="input-lux" placeholder="Es. arrivata con la madre…" data-testid="checkin-note-input" />
      <button className="btn-primary w-full py-4" onClick={save} disabled={!testo.trim()} data-testid="checkin-note-save-button">Salva nota</button>
    </Shell>
  );
};

export const AnomalyDialog = ({ target, eventId, onClose }) => {
  const [tipo, setTipo] = useState("qr_illeggibile");
  const [testo, setTesto] = useState("");
  useEffect(() => { setTipo("qr_illeggibile"); setTesto(""); }, [target]);
  const save = async () => {
    try {
      await api.post("/checkin/anomalie", { event_id: eventId, invitation_id: target?.invitation_id || null, tipo, testo });
      toast.success("Anomalia segnalata"); onClose();
    } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <Shell open={!!target} onOpenChange={(o) => !o && onClose()} title="Segnala anomalia" desc={target?.ospite || "Anomalia generica sull'evento"} testId="checkin-anomaly-dialog">
      <div className="space-y-4">
        <Field label="Tipo"><NSelect value={tipo} onChange={setTipo} options={ANOMALIE} testId="checkin-anomaly-type-select" /></Field>
        <Field label="Descrizione"><textarea value={testo} onChange={(e) => setTesto(e.target.value)} rows={3} className="input-lux" data-testid="checkin-anomaly-text-input" /></Field>
        <button className="btn-primary w-full py-4" onClick={save} data-testid="checkin-anomaly-save-button">Invia segnalazione</button>
      </div>
    </Shell>
  );
};

const EMPTY = { nome: "", cognome: "", telefono: "", email: "", accompagnatori: 0, nota: "" };

export const UnlistedDialog = ({ open, onOpenChange, eventId, punto, onDone }) => {
  const [f, setF] = useState(EMPTY);
  const [errs, setErrs] = useState({});
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open) { setF(EMPTY); setErrs({}); } }, [open]);
  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const { data } = await api.post("/checkin/fuori-lista", { ...f, accompagnatori: Number(f.accompagnatori) || 0, event_id: eventId, punto_accesso: punto || null });
      onDone(data); onOpenChange(false);
    } catch (err) { setErrs(fieldErrors(err)); toast.error(errMsg(err)); } finally { setBusy(false); }
  };
  const inp = (k, props = {}) => <input value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} className="input-lux py-3" data-testid={`unlisted-${k}-input`} {...props} />;
  return (
    <Shell open={open} onOpenChange={onOpenChange} title="Ospite fuori lista" desc="Se email o telefono corrispondono a un contatto esistente verrà collegato; altrimenti sarà creato un nuovo contatto." testId="unlisted-dialog">
      <form onSubmit={save} className="space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <Field label="Nome" error={errs.nome}>{inp("nome")}</Field>
          <Field label="Cognome">{inp("cognome")}</Field>
        </div>
        <Field label="Telefono" error={errs.contatto}>{inp("telefono", { type: "tel" })}</Field>
        <Field label="Email">{inp("email", { type: "email" })}</Field>
        <Field label="Accompagnatori" error={errs.accompagnatori}>{inp("accompagnatori", { type: "number", min: 0, max: 10 })}</Field>
        <Field label="Nota">{inp("nota")}</Field>
        <button type="submit" disabled={busy} className="btn-primary w-full py-4" data-testid="unlisted-submit-button">{busy ? "Registrazione…" : "Registra ingresso"}</button>
      </form>
    </Shell>
  );
};
