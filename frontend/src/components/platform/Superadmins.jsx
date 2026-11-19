import { useEffect, useState } from "react";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { api, errMsg, fieldErrors } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";

export function Superadmins() {
  const { user } = useAuth();
  const [list, setList] = useState([]);
  const [f, setF] = useState({ email: "", name: "" });
  const [errs, setErrs] = useState({});
  const [busy, setBusy] = useState(false);
  const load = () => api.get("/platform/superadmins").then((r) => setList(r.data)).catch((e) => toast.error(errMsg(e)));
  useEffect(() => { load(); }, []);
  const add = async (e) => {
    e.preventDefault();
    setBusy(true); setErrs({});
    try { await api.post("/platform/superadmins", f); toast.success(`Invito inviato a ${f.email}`); setF({ email: "", name: "" }); load(); }
    catch (x) { setErrs(fieldErrors(x)); toast.error(errMsg(x)); load(); } finally { setBusy(false); }
  };
  const disable = async (u) => {
    try { await api.post(`/platform/superadmins/${u.id}/disattiva`); toast.success("Super-amministratore disattivato"); load(); } catch (x) { toast.error(errMsg(x)); }
  };
  return (
    <div data-testid="superadmins">
      <form onSubmit={add} className="mb-8 rounded-2xl border border-[#E3E8F2] bg-white p-5 grid sm:grid-cols-[1fr_1fr_auto] gap-3 items-end" data-testid="superadmin-add-form">
        <label><span className="block text-xs uppercase tracking-[0.14em] font-semibold text-[#1B2A5E] mb-2">Email *</span>
          <input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} className="lp-input" data-testid="superadmin-email-input" />
          {errs.email && <span className="block mt-1 text-sm text-[#DC2626]">{errs.email}</span>}</label>
        <label><span className="block text-xs uppercase tracking-[0.14em] font-semibold text-[#1B2A5E] mb-2">Nome</span>
          <input value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} className="lp-input" data-testid="superadmin-name-input" /></label>
        <button type="submit" disabled={busy} className="lp-btn-primary justify-center" data-testid="superadmin-add-button">{busy ? "Invio…" : "Aggiungi e invia link"}</button>
        <p className="sm:col-span-3 text-sm text-[#4B5563]">Il nuovo super-amministratore riceve via email un link (valido 72 ore) per impostare la password.</p>
      </form>
      <div className="border border-[#E3E8F2] bg-white rounded-2xl divide-y divide-[#EEF2F7]">
        {list.map((u) => (
          <div key={u.id} className="flex flex-wrap items-center gap-4 px-5 py-4" data-testid={`superadmin-row-${u.email}`}>
            <div className="flex-1 min-w-[220px]"><div className="font-medium text-[#1B2A5E]">{u.name}</div><div className="text-sm text-[#4B5563]">{u.email}</div></div>
            <span className="text-xs text-[#6B7280]">{fmtDateTime(u.created_at)}</span>
            <span className={`text-[11px] uppercase tracking-[0.14em] px-2 py-1 rounded-full ${u.attivo ? "bg-[#ECFDF5] text-[#065F46]" : "bg-[#F3F4F6] text-[#4B5563]"}`}>{u.attivo ? "Attivo" : "Disattivato"}</span>
            {u.attivo && u.id !== user?.id && <button className="text-sm font-medium text-[#991B1B] hover:underline" onClick={() => disable(u)} data-testid={`superadmin-disable-${u.email}`}>Disattiva</button>}
          </div>
        ))}
      </div>
    </div>
  );
}
