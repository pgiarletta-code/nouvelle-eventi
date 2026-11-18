import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Pencil } from "lucide-react";
import { api } from "@/lib/api";
import { FONTI, fmtDate, fmtDateTime } from "@/lib/format";
import ContactFormDialog from "@/components/contacts/ContactFormDialog";
import ContactEvents from "@/components/contacts/ContactEvents";

const Info = ({ label, value, testId }) => (
  <div><div className="eyebrow mb-1.5">{label}</div><div className="text-sm" data-testid={testId}>{value || "—"}</div></div>
);

export default function ContactDetail() {
  const { id } = useParams();
  const [c, setC] = useState(null);
  const [edit, setEdit] = useState(false);
  const load = useCallback(() => api.get(`/contacts/${id}`).then((r) => setC(r.data)), [id]);
  useEffect(() => { load(); }, [load]);

  if (!c) return <div className="eyebrow">Caricamento…</div>;
  return (
    <div data-testid="contact-detail-page">
      <Link to="/contatti" className="btn-ghost -ml-3 mb-6" data-testid="contact-back-link"><ArrowLeft size={13} />Contatti</Link>
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-10 fade-up">
        <div>
          <p className="eyebrow mb-3">{c.tipo === "cliente" ? "Cliente" : "Lead"} · {c.sede || "Sede non indicata"}</p>
          <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl leading-[1.05]" data-testid="contact-name">{c.nome} {c.cognome}</h1>
        </div>
        <button className="btn-outline" onClick={() => setEdit(true)} data-testid="contact-edit-button"><Pencil size={13} />Modifica</button>
      </div>
      <div className="card-lux p-6 sm:p-10 grid grid-cols-2 md:grid-cols-4 gap-8 mb-14">
        <Info label="Email" value={c.email} testId="contact-email" />
        <Info label="Telefono" value={c.telefono} testId="contact-telefono" />
        <Info label="Fonte" value={FONTI[c.fonte]} />
        <Info label="Data nozze" value={c.data_nozze ? fmtDate(c.data_nozze) : null} />
        <Info label="Consenso WhatsApp" value={c.consenso_whatsapp ? "Sì" : "No"} />
        <Info label="Consenso newsletter" value={c.consenso_newsletter ? "Sì" : "No"} />
        <Info label="ID CRM esterno" value={c.external_crm_id} />
        <Info label="Provincia / Regione" value={[c.provincia, c.regione].filter(Boolean).join(" · ")} testId="contact-provincia" />
        <Info label="Campagna Meta" value={c.campagna_meta} />
        <Info label="Collezione di interesse" value={c.collezione_interesse} />
        <Info label="Fascia di valore" value={c.fascia_valore} testId="contact-fascia" />
        <Info label="Appuntamento" value={c.appuntamento_effettuato ? `Sì${c.data_appuntamento ? ` · ${fmtDate(c.data_appuntamento)}` : ""}` : "No"} />
        <Info label="Acquisizione lead" value={c.data_acquisizione ? fmtDate(c.data_acquisizione) : null} />
        <Info label="Note" value={c.note} />
      </div>
      <ContactEvents contactId={id} />
      {c.modifiche?.length > 0 && (
        <section className="mt-14" data-testid="contact-history-section">
          <p className="eyebrow mb-2">Registro</p>
          <h2 className="font-display text-3xl mb-6">Storico modifiche</h2>
          <ul className="card-lux divide-y divide-[#EBE3D7] text-sm">
            {[...c.modifiche].reverse().map((m, i) => (
              <li key={i} className="px-5 py-3 flex flex-wrap gap-x-4" data-testid={`contact-history-row-${i}`}>
                <span className="text-[#8C8379]">{fmtDateTime(m.at)}</span><span className="font-medium">{m.campo}</span>
                <span>{m.da || "—"} → {m.a || "—"}</span><span className="text-[#B89758]">{m.fonte}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <ContactFormDialog open={edit} onOpenChange={setEdit} contact={c} onSaved={setC} />
    </div>
  );
}
