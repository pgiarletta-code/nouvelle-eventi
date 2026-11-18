import { INVITO_STATI, EVENT_STATI } from "@/lib/format";

const INVITO_STYLES = {
  da_inviare: "bg-[#F5EFE6] text-[#57514A] border-[#DDD2C1]",
  inviato: "bg-[#F0F9FF] text-[#0369A1] border-[#BAE6FD]",
  errore: "bg-[#FEF2F2] text-[#991B1B] border-[#FECACA]",
  confermato: "bg-[#ECFDF5] text-[#065F46] border-[#A7F3D0]",
  annullato: "bg-[#FAF8F5] text-[#8C8379] border-[#EBE3D7] line-through decoration-1",
  entrato: "bg-[#1A1816] text-[#F5EFE6] border-[#1A1816]",
  in_attesa: "bg-[#FFFBEB] text-[#92400E] border-[#FCD34D]",
};

const EVENT_STYLES = {
  in_preparazione: "bg-[#F5EFE6] text-[#57514A] border-[#DDD2C1]",
  inviti_programmati: "bg-[#F9F5EC] text-[#8C7A5B] border-[#E6D7B8]",
  evento_aperto: "bg-[#ECFDF5] text-[#065F46] border-[#A7F3D0]",
  evento_concluso: "bg-[#1A1816] text-[#F5EFE6] border-[#1A1816]",
  evento_annullato: "bg-[#FEF2F2] text-[#991B1B] border-[#FECACA]",
  evento_archiviato: "bg-white text-[#8C8379] border-[#EBE3D7]",
};

const base = "inline-flex items-center whitespace-nowrap border px-2.5 py-1 text-[10px] uppercase tracking-[0.14em] font-semibold";

export const InvitoBadge = ({ stato, testId }) => (
  <span className={`${base} ${INVITO_STYLES[stato] || ""}`} data-testid={testId}>{INVITO_STATI[stato] || stato}</span>
);

export const EventBadge = ({ stato, testId }) => (
  <span className={`${base} ${EVENT_STYLES[stato] || ""}`} data-testid={testId}>{EVENT_STATI[stato] || stato}</span>
);
