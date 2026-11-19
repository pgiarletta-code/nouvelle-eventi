const TZ = "Europe/Rome";

const dtf = new Intl.DateTimeFormat("it-IT", {
  timeZone: TZ, day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});

export function fmtDateTime(iso) {
  if (!iso) return "—";
  return dtf.format(new Date(iso)).replace(",", "");
}

export function fmtTime(iso) {
  return iso ? fmtDateTime(iso).slice(11) : "";
}

export function fmtDate(value) {
  if (!value) return "—";
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const [y, m, d] = value.split("-");
    return `${d}/${m}/${y}`;
  }
  return fmtDateTime(value).slice(0, 10);
}

export function toRomeInput(iso) {
  if (!iso) return "";
  const parts = Object.fromEntries(dtf.formatToParts(new Date(iso)).map((p) => [p.type, p.value]));
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`;
}

export const EVENT_STATI = {
  in_preparazione: "In preparazione",
  inviti_programmati: "Inviti programmati",
  evento_aperto: "Evento aperto",
  evento_concluso: "Evento concluso",
  evento_annullato: "Evento annullato",
  evento_archiviato: "Evento archiviato",
};

export const TIPOLOGIE = {
  sfilata: "Sfilata",
  presentazione_collezione: "Presentazione collezione",
  open_day: "Open day",
  trunk_show: "Trunk show",
  incontro_riservato: "Incontro riservato",
  iniziativa_promozionale: "Iniziativa promozionale",
  altro: "Altro",
};

export const FONTI = { meta: "Meta", google_form: "Google Form", sito: "Sito", landing_page: "Landing page", manuale: "Manuale", import: "Import" };

export const INVITO_STATI = {
  da_inviare: "Da inviare",
  inviato: "Inviato",
  errore: "Errore",
  confermato: "Confermato",
  annullato: "Annullato",
  entrato: "Entrato",
  in_attesa: "In lista d'attesa",
};

export const CANALI = { email: "Email", whatsapp: "WhatsApp" };

export const fmtPct = (v) => `${Number(v || 0).toLocaleString("it-IT", { maximumFractionDigits: 1 })}%`;
export const fmtNum = (v) => Number(v || 0).toLocaleString("it-IT");

export const ANOMALIE = { qr_illeggibile: "QR illeggibile", persona_diversa: "Persona diversa", comportamento: "Comportamento", altro: "Altro" };
export const FU_TIPI = { chiamata: "Chiamata", appuntamento: "Appuntamento", preventivo: "Preventivo", vendita: "Vendita", altro: "Altro" };
export const FU_STATI = { da_contattare: "Da contattare", fatto: "Fatto" };

export async function downloadFile(api, url, filename) {
  const { data } = await api.get(url, { responseType: "blob" });
  const href = URL.createObjectURL(data);
  const a = Object.assign(document.createElement("a"), { href, download: filename });
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(href);
}
