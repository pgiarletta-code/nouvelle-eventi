import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { Checkbox } from "@/components/ui/checkbox";
import { api, errMsg } from "@/lib/api";
import { FONTI } from "@/lib/format";
import { Field, NSelect } from "@/components/ui-atelier";
import DateField from "@/components/DateField";

const EMPTY = { nome: "", cognome: "", email: "", telefono: "", tipo: "lead", fonte: "manuale", sede: "", data_nozze: "", consenso_whatsapp: false, consenso_newsletter: false, note: "",
  provincia: "", regione: "", campagna_meta: "", collezione_interesse: "", appuntamento_effettuato: false, data_appuntamento: "", fascia_valore: "", data_acquisizione: "" };
const FASCE = { bassa: "Bassa", media: "Media", alta: "Alta", premium: "Premium" };

export default function ContactFormDialog({ open, onOpenChange, contact, onSaved }) {
  const [f, setF] = useState(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open) { setF(contact ? { ...EMPTY, ...Object.fromEntries(Object.keys(EMPTY).map((k) => [k, contact[k] ?? EMPTY[k]])) } : EMPTY); setError(""); }
  }, [open, contact]);

  const set = (k) => (v) => setF((p) => ({ ...p, [k]: v?.target ? v.target.value : v }));
  const submit = async (e) => {
    e.preventDefault();
    if (!f.email.trim() && !f.telefono.trim()) return setError("Inserisci almeno email o telefono");
    setBusy(true);
    try {
      const payload = { ...f, data_nozze: f.data_nozze || null, data_appuntamento: f.data_appuntamento || null, data_acquisizione: f.data_acquisizione || null };
      const { data } = contact ? await api.put(`/contacts/${contact.id}`, payload) : await api.post("/contacts", payload);
      toast.success(contact ? "Contatto aggiornato" : "Contatto salvato");
      onSaved(data);
      onOpenChange(false);
    } catch (err) { setError(errMsg(err)); } finally { setBusy(false); }
  };
  const inp = (k, props = {}) => <input value={f[k]} onChange={set(k)} className="input-lux" data-testid={`contact-${k}-input`} {...props} />;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl rounded-none bg-[#FAF8F5] max-h-[92vh] overflow-y-auto" data-testid="contact-form-dialog">
        <DialogHeader>
          <p className="eyebrow">Anagrafica</p>
          <DialogTitle className="font-display text-3xl font-normal">{contact ? "Modifica contatto" : "Nuovo contatto"}</DialogTitle>
          <DialogDescription className="text-sm text-[#736B63]">Email o telefono sono necessari per l'invio degli inviti.</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} noValidate className="grid sm:grid-cols-2 gap-5 mt-2" data-testid="contact-form">
          <Field label="Nome">{inp("nome")}</Field>
          <Field label="Cognome">{inp("cognome")}</Field>
          <Field label="Email">{inp("email", { type: "email" })}</Field>
          <Field label="Telefono">{inp("telefono", { type: "tel", placeholder: "+39 333 …" })}</Field>
          <Field label="Tipo"><NSelect value={f.tipo} onChange={set("tipo")} options={{ cliente: "Cliente", lead: "Lead" }} testId="contact-tipo-select" /></Field>
          <Field label="Fonte"><NSelect value={f.fonte} onChange={set("fonte")} options={FONTI} testId="contact-fonte-select" /></Field>
          <Field label="Sede">{inp("sede", { placeholder: "Salerno" })}</Field>
          <Field label="Data nozze"><DateField value={f.data_nozze || ""} onChange={(v) => setF((c) => ({ ...c, data_nozze: v }))} testId="contact-data_nozze-input" /></Field>
          <Field label="Provincia">{inp("provincia", { placeholder: "SA", maxLength: 2 })}</Field>
          <Field label="Regione">{inp("regione", { placeholder: "Campania" })}</Field>
          <Field label="Campagna Meta">{inp("campagna_meta")}</Field>
          <Field label="Collezione di interesse">{inp("collezione_interesse", { placeholder: "Sposa 2027" })}</Field>
          <Field label="Fascia di valore"><NSelect value={f.fascia_valore} onChange={set("fascia_valore")} options={FASCE} placeholder="Non indicata" testId="contact-fascia-select" /></Field>
          <Field label="Data acquisizione lead"><DateField value={f.data_acquisizione || ""} onChange={(v) => setF((c) => ({ ...c, data_acquisizione: v }))} testId="contact-data_acquisizione-input" /></Field>
          <label className="flex items-center gap-3 text-sm"><Checkbox checked={f.appuntamento_effettuato} onCheckedChange={(v) => set("appuntamento_effettuato")(!!v)} data-testid="contact-appuntamento-checkbox" />Appuntamento effettuato</label>
          <Field label="Data appuntamento"><DateField value={f.data_appuntamento || ""} onChange={(v) => setF((c) => ({ ...c, data_appuntamento: v }))} testId="contact-data_appuntamento-input" /></Field>
          <label className="flex items-center gap-3 text-sm"><Checkbox checked={f.consenso_whatsapp} onCheckedChange={(v) => set("consenso_whatsapp")(!!v)} data-testid="contact-consenso-whatsapp" />Consenso WhatsApp</label>
          <label className="flex items-center gap-3 text-sm"><Checkbox checked={f.consenso_newsletter} onCheckedChange={(v) => set("consenso_newsletter")(!!v)} data-testid="contact-consenso-newsletter" />Consenso newsletter</label>
          <div className="sm:col-span-2"><Field label="Note"><textarea value={f.note} onChange={set("note")} rows={3} className="input-lux" data-testid="contact-note-input" /></Field></div>
          {error && <div className="sm:col-span-2 border-l-2 border-[#EF4444] bg-[#FEF2F2] px-4 py-3 text-sm text-[#991B1B]" data-testid="contact-form-error">{error}</div>}
          <div className="sm:col-span-2 flex justify-end gap-3">
            <button type="button" className="btn-outline" onClick={() => onOpenChange(false)} data-testid="contact-form-cancel-button">Annulla</button>
            <button type="submit" className="btn-primary" disabled={busy} data-testid="contact-form-submit-button">{busy ? "Salvataggio…" : "Salva contatto"}</button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
