import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { api, errMsg } from "@/lib/api";
import { FU_STATI, FU_TIPI } from "@/lib/format";
import { Field, NSelect } from "@/components/ui-atelier";
import DateField from "@/components/DateField";

const EMPTY = { tipo: "appuntamento", data: "", data_scadenza: "", esito: "", nota: "", stato: "da_contattare" };

export default function FollowUpDialog({ target, contactId, onClose, onSaved }) {
  const [f, setF] = useState(EMPTY);
  useEffect(() => setF(EMPTY), [target]);
  const save = async (e) => {
    e.preventDefault();
    try {
      await api.post("/followups", { ...f, data: f.data || null, data_scadenza: f.data_scadenza || null, contact_id: contactId, event_id: target.event_id });
      toast.success("Follow-up aggiunto"); onSaved(); onClose();
    } catch (err) { toast.error(errMsg(err)); }
  };
  const set = (k) => (v) => setF({ ...f, [k]: v });
  return (
    <Dialog open={!!target} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-lg rounded-none bg-[#FAF8F5]" data-testid="followup-dialog">
        <DialogHeader>
          <DialogTitle className="font-display text-3xl font-normal">Nuovo follow-up</DialogTitle>
          <DialogDescription className="text-sm text-[#736B63]">Evento collegato: {target?.evento}</DialogDescription>
        </DialogHeader>
        <form onSubmit={save} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <Field label="Tipo"><NSelect value={f.tipo} onChange={set("tipo")} options={FU_TIPI} testId="followup-type-select" /></Field>
            <Field label="Data attività"><DateField value={f.data} onChange={set("data")} testId="followup-date-input" /></Field>
          </div>
          <Field label="Data scadenza" hint="Compare nel riepilogo email del mattino"><DateField value={f.data_scadenza} onChange={set("data_scadenza")} testId="followup-scadenza-input" /></Field>
          <Field label="Esito"><input value={f.esito} onChange={(e) => set("esito")(e.target.value)} className="input-lux" placeholder="Es. prova fissata" data-testid="followup-esito-input" /></Field>
          <Field label="Nota"><textarea value={f.nota} onChange={(e) => set("nota")(e.target.value)} rows={3} className="input-lux" data-testid="followup-nota-input" /></Field>
          <Field label="Stato"><NSelect value={f.stato} onChange={set("stato")} options={FU_STATI} testId="followup-stato-select" /></Field>
          <button type="submit" className="btn-primary w-full" data-testid="followup-save-button">Salva follow-up</button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
