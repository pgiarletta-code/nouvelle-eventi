import { useEffect } from "react";
import { Mail, MapPin } from "lucide-react";
import { applyTheme, PLATFORM_THEME } from "@/lib/brand";
import { setPublicSlug } from "@/lib/api";
import { PlatformLogo } from "@/components/PlatformBrand";
import { LandingHeader, scrollTo } from "@/components/site/LandingHeader";
import { Hero } from "@/components/site/Hero";
import { Features, Sectors, Steps } from "@/components/site/Sections";
import { DemoForm } from "@/components/site/DemoForm";

function Footer() {
  return (
    <footer className="bg-[#0E1736] text-white/80" data-testid="landing-footer">
      <div className="max-w-7xl mx-auto px-5 sm:px-8 py-16 grid md:grid-cols-[1.2fr_1fr_1fr] gap-12">
        <div>
          <PlatformLogo className="h-12" variant="horizontal-white" />
          <p className="mt-5 text-[15px] max-w-sm leading-relaxed">Inviti digitali, conferme e controllo accessi per eventi che lasciano il segno. Un progetto di Studio Nouvelle.</p>
        </div>
        <div className="space-y-3 text-[15px]" data-testid="landing-footer-contacts">
          <p className="text-xs uppercase tracking-[0.2em] text-[#5EEAD4] font-medium mb-4">Studio Nouvelle</p>
          <a href="mailto:info@studionouvelle.it" className="flex items-center gap-3 hover:text-white"><Mail size={16} />info@studionouvelle.it</a>
          <p className="flex items-center gap-3"><MapPin size={16} />Italia</p>
          <button onClick={() => scrollTo("demo")} className="text-[#5EEAD4] font-medium hover:text-white" data-testid="landing-footer-demo-link">Richiedi una demo →</button>
        </div>
        <div id="privacy" className="text-sm leading-relaxed" data-testid="landing-privacy">
          <p className="text-xs uppercase tracking-[0.2em] text-[#5EEAD4] font-medium mb-4">Privacy</p>
          <p>I dati inviati con il modulo demo sono trattati da Studio Nouvelle esclusivamente per ricontattarti in merito alla tua richiesta e conservati per il tempo necessario. Puoi chiederne la cancellazione scrivendo a info@studionouvelle.it.</p>
        </div>
      </div>
      <div className="border-t border-white/10">
        <div className="max-w-7xl mx-auto px-5 sm:px-8 py-6 flex flex-wrap justify-between gap-3 text-sm text-white/60">
          <span data-testid="landing-copyright">© {new Date().getFullYear()} Studio Nouvelle · Nouvelle Eventi</span>
          <a href="#privacy" className="hover:text-white" data-testid="landing-footer-privacy-link">Informativa privacy</a>
        </div>
      </div>
    </footer>
  );
}

export default function Landing() {
  useEffect(() => {
    setPublicSlug(null);
    applyTheme(PLATFORM_THEME);
    document.title = "Nouvelle Eventi – Inviti digitali, QR e controllo accessi per eventi";
  }, []);
  return (
    <div className="landing-site bg-white text-[#111827] overflow-x-hidden" data-testid="landing-page-root">
      <LandingHeader />
      <main>
        <Hero />
        <Features />
        <Steps />
        <Sectors />
        <DemoForm />
      </main>
      <Footer />
    </div>
  );
}
