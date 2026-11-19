import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { LogOut, Plus } from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { api, errMsg } from "@/lib/api";
import { TenantDialog } from "@/components/platform/TenantDialog";
import { MembersDialog } from "@/components/platform/MembersDialog";
import { AuditDialog } from "@/components/platform/AuditDialog";
import { Switch } from "@/components/ui/switch";
import { DemoRequests } from "@/components/platform/DemoRequests";
import { Superadmins } from "@/components/platform/Superadmins";
import { ChangePasswordButton } from "@/components/ChangePasswordDialog";
import { applyTheme, PLATFORM_THEME } from "@/lib/brand";
import { LogoDownloads, PlatformLogo } from "@/components/PlatformBrand";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "@/components/ui/alert-dialog";

const COUNTERS = [["eventi_attivi", "Eventi attivi"], ["eventi", "Eventi"], ["contatti", "Contatti"], ["inviti", "Inviti"], ["email_30gg", "Email 30 gg"], ["ingressi", "Ingressi"], ["utenti", "Utenti"]];

const Totals = ({ tenants }) => (
  <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 border border-[#EBE3D7] bg-white mb-12" data-testid="platform-totals">
    {COUNTERS.map(([k, l]) => (
      <div key={k} className="p-5 border-r border-b lg:border-b-0 border-[#EBE3D7] last:border-r-0">
        <div className="eyebrow mb-2">{l}</div>
        <div className="font-display text-3xl" data-testid={`platform-total-${k}`}>{tenants.reduce((a, t) => a + (t.contatori?.[k] || 0), 0).toLocaleString("it-IT")}</div>
      </div>
    ))}
  </div>
);

function TenantRow({ t, onEnter, onEdit, onMembers, onAudit, onToggle, onArchive }) {
  const sospeso = t.stato === "sospeso";
  const archiviato = t.stato === "archiviato";
  return (
    <div className="grid lg:grid-cols-[1.3fr_2fr_auto] gap-4 items-center py-6 border-b border-[#EBE3D7]" data-testid={`tenant-row-${t.slug}`}>
      <div className="flex items-center gap-4 min-w-0">
        <span className="h-10 w-10 shrink-0 border border-[#EBE3D7]" style={{ background: `linear-gradient(135deg, ${t.colore_primario} 50%, ${t.colore_accento} 50%)` }} />
        <div className="min-w-0">
          <div className="font-display text-2xl truncate">{t.nome}</div>
          <div className="text-xs text-[#8C8379] truncate">/{t.slug}{t.custom_host ? ` · ${t.custom_host}` : ""}</div>
          <span className={`inline-block mt-1 text-[10px] uppercase tracking-[0.18em] px-2 py-0.5 ${archiviato ? "bg-[#F1EEE9] text-[#57514A]" : sospeso ? "bg-[#FEF2F2] text-[#991B1B]" : "bg-[#ECFDF5] text-[#065F46]"}`} data-testid={`tenant-status-${t.slug}`}>{archiviato ? "Archiviato" : sospeso ? "Sospeso" : "Attivo"}</span>
        </div>
      </div>
      <div className="grid grid-cols-4 sm:grid-cols-7 gap-2 text-center">
        {COUNTERS.map(([k, l]) => (
          <div key={k}><div className="text-lg" data-testid={`tenant-${t.slug}-${k}`}>{t.contatori?.[k] ?? 0}</div><div className="text-[9px] uppercase tracking-[0.14em] text-[#8C8379]">{l}</div></div>
        ))}
      </div>
      <div className="flex flex-wrap gap-2 lg:justify-end">
        <button className="btn-primary btn-sm" onClick={() => onEnter(t)} data-testid={`tenant-enter-${t.slug}`}>Entra</button>
        <button className="btn-outline btn-sm" onClick={() => onEdit(t)} data-testid={`tenant-edit-${t.slug}`}>Modifica</button>
        <button className="btn-outline btn-sm" onClick={() => onMembers(t)} data-testid={`tenant-members-${t.slug}`}>Utenti</button>
        <button className="btn-ghost btn-sm" onClick={() => onAudit(t)} data-testid={`tenant-audit-${t.slug}`}>Registro</button>
        {!archiviato && <button className="btn-ghost btn-sm" onClick={() => onToggle(t)} data-testid={`tenant-toggle-${t.slug}`}>{sospeso ? "Riattiva" : "Sospendi"}</button>}
        {t.slug !== "atelier-signore" && <button className="btn-ghost btn-sm" onClick={() => onArchive(t)} data-testid={`tenant-archive-${t.slug}`}>{archiviato ? "Ripristina" : "Archivia cliente"}</button>}
      </div>
    </div>
  );
}

export default function Piattaforma() {
  const { user, selectTenant, logout } = useAuth();
  const navigate = useNavigate();
  const [tenants, setTenants] = useState(null);
  const [edit, setEdit] = useState(null);
  const [members, setMembers] = useState(null);
  const [audit, setAudit] = useState(null);
  const [showArchived, setShowArchived] = useState(false);
  const [tab, setTab] = useState("clienti");
  useEffect(() => { applyTheme(PLATFORM_THEME); }, []);
  const load = () => api.get("/platform/tenants", { params: { archiviati: showArchived } }).then((r) => setTenants(r.data)).catch((e) => toast.error(errMsg(e)));
  useEffect(() => { load(); }, [showArchived]); // eslint-disable-line react-hooks/exhaustive-deps
  const archive = async (t) => {
    const ok = t.stato === "archiviato";
    try { await api.post(`/platform/tenants/${t.id}/${ok ? "ripristina" : "archivia"}`); toast.success(ok ? "Cliente ripristinato" : "Cliente archiviato"); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  const enter = async (t) => { try { await selectTenant(t.id); navigate("/eventi"); } catch (e) { toast.error(errMsg(e)); } };
  const [confirmT, setConfirmT] = useState(null);
  const askToggle = (t) => (t.stato === "sospeso" ? toggle(t) : setConfirmT(t));
  const toggle = async (t) => {
    setConfirmT(null);
    const action = t.stato === "sospeso" ? "riattiva" : "sospendi";
    try { await api.post(`/platform/tenants/${t.id}/${action}`); toast.success(action === "sospendi" ? "Cliente sospeso" : "Cliente riattivato"); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <header className="border-b border-[#E3E8F2] bg-white text-[#1B2A5E]">
        <div className="h-1 bg-gradient-to-r from-[#1B2A5E] via-[#2F6BFF] to-[#12B886]" />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-12 h-16 md:h-20 flex items-center gap-6">
          <div className="mr-auto flex items-center gap-4" data-testid="platform-brand">
            <PlatformLogo className="h-9 md:h-11" />
            <span className="hidden sm:inline text-[10px] uppercase tracking-[0.24em] text-[#12B886] border-l border-[#E3E8F2] pl-4">Piattaforma · Studio Nouvelle</span>
          </div>
          <LogoDownloads />
          <span className="hidden sm:block text-sm" data-testid="platform-user">{user?.name}</span>
          <ChangePasswordButton className="inline-flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#1B2A5E] hover:text-[#12B886]" label={false} testId="platform-change-password-button" />
          <button className="inline-flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#1B2A5E] hover:text-[#12B886]" onClick={() => { logout(); navigate("/login"); }} data-testid="platform-logout">
            <LogOut size={14} />Esci
          </button>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-12 py-10 sm:py-14 fade-up">
        <div className="flex flex-wrap items-end gap-4 mb-10">
          <div className="mr-auto">
            <p className="eyebrow mb-3 !text-[#12B886]">Super-admin</p>
            <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-normal text-[#1B2A5E]">{tab === "clienti" ? "Clienti" : tab === "demo" ? "Richieste demo" : "Super-amministratori"}</h1>
          </div>
          {tab === "clienti" && <button className="btn-primary" onClick={() => setEdit({})} data-testid="tenant-create-button"><Plus size={14} />Nuovo cliente</button>}
        </div>
        <div className="flex gap-6 border-b border-[#E3E8F2] mb-10" data-testid="platform-tabs">
          {[["clienti", "Clienti"], ["demo", "Richieste demo"], ["super", "Super-amministratori"]].map(([k, l]) => (
            <button key={k} onClick={() => setTab(k)} className={`pb-3 -mb-px text-sm font-semibold uppercase tracking-[0.14em] border-b-2 transition-colors ${tab === k ? "border-[#12B886] text-[#1B2A5E]" : "border-transparent text-[#6B7280] hover:text-[#1B2A5E]"}`} data-testid={`platform-tab-${k}`}>{l}</button>
          ))}
        </div>
        {tab === "demo" ? <DemoRequests /> : tab === "super" ? <Superadmins /> : tenants === null ? <p className="eyebrow">Caricamento…</p> : (
          <>
            <Totals tenants={tenants.filter((t) => t.stato !== "archiviato")} />
            <label className="flex items-center gap-3 mb-4 text-xs uppercase tracking-[0.16em] text-[#57514A] w-fit cursor-pointer">
              <Switch checked={showArchived} onCheckedChange={setShowArchived} data-testid="show-archived-toggle" />Mostra archiviati
            </label>
            <div className="border-t border-[#EBE3D7]" data-testid="tenant-list">
              {tenants.map((t) => <TenantRow key={t.id} t={t} onEnter={enter} onEdit={setEdit} onMembers={setMembers} onAudit={setAudit} onToggle={askToggle} onArchive={archive} />)}
            </div>
          </>
        )}
      </main>
      {edit && <TenantDialog tenant={edit} onClose={() => setEdit(null)} onSaved={() => { setEdit(null); load(); }} />}
      {members && <MembersDialog tenant={members} onClose={() => { setMembers(null); load(); }} />}
      {audit && <AuditDialog tenant={audit} onClose={() => setAudit(null)} />}
      <AlertDialog open={!!confirmT} onOpenChange={(o) => !o && setConfirmT(null)}>
        <AlertDialogContent className="rounded-none" data-testid="suspend-confirm-dialog">
          <AlertDialogHeader>
            <AlertDialogTitle className="font-display text-3xl font-normal">Sospendere {confirmT?.nome}?</AlertDialogTitle>
            <AlertDialogDescription>Gli utenti non potranno accedere e le pagine pubbliche (inviti, iscrizioni) mostreranno “Pagina non disponibile”. I dati restano conservati.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="rounded-none" data-testid="suspend-cancel-button">Annulla</AlertDialogCancel>
            <AlertDialogAction className="rounded-none bg-[#991B1B] hover:bg-[#7F1D1D]" onClick={() => toggle(confirmT)} data-testid="suspend-confirm-button">Sospendi</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
