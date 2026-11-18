import { AlertTriangle, Ban, CheckCircle2, LogOut, XCircle } from "lucide-react";
import { fmtDateTime } from "@/lib/format";

const TONES = {
  valido: { bg: "bg-[#10B981]", Icon: CheckCircle2 },
  gia_utilizzato: { bg: "bg-[#F59E0B]", Icon: AlertTriangle },
  non_valido: { bg: "bg-[#EF4444]", Icon: XCircle },
  evento_diverso: { bg: "bg-[#EF4444]", Icon: XCircle },
  annullato: { bg: "bg-[#EF4444]", Icon: XCircle },
  sessione_errata: { bg: "bg-[#F59E0B]", Icon: AlertTriangle },
  non_autorizzato: { bg: "bg-[#B91C1C]", Icon: Ban },
  uscita_registrata: { bg: "bg-[#1A1816]", Icon: LogOut },
  nessun_ingresso: { bg: "bg-[#F59E0B]", Icon: AlertTriangle },
  gia_uscito: { bg: "bg-[#F59E0B]", Icon: AlertTriangle },
};
const DARK_TEXT = ["gia_utilizzato", "sessione_errata", "nessun_ingresso", "gia_uscito"];

function details(r) {
  if (r.esito === "valido") return [r.ospite, r.accompagnatori ? `+${r.accompagnatori} accompagnatori` : "Nessun accompagnatore",
    r.sessione_prenotata && `Sessione: ${r.sessione_prenotata}`, r.punto_accesso && `Punto di accesso: ${r.punto_accesso}`,
    r.accesso_ripetuto && "Accesso ripetuto (rientro)", r.fuori_lista && "Ospite fuori lista",
    r.autorizzato_manualmente && "Accesso manualmente autorizzato", r.fuori_fascia && "Fuori fascia"];
  if (r.esito === "non_autorizzato") return [r.ospite, "Accesso bloccato: rivolgersi al responsabile dell'evento"];
  if (r.esito === "uscita_registrata") return [r.ospite, `Uscita: ${fmtDateTime(r.uscito_at)}`];
  if (r.esito === "nessun_ingresso") return [r.ospite, "L'ospite non risulta entrato"];
  if (r.esito === "gia_uscito") return [r.ospite, `Uscita registrata alle ${fmtDateTime(r.uscito_at)}`];
  if (r.esito === "sessione_errata") return [r.ospite, `Sessione prenotata: ${r.sessione_prenotata}`];
  if (r.esito === "gia_utilizzato") return [r.ospite, `Primo ingresso: ${fmtDateTime(r.entrato_at)}`, r.operatore_ingresso && `Registrato da ${r.operatore_ingresso}`];
  if (r.esito === "evento_diverso") return [r.altro_evento ? `Invito per: ${r.altro_evento}` : "L'invito appartiene a un altro evento"];
  if (r.esito === "annullato") return [r.ospite, "L'ospite ha annullato la partecipazione"];
  return ["Codice o QR non riconosciuto"];
}

export default function ResultBanner({ result, onDismiss, onAuthorize }) {
  if (!result) return null;
  const { bg, Icon } = TONES[result.esito] || TONES.non_valido;
  return (
    <div className={`banner-pop w-full ${bg} ${DARK_TEXT.includes(result.esito) ? "text-[#1A1816]" : "text-white"}`} data-testid="checkin-status-banner-wrap">
    <button onClick={onDismiss} key={result.key} className="w-full text-left px-5 py-7 sm:px-8 sm:py-9" data-testid="checkin-status-banner" data-esito={result.esito}>
      <div className="flex items-start gap-4">
        <Icon size={44} strokeWidth={1.6} className="shrink-0" />
        <div className="min-w-0">
          <div className="text-3xl sm:text-4xl font-semibold leading-tight tracking-tight" data-testid="checkin-result-message">{result.messaggio}</div>
          <div className="mt-3 space-y-1">
            {details(result).filter(Boolean).map((d, i) => (
              <div key={i} className={i === 0 ? "text-xl sm:text-2xl font-medium" : "text-base opacity-95"} data-testid={`checkin-result-detail-${i}`}>{d}</div>
            ))}
          </div>
          <div className="mt-4 text-[10px] uppercase tracking-[0.2em] font-semibold">Tocca per chiudere</div>
        </div>
      </div>
    </button>
    {result.esito === "sessione_errata" && (
      <div className="px-5 pb-6 sm:px-8">
        <button onClick={onAuthorize} className="w-full bg-white text-[#92400E] py-4 text-sm uppercase tracking-[0.16em] font-semibold" data-testid="checkin-authorize-button">Autorizza comunque</button>
      </div>
    )}
    </div>
  );
}
