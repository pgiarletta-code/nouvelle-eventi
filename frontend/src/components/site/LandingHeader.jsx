import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Menu, X } from "lucide-react";
import { homeFor, useAuth } from "@/context/AuthContext";
import { PlatformLogo } from "@/components/PlatformBrand";

const ANCHORS = [["funzionalita", "Funzionalità"], ["come-funziona", "Come funziona"], ["settori", "Settori"], ["demo", "Richiedi una demo"]];

export const scrollTo = (id) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

export function AccessButton({ className = "", testId = "landing-access-button" }) {
  const { user } = useAuth();
  const logged = !!user;
  return (
    <Link to={logged ? homeFor(user) : "/login"} className={`lp-btn-primary ${className}`} data-testid={testId}>
      {logged ? "Vai all'area" : "Accedi"} <ArrowRight size={15} />
    </Link>
  );
}

export function LandingHeader() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 24);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
  const go = (id) => { setOpen(false); scrollTo(id); };
  return (
    <header className={`fixed inset-x-0 top-0 z-50 transition-[background-color,box-shadow] duration-300 ${scrolled || open ? "bg-white/90 backdrop-blur-xl shadow-[0_1px_0_#E3E8F2]" : "bg-transparent"}`} data-testid="landing-header">
      <div className="max-w-7xl mx-auto px-5 sm:px-8 h-16 md:h-20 flex items-center gap-6">
        <button onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })} className="mr-auto" data-testid="landing-logo">
          <PlatformLogo className="h-9 md:h-11" variant={scrolled || open ? "horizontal" : "horizontal-white"} />
        </button>
        <nav className="hidden lg:flex items-center gap-8" data-testid="landing-nav">
          {ANCHORS.map(([id, label]) => (
            <button key={id} onClick={() => go(id)} className={`text-[15px] font-medium transition-colors ${scrolled ? "text-[#1B2A5E] hover:text-[#12B886]" : "text-white/90 hover:text-white"}`} data-testid={`landing-anchor-${id}`}>{label}</button>
          ))}
        </nav>
        <AccessButton className="hidden sm:inline-flex" />
        <button className={`lg:hidden p-2 ${scrolled || open ? "text-[#1B2A5E]" : "text-white"}`} onClick={() => setOpen(!open)} aria-label="Menu" data-testid="landing-menu-button">
          {open ? <X size={22} /> : <Menu size={22} />}
        </button>
      </div>
      {open && (
        <div className="lg:hidden border-t border-[#E3E8F2] bg-white px-5 pb-6" data-testid="landing-mobile-menu">
          {ANCHORS.map(([id, label]) => (
            <button key={id} onClick={() => go(id)} className="block w-full text-left py-3.5 text-base font-medium text-[#1B2A5E] border-b border-[#EEF2F7]" data-testid={`landing-mobile-anchor-${id}`}>{label}</button>
          ))}
          <AccessButton className="mt-5 w-full justify-center" testId="landing-mobile-access-button" />
        </div>
      )}
    </header>
  );
}
