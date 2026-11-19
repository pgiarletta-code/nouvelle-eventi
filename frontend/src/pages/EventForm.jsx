import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { ImagePlus, RefreshCw } from "lucide-react";
import { api, assetUrl, errMsg, fieldErrors } from "@/lib/api";
import { EVENT_STATI, TIPOLOGIE, toRomeInput } from "@/lib/format";
import { Field, NSelect, PageHeader } from "@/components/ui-atelier";
import DateTimeField from "@/components/DateTimeField";

const EMPTY = {
  nome: "", codice: "", tipologia: "sfilata", descrizione: "", sede: "", indirizzo: "", data_inizio: "", data_fine: "",
  max_partecipanti: "", istruzioni: "", contatti_organizzativi: "", link_mappa: "", note_riservate: "", stato: "in_preparazione",
};

function validate(f) {
  const e = {};
  if (!f.nome.trim()) e.nome = "Il nome è obbligatorio";
  if (!f.sede.trim()) e.sede = "La sede è obbligatoria";
  if (!f.data_inizio) e.data_inizio = "La data di inizio è obbligatoria";
  if (f.data_inizio && f.data_fine && f.data_fine < f.data_inizio) e.data_fine = "La data di fine non può essere precedente alla data di inizio";
  return e;
}

export default function EventForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [f, setF] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [cover, setCover] = useState(null);
  const [preview, setPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const fileRef = useRef();

  useEffect(() => {
    if (!id) return;
    api.get(`/events/${id}`).then(({ data }) => {
      setF({ ...EMPTY, ...Object.fromEntries(Object.keys(EMPTY).map((k) => [k, data[k] ?? ""])),
        data_inizio: toRomeInput(data.data_inizio), data_fine: toRomeInput(data.data_fine) });
      setPreview(assetUrl(data.cover_url));
    });
  }, [id]);

  const set = (k) => (v) => setF((p) => ({ ...p, [k]: typeof v === "string" ? v : v.target.value }));
  const suggestCode = async () => {
    const { data } = await api.get("/events/next-code", { params: { tipologia: f.tipologia, data_inizio: f.data_inizio } });
    setF((p) => ({ ...p, codice: data.codice }));
  };
  const pickCover = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setCover(file);
    setPreview(URL.createObjectURL(file));
  };

  const submit = async (e) => {
    e.preventDefault();
    const errs = validate(f);
    setErrors(errs);
    if (Object.keys(errs).length) return toast.error("Correggi i campi evidenziati");
    setBusy(true);
    const payload = { ...f, max_partecipanti: f.max_partecipanti === "" ? null : Number(f.max_partecipanti), data_fine: f.data_fine || null };
    try {
      const { data } = id ? await api.put(`/events/${id}`, payload) : await api.post("/events", payload);
      if (cover) {
        const fd = new FormData();
        fd.append("file", cover);
        await api.post(`/events/${data.id}/cover`, fd).catch((err) => toast.error(errMsg(err, "Caricamento copertina non riuscito")));
      }
      toast.success(id ? "Evento aggiornato" : "Evento creato");
      navigate(`/eventi/${data.id}`);
    } catch (err) {
      setErrors(fieldErrors(err));
      toast.error(errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  const inp = (k, props = {}) => (
    <input value={f[k]} onChange={set(k)} className={`input-lux ${errors[k] ? "input-error" : ""}`} data-testid={`event-${k}-input`} {...props} />
  );
  const area = (k, rows = 3) => (
    <textarea value={f[k]} onChange={set(k)} rows={rows} className="input-lux resize-y" data-testid={`event-${k}-input`} />
  );

  return (
    <form onSubmit={submit} noValidate data-testid="event-form">
      <PageHeader eyebrow={id ? "Modifica evento" : "Creazione guidata"} title={id ? f.nome || "Evento" : "Nuovo evento"}>
        <button type="button" className="btn-outline" onClick={() => navigate(-1)} data-testid="event-form-cancel-button">Annulla</button>
        <button type="submit" className="btn-primary" disabled={busy} data-testid="event-form-submit-button">{busy ? "Salvataggio…" : "Salva evento"}</button>
      </PageHeader>
      <div className="grid gap-10 lg:grid-cols-[1fr_380px] [&>*]:min-w-0">
        <div className="space-y-12 min-w-0">
          <section className="card-lux p-6 sm:p-10 space-y-6">
            <p className="font-display text-2xl">1 · L'evento</p>
            <Field label="Nome evento *" error={errors.nome}>{inp("nome", { placeholder: "Sfilata Collezione Sposa 2027" })}</Field>
            <div className="grid sm:grid-cols-2 gap-6">
              <Field label="Tipologia" error={errors.tipologia}><NSelect value={f.tipologia} onChange={set("tipologia")} options={TIPOLOGIE} testId="event-tipologia-select" /></Field>
              <Field label="Codice univoco" error={errors.codice} hint="Lascia vuoto per generarlo automaticamente">
                <div className="flex">
                  {inp("codice", { placeholder: "SFI-2027-01", className: `input-lux uppercase font-code ${errors.codice ? "input-error" : ""}` })}
                  <button type="button" onClick={suggestCode} className="border border-l-0 border-[#DDD2C1] px-3 hover:bg-[#F5EFE6]" title="Genera codice" data-testid="event-generate-code-button"><RefreshCw size={14} /></button>
                </div>
              </Field>
            </div>
            <Field label="Descrizione">{area("descrizione", 4)}</Field>
          </section>
          <section className="card-lux p-6 sm:p-10 space-y-6">
            <p className="font-display text-2xl">2 · Quando e dove</p>
            <div className="grid sm:grid-cols-2 gap-6">
              <Field label="Data e ora inizio *" error={errors.data_inizio} testId="event-data_inizio-field"><DateTimeField value={f.data_inizio} onChange={set("data_inizio")} error={errors.data_inizio} testId="event-data_inizio" /></Field>
              <Field label="Data e ora fine" error={errors.data_fine} testId="event-data_fine-field"><DateTimeField value={f.data_fine} onChange={set("data_fine")} error={errors.data_fine} testId="event-data_fine" /></Field>
              <Field label="Sede *" error={errors.sede}>{inp("sede", { placeholder: "Salerno" })}</Field>
              <Field label="Max partecipanti" error={errors.max_partecipanti}>{inp("max_partecipanti", { type: "number", min: 1 })}</Field>
            </div>
            <Field label="Indirizzo">{inp("indirizzo")}</Field>
            <Field label="Link mappa">{inp("link_mappa", { placeholder: "https://maps.google.com/…" })}</Field>
          </section>
          <section className="card-lux p-6 sm:p-10 space-y-6">
            <p className="font-display text-2xl">3 · Per gli ospiti e lo staff</p>
            <Field label="Istruzioni per gli invitati">{area("istruzioni")}</Field>
            <Field label="Contatti organizzativi">{area("contatti_organizzativi", 2)}</Field>
            <Field label="Note riservate (non visibili agli invitati)">{area("note_riservate")}</Field>
          </section>
        </div>
        <aside className="space-y-8 lg:sticky lg:top-28 self-start">
          <div className="card-lux p-6">
            <p className="eyebrow mb-4">Immagine copertina</p>
            <button type="button" onClick={() => fileRef.current?.click()} className="w-full aspect-[4/3] bg-[#F5EFE6] border border-dashed border-[#DDD2C1] overflow-hidden grid place-items-center hover:border-[#B89758]" data-testid="event-cover-dropzone">
              {preview ? <img src={preview} alt="Anteprima copertina" className="h-full w-full object-cover" /> :
                <span className="flex flex-col items-center gap-2 text-sm text-[#8C8379]"><ImagePlus size={22} />Carica immagine</span>}
            </button>
            <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={pickCover} data-testid="event-cover-input" />
            <p className="text-xs text-[#8C8379] mt-3">JPG, PNG o WEBP · max 8 MB</p>
          </div>
          <div className="card-lux p-6">
            <Field label="Stato evento" error={errors.stato}><NSelect value={f.stato} onChange={set("stato")} options={EVENT_STATI} testId="event-stato-select" /></Field>
          </div>
        </aside>
      </div>
    </form>
  );
}
