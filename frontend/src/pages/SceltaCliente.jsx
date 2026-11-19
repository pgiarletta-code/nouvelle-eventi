import { useEffect, useState } from "react";
import { applyTheme, PLATFORM_THEME } from "@/lib/brand";
import { PlatformLogo } from "@/components/PlatformBrand";
import { Navigate, useNavigate } from "react-router-dom";
import { ArrowRight, Building2 } from "lucide-react";
import { toast } from "sonner";
import { homeFor, useAuth } from "@/context/AuthContext";
import { errMsg } from "@/lib/api";

export default function SceltaCliente() {
  const { user, selectTenant, logout } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState("");
  useEffect(() => { applyTheme(PLATFORM_THEME); }, []);
  if (user.tenant && !user.is_superadmin) return <Navigate to={homeFor(user)} replace />;
  const choose = async (t) => {
    setBusy(t.id);
    try { navigate(homeFor(await selectTenant(t.id)), { replace: true }); } catch (e) { toast.error(errMsg(e)); setBusy(""); }
  };
  return (
    <div className="min-h-screen flex items-center justify-center px-6 py-16 bg-white">
      <div className="w-full max-w-lg fade-up" data-testid="tenant-chooser">
        <PlatformLogo className="h-12 mb-10" />
        <h1 className="font-display text-4xl sm:text-5xl font-normal mb-3 text-[#1B2A5E]">Scegli il cliente</h1>
        <p className="text-sm text-[#736B63] mb-10">Il tuo account è associato a più clienti. Seleziona quello su cui vuoi lavorare: potrai cambiarlo in qualsiasi momento dall'intestazione.</p>
        <div className="border-t border-[#EBE3D7]">
          {(user.tenants || []).map((t) => (
            <button key={t.id} onClick={() => choose(t)} disabled={!!busy} data-testid={`tenant-choice-${t.slug}`}
              className="w-full flex items-center gap-4 py-5 border-b border-[#EBE3D7] text-left group hover:bg-white transition-colors px-2">
              <Building2 size={18} className="text-[#12B886]" />
              <span className="flex-1"><span className="block font-display text-2xl">{t.nome}</span><span className="text-xs text-[#8C8379]">/{t.slug}</span></span>
              <ArrowRight size={16} className="text-[#8C8379] group-hover:translate-x-1 transition-transform" />
            </button>
          ))}
          {!user.tenants?.length && <p className="py-6 text-sm text-[#991B1B]" data-testid="tenant-chooser-empty">Nessun cliente associato al tuo account</p>}
        </div>
        <button className="btn-ghost mt-8" onClick={() => { logout(); navigate("/login"); }} data-testid="tenant-chooser-logout">Esci</button>
      </div>
    </div>
  );
}
