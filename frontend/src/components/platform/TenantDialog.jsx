import { useState } from "react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { api, errMsg, fieldErrors } from "@/lib/api";

const TEXT = [["nome", "Nome cliente *"], ["slug", "Slug (URL) *"], ["sender_name", "Nome mittente email"], ["reply_to", "Email di risposta (reply-to)"],
  ["atelier_email", "Email contatto"], ["atelier_telefono", "Telefono"], ["custom_host", "Dominio personalizzato (opzionale)"]];

export function TenantDialog({ tenant, onClose, onSaved }) {
  const isNew = !tenant.id;
  const [f, setF] = useState({ colore_primario: "#1A1816", colore_accento: "#B89758", ...tenant });
  const [errs, setErrs] = useState({});
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const save = async (e) => {
    e.preventDefault();
    setBusy(true); setErrs({});
    const body = Object.fromEntries(["nome", "slug", "custom_host", "sender_name", "reply_to", "colore_primario", "colore_accento", "privacy_text", "atelier_indirizzi", "atelier_telefono", "atelier_email"].map((k) => [k, f[k] ?? ""]));
    try {
      const { data } = isNew ? await api.post("/platform/tenants", body) : await api.put(`/platform/tenants/${tenant.id}`, body);
      if (f.logo instanceof File) {
        const fd = new FormData(); fd.append("file", f.logo);
        await api.post(`/platform/tenants/${data.id}/logo`, fd);
      }
      toast.success(isNew ? "Cliente creato" : "Cliente aggiornato");
      onSaved();
    } catch (err) { setErrs(fieldErrors(err)); toast.error(errMsg(err)); } finally { setBusy(false); }
  };
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-2xl rounded-none max-h-[90vh] overflow-y-auto" data-testid="tenant-dialog">
        <DialogTitle className="font-display text-3xl font-normal">{isNew ? "Nuovo cliente" : `Modifica ${tenant.nome}`}</DialogTitle>
        <form onSubmit={save} className="grid sm:grid-cols-2 gap-5 mt-4">
          {TEXT.map(([k, l]) => (
            <label key={k} className="block">
              <span className="eyebrow block mb-2">{l}</span>
              <input value={f[k] || ""} onChange={set(k)} className="input-lux" data-testid={`tenant-${k}-input`} />
              {errs[k] && <span className="text-xs text-[#991B1B]" data-testid={`tenant-${k}-error`}>{errs[k]}</span>}
            </label>
          ))}
          {[["colore_primario", "Colore primario"], ["colore_accento", "Colore accento"]].map(([k, l]) => (
            <label key={k} className="block">
              <span className="eyebrow block mb-2">{l}</span>
              <span className="flex gap-2"><input type="color" value={f[k]} onChange={set(k)} className="h-12 w-14 border border-[#DDD2C1]" data-testid={`tenant-${k}-picker`} />
                <input value={f[k]} onChange={set(k)} className="input-lux" data-testid={`tenant-${k}-input`} /></span>
              {errs[k] && <span className="text-xs text-[#991B1B]" data-testid={`tenant-${k}-error`}>{errs[k]}</span>}
            </label>
          ))}
          <label className="block sm:col-span-2">
            <span className="eyebrow block mb-2">Logo (PNG, JPG o WEBP)</span>
            <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => setF({ ...f, logo: e.target.files[0] })} className="text-sm" data-testid="tenant-logo-input" />
          </label>
          <label className="block sm:col-span-2">
            <span className="eyebrow block mb-2">Indirizzi</span>
            <textarea rows={2} value={f.atelier_indirizzi || ""} onChange={set("atelier_indirizzi")} className="input-lux" data-testid="tenant-indirizzi-input" />
          </label>
          <label className="block sm:col-span-2">
            <span className="eyebrow block mb-2">Informativa privacy</span>
            <textarea rows={5} value={f.privacy_text || ""} onChange={set("privacy_text")} className="input-lux text-sm" data-testid="tenant-privacy-input" />
          </label>
          <div className="sm:col-span-2 flex justify-end gap-3">
            <button type="button" className="btn-ghost" onClick={onClose}>Annulla</button>
            <button type="submit" disabled={busy} className="btn-primary" data-testid="tenant-save-button">{busy ? "Salvataggio…" : "Salva"}</button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
