import { useNavigate } from "react-router-dom";
import { ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { homeFor, useAuth } from "@/context/AuthContext";
import { errMsg } from "@/lib/api";

export function TenantSwitcher({ className = "", mobile }) {
  const { user, selectTenant } = useAuth();
  const navigate = useNavigate();
  const list = user?.tenants || [];
  if (!user?.tenant || (list.length < 2 && !user.is_superadmin)) {
    return user?.tenant ? <div className={`${className} text-[10px] uppercase tracking-[0.16em] text-[#8C8379]`} data-testid="current-tenant-name">{user.tenant.nome}</div> : null;
  }
  const change = async (e) => {
    try { const u = await selectTenant(e.target.value); navigate(homeFor(u)); } catch (err) { toast.error(errMsg(err)); }
  };
  return (
    <label className={className}>
      <span className="sr-only">Cliente attivo</span>
      <select value={user.tenant.id} onChange={change} className="bg-transparent border border-[#DDD2C1] px-1.5 py-0.5 text-[10px] uppercase tracking-[0.12em] max-w-[160px]"
        data-testid={mobile ? "mobile-tenant-switcher" : "tenant-switcher"}>
        {list.map((t) => <option key={t.id} value={t.id}>{t.nome}</option>)}
      </select>
    </label>
  );
}

export function ImpersonationBanner() {
  const { user, exitTenant } = useAuth();
  const navigate = useNavigate();
  if (!user?.impersonating) return null;
  return (
    <div className="bg-[#7C2D12] text-white text-xs sm:text-sm px-4 py-2.5 flex flex-wrap items-center justify-center gap-3" data-testid="impersonation-banner">
      <ShieldAlert size={15} />
      <span>Stai operando come <b>Studio Nouvelle</b> nel cliente <b>{user.tenant.nome}</b>: ogni modifica viene registrata.</span>
      <button className="underline underline-offset-4 uppercase tracking-[0.14em] text-[11px]" onClick={async () => { await exitTenant(); navigate("/piattaforma"); }} data-testid="impersonation-exit-button">
        Torna alla piattaforma
      </button>
    </div>
  );
}
