import { useState } from "react";
import { KeyRound } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { api, errMsg, fieldErrors } from "@/lib/api";

const EMPTY = { current_password: "", new_password: "", confirm: "" };

export function ChangePasswordButton({ className = "btn-ghost", label = true, testId = "change-password-button" }) {
  const [open, setOpen] = useState(false);
  const [f, setF] = useState(EMPTY);
  const [errs, setErrs] = useState({});
  const [busy, setBusy] = useState(false);
  const close = () => { setOpen(false); setF(EMPTY); setErrs({}); };
  const submit = async (e) => {
    e.preventDefault();
    if (f.new_password.length < 8) return setErrs({ new_password: "La password deve avere almeno 8 caratteri" });
    if (f.new_password !== f.confirm) return setErrs({ confirm: "Le password non coincidono" });
    setBusy(true);
    try { await api.post("/auth/change-password", { current_password: f.current_password, new_password: f.new_password }); toast.success("Password aggiornata"); close(); }
    catch (x) { setErrs(fieldErrors(x)); toast.error(errMsg(x)); } finally { setBusy(false); }
  };
  const field = (k, l, ac) => (
    <label className="block">
      <span className="eyebrow block mb-2">{l}</span>
      <input type="password" autoComplete={ac} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} className="input-lux" data-testid={`change-${k}-input`} />
      {errs[k] && <span className="block mt-1 text-sm text-[#991B1B]" data-testid={`change-${k}-error`}>{errs[k]}</span>}
    </label>
  );
  return (
    <>
      <button type="button" className={className} onClick={() => setOpen(true)} title="Cambia password" data-testid={testId}>
        <KeyRound size={15} />{label && <span className="hidden sm:inline">Cambia password</span>}
      </button>
      <Dialog open={open} onOpenChange={(o) => !o && close()}>
        <DialogContent className="max-w-md rounded-none" data-testid="change-password-dialog">
          <DialogTitle className="font-display text-3xl">Cambia password</DialogTitle>
          <form onSubmit={submit} className="space-y-5 mt-2">
            {field("current_password", "Password attuale", "current-password")}
            {field("new_password", "Nuova password (min. 8 caratteri)", "new-password")}
            {field("confirm", "Conferma nuova password", "new-password")}
            <div className="flex justify-end gap-3">
              <button type="button" className="btn-ghost" onClick={close}>Annulla</button>
              <button type="submit" disabled={busy} className="btn-primary" data-testid="change-password-submit">{busy ? "Salvataggio…" : "Aggiorna password"}</button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
}
