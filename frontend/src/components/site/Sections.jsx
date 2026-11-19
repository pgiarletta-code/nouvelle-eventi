import { motion } from "framer-motion";
import { fade } from "@/components/site/Hero";

const FEATURES = [
  ["qr", "Inviti digitali con QR", "Ogni ospite riceve un invito personale con QR e codice alternativo, pronto da mostrare all'ingresso."],
  ["email-whatsapp", "Invio email e WhatsApp", "Email con il brand del cliente e messaggi WhatsApp precompilati, con tracciamento di consegne e aperture."],
  ["personal-page", "Pagina personale e conferme", "L'invitato conferma, indica gli accompagnatori, aggiunge il calendario e prenota il suo appuntamento."],
  ["sessions-waitlist", "Sessioni e lista d'attesa", "Fasce orarie con capienza, lista d'attesa automatica e offerte di posto con scadenza."],
  ["checkin", "Controllo accessi e check-in", "Scansione QR da smartphone, varchi multipli, ospiti fuori lista autorizzati e blocco degli inviti."],
  ["live-screen", "Schermo live", "Presenze in tempo reale su un grande schermo, senza mostrare dati personali."],
  ["report-followup", "Report e follow-up", "Confermati, presenti, tassi e confronto tra eventi; attività di follow-up con scadenze e riepilogo quotidiano."],
  ["multibrand", "Multi-brand", "Ogni cliente ha logo, colori, mittente e pagine pubbliche proprie, con dati completamente separati."],
];

export function Features() {
  return (
    <section id="funzionalita" className="scroll-mt-20 py-24 md:py-32 bg-white" data-testid="landing-features">
      <div className="max-w-7xl mx-auto px-5 sm:px-8">
        <motion.div {...fade()} className="max-w-2xl mb-16">
          <p className="lp-eyebrow">Funzionalità</p>
          <h2 className="lp-h2">Tutto il percorso dell'ospite, in un'unica piattaforma.</h2>
          <p className="lp-lead">Dalla lista invitati al saluto finale: ogni passaggio è curato, misurabile e coerente con il tuo brand.</p>
        </motion.div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {FEATURES.map(([slug, title, text], i) => (
            <motion.article key={slug} {...fade((i % 4) * 0.06)} className="group rounded-3xl border border-[#E6ECF5] bg-[#F7F9FC] p-5 transition-[transform,box-shadow,border-color] duration-300 hover:-translate-y-1 hover:shadow-[0_24px_48px_-24px_rgba(27,42,94,0.35)] hover:border-[#CFE0F5]" data-testid={`landing-feature-${slug}`}>
              <div className="aspect-[4/3] rounded-2xl bg-white overflow-hidden mb-5 grid place-items-center">
                <img src={`/landing/feat-${slug}.webp`} alt="" loading="lazy" className="h-full w-full object-contain transition-transform duration-500 group-hover:scale-[1.04]" />
              </div>
              <h3 className="text-lg font-semibold text-[#1B2A5E] mb-2">{title}</h3>
              <p className="text-[15px] leading-relaxed text-[#4B5563]">{text}</p>
            </motion.article>
          ))}
        </div>
      </div>
    </section>
  );
}

const STEPS = [
  ["Crea l'evento", "Data, sede, capienza, sessioni e testi: l'evento è pronto in pochi minuti, con il brand del cliente."],
  ["Invita", "Importa i contatti, scegli il pubblico e invia gli inviti via email o WhatsApp."],
  ["Gli ospiti confermano", "Ogni invitato conferma dalla sua pagina personale; i posti si aggiornano in automatico."],
  ["Check-in con QR e report", "All'ingresso si scansiona il QR; dopo l'evento report, confronti e follow-up."],
];

export function Steps() {
  return (
    <section id="come-funziona" className="scroll-mt-20 py-24 md:py-32 bg-[#1B2A5E] text-white relative overflow-hidden" data-testid="landing-steps">
      <div className="absolute -right-40 -top-40 h-[28rem] w-[28rem] rounded-full bg-[#12B886]/20 blur-3xl" />
      <div className="relative max-w-7xl mx-auto px-5 sm:px-8">
        <motion.div {...fade()} className="max-w-2xl mb-16">
          <p className="lp-eyebrow !text-[#5EEAD4]">Come funziona</p>
          <h2 className="lp-h2 !text-white">Quattro passi, nessuna lista di carta.</h2>
        </motion.div>
        <ol className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          {STEPS.map(([t, d], i) => (
            <motion.li key={t} {...fade(i * 0.08)} className="relative rounded-3xl border border-white/12 bg-white/[0.06] backdrop-blur-md p-7" data-testid={`landing-step-${i + 1}`}>
              <span className="grid h-12 w-12 place-items-center rounded-2xl bg-[#12B886] text-white text-lg font-semibold mb-6">{i + 1}</span>
              <h3 className="text-xl font-semibold mb-3">{t}</h3>
              <p className="text-[15px] leading-relaxed text-white/80">{d}</p>
            </motion.li>
          ))}
        </ol>
      </div>
    </section>
  );
}

const SECTORS = [
  ["atelier-sposa", "Atelier sposa", "Sfilate, presentazioni di collezione e appuntamenti in atelier, con inviti eleganti e prenotazione dell'appuntamento."],
  ["moda-showroom", "Moda e showroom", "Press day, campagne vendita e presentazioni riservate a buyer e stampa, con accessi per fascia oraria."],
  ["eventi-hospitality", "Eventi e hospitality", "Gala, inaugurazioni e cene di gala con liste d'attesa, accoglienza rapida e schermo live."],
];

export function Sectors() {
  return (
    <section id="settori" className="scroll-mt-20 py-24 md:py-32 bg-[#F7F9FC]" data-testid="landing-sectors">
      <div className="max-w-7xl mx-auto px-5 sm:px-8">
        <motion.div {...fade()} className="max-w-2xl mb-16">
          <p className="lp-eyebrow">Settori</p>
          <h2 className="lp-h2">Pensata per chi vive di prime impressioni.</h2>
        </motion.div>
        <div className="grid md:grid-cols-3 gap-6">
          {SECTORS.map(([slug, t, d], i) => (
            <motion.article key={slug} {...fade(i * 0.08)} className="group overflow-hidden rounded-3xl bg-white border border-[#E6ECF5]" data-testid={`landing-sector-${slug}`}>
              <div className="aspect-[4/3] overflow-hidden">
                <img src={`/landing/sector-${slug}.webp`} alt={t} loading="lazy" className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-[1.05]" />
              </div>
              <div className="p-7">
                <h3 className="text-xl font-semibold text-[#1B2A5E] mb-2">{t}</h3>
                <p className="text-[15px] leading-relaxed text-[#4B5563]">{d}</p>
              </div>
            </motion.article>
          ))}
        </div>
      </div>
    </section>
  );
}
