import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { LogOut, Menu, ScanLine } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { brandLogo, useBrand } from "@/lib/brand";
import { ImpersonationBanner, TenantSwitcher } from "@/components/TenantSwitcher";
import { ChangePasswordButton } from "@/components/ChangePasswordDialog";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";

const links = [
  { to: "/eventi", label: "Eventi", testId: "nav-eventi-link", end: true },
  { to: "/contatti", label: "Contatti", testId: "nav-contatti-link" },
  { to: "/follow-up", label: "Follow-up", testId: "nav-followup-link" },
  { to: "/confronto", label: "Confronto", testId: "nav-confronto-link" },
  { to: "/utenti", label: "Utenti", testId: "nav-utenti-link" },
  { to: "/impostazioni", label: "Impostazioni", testId: "nav-impostazioni-link" },
];

export const Brand = ({ small, neutral }) => {
  const brand = useBrand();
  const custom = !neutral && brand?.slug && brand.slug !== "atelier-signore";
  if (!neutral && !brand) return <div className={small ? "h-6 w-24" : "h-7 w-28"} data-testid="brand-logo-loading" />;
  return (
    <div className="leading-none">
      <img src={custom ? brandLogo(brand) : "/brand/logo.svg"} alt={custom ? brand.nome : "Atelier Signore"} className={`${small ? "h-6" : "h-7"} w-auto max-w-[180px] object-contain`} data-testid="brand-logo" />
      <div className="text-[9px] uppercase tracking-[0.3em] text-[#B89758] mt-1.5">Gestione Eventi</div>
    </div>
  );
};

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const navCls = ({ isActive }) =>
    `whitespace-nowrap text-xs uppercase tracking-[0.12em] py-2 border-b ${isActive ? "border-[#B89758] text-[#1A1816]" : "border-transparent text-[#8C8379] hover:text-[#1A1816]"}`;
  const mobileCls = ({ isActive }) =>
    `block py-4 border-b border-[#EBE3D7] text-sm uppercase tracking-[0.16em] ${isActive ? "text-[#1A1816]" : "text-[#8C8379]"}`;
  return (
    <div className="min-h-screen">
      <ImpersonationBanner />
      <header className="sticky top-0 z-30 bg-[#FAF8F5]/85 backdrop-blur-xl border-b border-[#EBE3D7]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-12 h-16 md:h-20 flex items-center gap-x-6 sm:gap-x-10">
          <button onClick={() => navigate("/eventi")} data-testid="brand-home-link" className="text-left mr-auto md:mr-0"><Brand /></button>
          <nav className="hidden md:flex gap-4 lg:gap-6 flex-1 min-w-0 overflow-x-auto" data-testid="desktop-nav">
            {links.map((l) => (
              <NavLink key={l.to} to={l.to} end={l.end} className={navCls} data-testid={l.testId}>{l.label}</NavLink>
            ))}
            <NavLink to="/check-in" className={navCls} data-testid="nav-checkin-link">
              <span className="inline-flex items-center gap-1.5"><ScanLine size={13} />Check-in</span>
            </NavLink>
          </nav>
          <div className="hidden md:flex flex-col items-end gap-1 shrink-0">
            <div className="text-sm leading-none" data-testid="current-user-name">{user?.name}</div>
            <TenantSwitcher />
          </div>
          <ChangePasswordButton label={false} />
          <button className="btn-ghost" onClick={() => { logout(); navigate("/login"); }} data-testid="logout-button" title="Esci">
            <LogOut size={15} /><span className="hidden sm:inline">Esci</span>
          </button>
          <Sheet open={menuOpen} onOpenChange={setMenuOpen}>
            <SheetTrigger asChild>
              <button className="md:hidden p-2 -mr-2 text-[#1A1816]" aria-label="Apri menu" data-testid="mobile-menu-button"><Menu size={20} /></button>
            </SheetTrigger>
            <SheetContent side="right" className="w-[82vw] max-w-xs bg-[#FAF8F5] rounded-none" data-testid="mobile-nav-drawer">
              <SheetTitle className="sr-only">Menu</SheetTitle>
              <div className="mb-6 mt-2"><Brand small /><p className="text-xs text-[#8C8379] mt-4">{user?.name}</p><TenantSwitcher className="mt-4" mobile /></div>
              <nav onClick={() => setMenuOpen(false)}>
                {links.map((l) => <NavLink key={l.to} to={l.to} end={l.end} className={mobileCls} data-testid={`mobile-${l.testId}`}>{l.label}</NavLink>)}
                <NavLink to="/check-in" className={mobileCls} data-testid="mobile-nav-checkin-link">Check-in</NavLink>
              </nav>
            </SheetContent>
          </Sheet>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-12 py-10 sm:py-14">
        <Outlet />
      </main>
    </div>
  );
}
