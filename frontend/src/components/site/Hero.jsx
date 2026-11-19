import { motion } from "framer-motion";
import { CalendarCheck, QrCode, Sparkles } from "lucide-react";
import { AccessButton, scrollTo } from "@/components/site/LandingHeader";

const fade = (d = 0) => ({ initial: { opacity: 0, y: 24 }, whileInView: { opacity: 1, y: 0 }, viewport: { once: true, margin: "-60px" }, transition: { duration: 0.7, delay: d, ease: [0.22, 1, 0.36, 1] } });
export { fade };

export function Hero() {
  return (
    <section className="relative min-h-[100svh] flex items-end overflow-hidden bg-[#0E1736]" data-testid="landing-hero">
      <picture>
        <source media="(max-width: 768px)" srcSet="/landing/hero-guests-qr-sm.webp" />
        <img src="/landing/hero-guests-qr.webp" alt="Ospiti eleganti all'ingresso di un evento, check-in con QR sullo smartphone" fetchPriority="high"
          className="absolute inset-0 h-full w-full object-cover object-[65%_center]" data-testid="landing-hero-image" />
      </picture>
      <div className="absolute inset-0 bg-gradient-to-r from-[#0E1736]/95 via-[#0E1736]/60 to-[#0E1736]/10" />
      <div className="absolute inset-0 bg-gradient-to-t from-[#0E1736]/80 via-transparent to-[#0E1736]/40" />
      <div className="relative max-w-7xl mx-auto w-full px-5 sm:px-8 pt-32 pb-16 md:pb-24">
        <motion.p {...fade(0.05)} className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 backdrop-blur-md px-4 py-1.5 text-xs uppercase tracking-[0.2em] text-[#5EEAD4] font-medium mb-7">
          <Sparkles size={13} /> Piattaforma eventi di Studio Nouvelle
        </motion.p>
        <motion.h1 {...fade(0.12)} className="text-white text-4xl sm:text-5xl lg:text-6xl font-semibold leading-[1.05] max-w-3xl" data-testid="landing-hero-title">
          Inviti che emozionano. <span className="text-[#5EEAD4]">Ingressi</span> che scorrono.
        </motion.h1>
        <motion.p {...fade(0.2)} className="mt-6 text-base md:text-lg text-white/85 max-w-xl leading-relaxed" data-testid="landing-hero-subtitle">
          Nouvelle Eventi gestisce inviti digitali con QR, conferme, liste d'attesa, check-in e report per atelier sposa, showroom ed eventi di prestigio.
        </motion.p>
        <motion.div {...fade(0.28)} className="mt-10 flex flex-wrap gap-3">
          <button onClick={() => scrollTo("demo")} className="lp-btn-accent" data-testid="landing-hero-demo-button">Richiedi una demo</button>
          <AccessButton className="lp-btn-glass" testId="landing-hero-access-button" />
        </motion.div>
        <motion.div {...fade(0.36)} className="mt-14 hidden md:flex gap-10 text-white/80 text-sm">
          {[[QrCode, "QR personali e codici alternativi"], [CalendarCheck, "Sessioni, capienza e lista d'attesa"], [Sparkles, "Brand del cliente su ogni pagina"]].map(([I, t]) => (
            <span key={t} className="inline-flex items-center gap-2.5"><I size={17} className="text-[#5EEAD4]" />{t}</span>
          ))}
        </motion.div>
      </div>
    </section>
  );
}
