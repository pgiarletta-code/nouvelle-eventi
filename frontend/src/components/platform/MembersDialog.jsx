import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { api, errMsg, fieldErrors } from "@/lib/api";

const EMPTY = { name: "", email: "", password: "", role: "operatore", puo_fuori_lista: false };

export function MembersDialog({ tenant, onClose }) {
  const [list, setList] = useState([]);
  const [f, setF] = useState(EMPTY);
  const [errs, setErrs] = useState({});
  const base = `/platform/tenants/${tenant.id}/members`;
  const load = () => api.get(base).then((r) => setList(r.data));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const add = async (e) => {
    e.preventDefault(); setErrs({});
    try { await api.post(base, f); setF(EMPTY); toast.success("Utente associato"); load(); } catch (err) { setErrs(fieldErrors(err)); toast.error(errMsg(err)); }
  };
  const patch = async (u, body) => { try { await api.patch(`${base}/${u.id}`, body); load(); } catch (err) { toast.error(errMsg(err)); } };
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-3xl rounded-none max-h-[90vh] overflow-y-auto" data-testid="members-dialog">
        <DialogTitle className="font-display text-3xl font-normal">Utenti · {tenant.nome}</DialogTitle>
        <div className="border-t border-[#EBE3D7] mt-4">
          {list.map((u) => (
            <div key={u.id} className="flex flex-wrap items-center gap-3 py-3 border-b border-[#EBE3D7] text-sm" data-testid={`member-row-${u.email}`}>
              <div className="flex-1 min-w-[180px]"><div>{u.name}</div><div className="text-xs text-[#8C8379]">{u.email}</div></div>
              <select value={u.role} onChange={(e) => patch(u, { role: e.target.value })} className="input-lux !w-36 !py-2" data-testid={`member-role-${u.email}`}>
                <option value="admin">Amministratore</option><option value="operatore">Operatore</option>
              </select>
              <label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={u.puo_fuori_lista} disabled={u.role === "admin"} onChange={(e) => patch(u, { puo_fuori_lista: e.target.checked })} data-testid={`member-fuori-lista-${u.email}`} />Fuori lista</label>
              <button className="btn-ghost btn-sm" onClick={() => patch(u, { attivo: !u.attivo })} data-testid={`member-toggle-${u.email}`}>{u.attivo ? "Disattiva" : "Riattiva"}</button>
            </div>
          ))}
          {!list.length && <p className="py-4 text-sm text-[#8C8379]">Nessun utente associato</p>}
        </div>
        <form onSubmit={add} className="grid sm:grid-cols-2 gap-4 mt-6" data-testid="member-add-form">
          <p className="eyebrow sm:col-span-2">Aggiungi utente (se l'email esiste già viene solo associata)</p>
          {[["email", "Email *"], ["name", "Nome"], ["password", "Password (nuovo utente)"]].map(([k, l]) => (
            <label key={k} className="block"><span className="eyebrow block mb-2">{l}</span>
              <input type={k === "password" ? "password" : "text"} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} className="input-lux" data-testid={`member-${k}-input`} />
              {errs[k] && <span className="text-xs text-[#991B1B]">{errs[k]}</span>}
            </label>
          ))}
          <label className="block"><span className="eyebrow block mb-2">Ruolo</span>
            <select value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })} className="input-lux" data-testid="member-role-select">
              <option value="operatore">Operatore</option><option value="admin">Amministratore</option>
            </select>
          </label>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={f.puo_fuori_lista} onChange={(e) => setF({ ...f, puo_fuori_lista: e.target.checked })} data-testid="member-fuori-lista-checkbox" />Può registrare ospiti fuori lista</label>
          <div className="flex justify-end"><button className="btn-primary" data-testid="member-add-button">Aggiungi</button></div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
