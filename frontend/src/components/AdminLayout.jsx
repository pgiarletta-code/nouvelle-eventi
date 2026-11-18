import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { LogOut, ScanLine } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const links = [
  { to: "/", label: "Eventi", testId: "nav-eventi-link", end: true },
  { to: "/contatti", label: "Contatti", testId: "nav-contatti-link" },
  { to: "/follow-up", label: "Follow-up", testId: "nav-followup-link" },
  { to: "/utenti", label: "Utenti", testId: "nav-utenti-link" },
  { to: "/impostazioni", label: "Impostazioni", testId: "nav-impostazioni-link" },
];

export const Brand = ({ small }) => (
  <div className="leading-none">
    <img src="/brand/logo.svg" alt="Atelier Signore" className={`${small ? "h-6" : "h-7"} w-auto object-contain`} data-testid="brand-logo" />
    <div className="text-[9px] uppercase tracking-[0.3em] text-[#B89758] mt-1.5">Gestione Eventi</div>
  </div>
);

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const navCls = ({ isActive }) =>
    `text-xs uppercase tracking-[0.18em] py-2 border-b ${isActive ? "border-[#B89758] text-[#1A1816]" : "border-transparent text-[#8C8379] hover:text-[#1A1816]"}`;
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 bg-[#FAF8F5]/85 backdrop-blur-xl border-b border-[#EBE3D7]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-12 py-3 md:h-20 flex flex-wrap md:flex-nowrap items-center gap-x-6 gap-y-2 sm:gap-x-10">
          <button onClick={() => navigate("/")} data-testid="brand-home-link" className="text-left mr-auto md:mr-0"><Brand /></button>
          <nav className="order-last md:order-none w-full md:w-auto flex gap-4 sm:gap-8 md:flex-1 overflow-x-auto">
            {links.map((l) => (
              <NavLink key={l.to} to={l.to} end={l.end} className={navCls} data-testid={l.testId}>{l.label}</NavLink>
            ))}
            <NavLink to="/check-in" className={navCls} data-testid="nav-checkin-link">
              <span className="inline-flex items-center gap-1.5"><ScanLine size={13} />Check-in</span>
            </NavLink>
          </nav>
          <div className="hidden md:block text-right">
            <div className="text-sm" data-testid="current-user-name">{user?.name}</div>
            <div className="text-[10px] uppercase tracking-[0.18em] text-[#8C8379]">{user?.role === "admin" ? "Amministratore" : "Operatore"}</div>
          </div>
          <button className="btn-ghost" onClick={() => { logout(); navigate("/login"); }} data-testid="logout-button" title="Esci">
            <LogOut size={15} /><span className="hidden sm:inline">Esci</span>
          </button>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-12 py-10 sm:py-14">
        <Outlet />
      </main>
    </div>
  );
}
