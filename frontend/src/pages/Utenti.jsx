import { useEffect, useState } from "react";
import { toast } from "sonner";
import { KeyRound, Plus } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Switch } from "@/components/ui/switch";
import { api, errMsg, fieldErrors } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import { useAuth } from "@/context/AuthContext";
import { Field, NSelect, PageHeader } from "@/components/ui-atelier";
import PromptDialog from "@/components/PromptDialog";

const EMPTY = { name: "", email: "", password: "", role: "operatore", puo_fuori_lista: false };
const RUOLI = { operatore: "Operatore ingresso", admin: "Amministratore" };

const NewUserDialog = ({ open, onOpenChange, onCreated }) => {
  const [f, setF] = useState(EMPTY);
  const [errs, setErrs] = useState({});
  useEffect(() => { if (open) { setF(EMPTY); setErrs({}); } }, [open]);
  const save = async (e) => {
    e.preventDefault();
    try { await api.post("/users", f); toast.success("Utente creato"); onCreated(); onOpenChange(false); }
    catch (err) { setErrs(fieldErrors(err)); toast.error(errMsg(err)); }
  };
  const inp = (k, type = "text") => <input type={type} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} className="input-lux" data-testid={`user-form-${k}-input`} />;
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg rounded-none bg-[#FAF8F5]" data-testid="user-form-dialog">
        <DialogHeader>
          <DialogTitle className="font-display text-3xl font-normal">Nuovo utente</DialogTitle>
          <DialogDescription className="text-sm text-[#736B63]">Gli operatori accedono solo alla schermata di check-in.</DialogDescription>
        </DialogHeader>
        <form onSubmit={save} className="space-y-5">
          <Field label="Nome" error={errs.name} testId="user-form-name">{inp("name")}</Field>
          <Field label="Email" error={errs.email} testId="user-form-email">{inp("email", "email")}</Field>
          <Field label="Password" error={errs.password} hint="Almeno 8 caratteri" testId="user-form-password">{inp("password", "password")}</Field>
          <Field label="Ruolo"><NSelect value={f.role} onChange={(v) => setF({ ...f, role: v })} options={RUOLI} testId="user-form-role-select" /></Field>
          {f.role === "operatore" && (
            <label className="flex items-center gap-3 text-sm"><Switch checked={f.puo_fuori_lista} onCheckedChange={(v) => setF({ ...f, puo_fuori_lista: v })} data-testid="user-form-unlisted-switch" />Può registrare ospiti fuori lista</label>
          )}
          <button type="submit" className="btn-primary w-full" data-testid="user-form-submit-button">Crea utente</button>
        </form>
      </DialogContent>
    </Dialog>
  );
};

const UserRow = ({ u, me, reload }) => {
  const [pwdOpen, setPwdOpen] = useState(false);
  const patch = async (body, ok) => {
    try { await api.patch(`/users/${u.id}`, body); toast.success(ok); reload(); return true; } catch (e) { toast.error(errMsg(e)); return false; }
  };
  const resetPwd = async (p) => { if (await patch({ password: p }, "Password aggiornata")) setPwdOpen(false); };
  return (
    <tr className="border-t border-[#EBE3D7]" data-testid={`user-row-${u.email}`}>
      <td className="py-4 px-4 font-medium">{u.name}</td>
      <td className="py-4 px-4 text-[#57514A]">{u.email}</td>
      <td className="py-4 px-4 text-xs uppercase tracking-[0.14em]">{RUOLI[u.role]}</td>
      <td className="py-4 px-4">
        {u.role === "admin" ? <span className="text-xs text-[#8C8379]">Sempre</span>
          : <Switch checked={u.puo_fuori_lista} onCheckedChange={(v) => patch({ puo_fuori_lista: v }, v ? "Permesso fuori lista attivato" : "Permesso fuori lista disattivato")} data-testid={`user-unlisted-switch-${u.email}`} />}
      </td>
      <td className="py-4 px-4"><Switch checked={u.attivo} disabled={u.id === me} onCheckedChange={(v) => patch({ attivo: v }, v ? "Utente attivato" : "Utente disattivato")} data-testid={`user-active-switch-${u.email}`} /></td>
      <td className="py-4 px-4 text-xs text-[#8C8379] whitespace-nowrap">{fmtDateTime(u.created_at)}</td>
      <td className="py-4 px-4"><button className="btn-ghost btn-sm" onClick={() => setPwdOpen(true)} data-testid={`user-reset-password-${u.email}`}><KeyRound size={12} />Password</button>
        <PromptDialog open={pwdOpen} title="Nuova password" description={u.email} label="Password (almeno 8 caratteri)" type="password" submitLabel="Aggiorna password"
          onSubmit={resetPwd} onClose={() => setPwdOpen(false)} testId={`user-password-dialog-${u.email}`} /></td>
    </tr>
  );
};

export default function Utenti() {
  const { user } = useAuth();
  const [users, setUsers] = useState([]);
  const [open, setOpen] = useState(false);
  const load = () => api.get("/users").then((r) => setUsers(r.data));
  useEffect(() => { load(); }, []);
  return (
    <div data-testid="users-page">
      <PageHeader eyebrow="Accessi al gestionale" title="Utenti">
        <button className="btn-primary" onClick={() => setOpen(true)} data-testid="user-new-button"><Plus size={14} />Nuovo utente</button>
      </PageHeader>
      <div className="card-lux overflow-x-auto">
        <table className="w-full text-sm min-w-[860px]" data-testid="users-table">
          <thead><tr className="text-left">{["Nome", "Email", "Ruolo", "Ospiti fuori lista", "Attivo", "Creato il", ""].map((h) => <th key={h} className="py-3 px-4 eyebrow font-semibold">{h}</th>)}</tr></thead>
          <tbody>{users.map((u) => <UserRow key={u.id} u={u} me={user?.id} reload={load} />)}</tbody>
        </table>
      </div>
      <NewUserDialog open={open} onOpenChange={setOpen} onCreated={load} />
    </div>
  );
}
