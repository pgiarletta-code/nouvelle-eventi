import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MessageCircle, Mail, Plus, Search, Upload } from "lucide-react";
import { api } from "@/lib/api";
import { FONTI, fmtDate } from "@/lib/format";
import { Empty, NSelect, PageHeader } from "@/components/ui-atelier";
import ContactFormDialog from "@/components/contacts/ContactFormDialog";
import ImportDialog from "@/components/contacts/ImportDialog";

export default function Contacts() {
  const navigate = useNavigate();
  const [list, setList] = useState(null);
  const [sedi, setSedi] = useState([]);
  const [q, setQ] = useState("");
  const [tipo, setTipo] = useState("");
  const [sede, setSede] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);

  const load = useCallback(() => {
    api.get("/contacts", { params: { q, tipo, sede } }).then((r) => setList(r.data));
    api.get("/contacts/meta").then((r) => setSedi(r.data.sedi));
  }, [q, tipo, sede]);
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t); }, [load]);

  return (
    <div data-testid="contacts-page">
      <PageHeader eyebrow="Anagrafica clienti e lead" title="Contatti">
        <button className="btn-outline" onClick={() => setImportOpen(true)} data-testid="contact-import-button"><Upload size={13} />Importa CSV / Excel</button>
        <button className="btn-primary" onClick={() => setFormOpen(true)} data-testid="contact-create-button"><Plus size={13} />Nuovo contatto</button>
      </PageHeader>
      <div className="flex flex-col md:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <Search size={14} className="absolute left-4 top-1/2 -translate-y-1/2 text-[#8C8379]" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Cerca per nome, email o telefono" className="input-lux pl-10" data-testid="contact-search-input" />
        </div>
        <NSelect value={tipo} onChange={setTipo} options={{ cliente: "Clienti", lead: "Lead" }} placeholder="Tutti i tipi" testId="contact-filter-tipo" className="md:w-48" />
        <NSelect value={sede} onChange={setSede} options={Object.fromEntries(sedi.map((s) => [s, s]))} placeholder="Tutte le sedi" testId="contact-filter-sede" className="md:w-48" />
      </div>
      {list === null ? <div className="eyebrow">Caricamento…</div> : list.length === 0 ? <Empty text="Nessun contatto trovato." testId="contacts-empty" /> : (
        <div className="card-lux overflow-x-auto">
          <p className="px-5 pt-4 text-xs text-[#8C8379]" data-testid="contacts-count">{list.length} contatti</p>
          <table className="w-full text-sm min-w-[860px]" data-testid="contacts-table">
            <thead><tr className="text-left">{["Nome", "Email", "Telefono", "Tipo", "Sede", "Fonte", "Data nozze", "Consensi"].map((h) => <th key={h} className="py-3 px-5 eyebrow font-semibold">{h}</th>)}</tr></thead>
            <tbody>
              {list.map((c) => (
                <tr key={c.id} onClick={() => navigate(`/contatti/${c.id}`)} className="border-t border-[#EBE3D7] cursor-pointer hover:bg-[#FAF8F5]" data-testid={`contact-row-${c.id}`}>
                  <td className="py-4 px-5 font-medium"><span className="font-display text-lg">{c.nome} {c.cognome}</span></td>
                  <td className="py-4 px-5 text-[#57514A]">{c.email || "—"}</td>
                  <td className="py-4 px-5 text-[#57514A] whitespace-nowrap">{c.telefono || "—"}</td>
                  <td className="py-4 px-5"><span className={`text-[10px] uppercase tracking-[0.14em] ${c.tipo === "cliente" ? "text-[#1A1816]" : "text-[#B89758]"}`}>{c.tipo === "cliente" ? "Cliente" : "Lead"}</span></td>
                  <td className="py-4 px-5">{c.sede || "—"}</td>
                  <td className="py-4 px-5 text-[#57514A]">{FONTI[c.fonte] || c.fonte}</td>
                  <td className="py-4 px-5 whitespace-nowrap">{fmtDate(c.data_nozze)}</td>
                  <td className="py-4 px-5"><div className="flex gap-2 text-[#B89758]">
                    {c.consenso_whatsapp && <MessageCircle size={14} aria-label="Consenso WhatsApp" />}
                    {c.consenso_newsletter && <Mail size={14} aria-label="Consenso newsletter" />}
                    {!c.consenso_whatsapp && !c.consenso_newsletter && <span className="text-[#DDD2C1]">—</span>}
                  </div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <ContactFormDialog open={formOpen} onOpenChange={setFormOpen} onSaved={load} />
      <ImportDialog open={importOpen} onOpenChange={setImportOpen} onDone={load} />
    </div>
  );
}
