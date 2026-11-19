import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus, Trash2 } from "lucide-react";
import { api, errMsg, fieldErrors } from "@/lib/api";
import { Empty, Field } from "@/components/ui-atelier";
import DateField from "@/components/DateField";

const EMPTY = { nome: "", data: "", ora_inizio: "", ora_fine: "", capienza: "" };

export default function SessionsPanel({ eventId, eventStart, onChange }) {
  const [list, setList] = useState(null);
  const [f, setF] = useState({ ...EMPTY, data: eventStart || "" });
  const [errors, setErrors] = useState({});
  const load = useCallback(() => api.get(`/events/${eventId}/sessions`).then((r) => setList(r.data)), [eventId]);
  useEffect(() => { load(); }, [load]);

  const add = async (e) => {
    e.preventDefault();
    setErrors({});
    try {
      const { data } = await api.post(`/events/${eventId}/sessions`, { ...f, capienza: f.capienza === "" ? null : Number(f.capienza) });
      setList(data); setF({ ...EMPTY, data: f.data }); toast.success("Sessione aggiunta"); onChange?.();
    } catch (err) { setErrors(fieldErrors(err)); toast.error(errMsg(err)); }
  };
  const remove = async (sid) => {
    try { setList((await api.delete(`/events/${eventId}/sessions/${sid}`)).data); onChange?.(); } catch (err) { toast.error(errMsg(err)); }
  };
  const inp = (k, props) => <input value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} className={`input-lux ${errors[k] ? "input-error" : ""}`} data-testid={`session-${k}-input`} {...props} />;

  return (
    <div className="space-y-8" data-testid="sessions-panel">
      {list === null ? <div className="eyebrow">Caricamento…</div> : list.length === 0 ? <Empty text="Nessuna sessione: l'evento ha un'unica fascia oraria." testId="sessions-empty" /> : (
        <div className="grid md:grid-cols-2 gap-4">
          {list.map((s) => (
            <div key={s.id} className="card-lux p-6 flex justify-between gap-4" data-testid={`session-card-${s.id}`}>
              <div>
                <p className="font-display text-2xl">{s.nome}</p>
                <p className="text-sm text-[#57514A] mt-1">{s.label.split(" · ")[1]}</p>
                <p className="text-xs text-[#8C8379] mt-3" data-testid={`session-capacity-${s.id}`}>
                  {s.occupati} posti occupati{s.capienza ? ` / ${s.capienza}` : ""} · {s.invitati} inviti assegnati
                </p>
              </div>
              <button className="btn-ghost btn-sm self-start" onClick={() => remove(s.id)} title="Elimina" data-testid={`session-delete-${s.id}`}><Trash2 size={14} /></button>
            </div>
          ))}
        </div>
      )}
      <form onSubmit={add} noValidate className="card-lux p-6 sm:p-8 grid sm:grid-cols-5 gap-4 items-start" data-testid="session-form">
        <div className="sm:col-span-5 font-display text-xl">Nuova sessione</div>
        <Field label="Nome" error={errors.nome}>{inp("nome", { placeholder: "Prima uscita" })}</Field>
        <Field label="Data" error={errors.data}><DateField value={f.data} onChange={(v) => setF({ ...f, data: v })} error={errors.data} testId="session-data-input" /></Field>
        <Field label="Ora inizio" error={errors.ora_inizio}>{inp("ora_inizio", { placeholder: "HH:mm", maxLength: 5 })}</Field>
        <Field label="Ora fine" error={errors.ora_fine} testId="session-ora-fine-field">{inp("ora_fine", { placeholder: "HH:mm", maxLength: 5 })}</Field>
        <Field label="Capienza" error={errors.capienza}>{inp("capienza", { type: "number", min: 1 })}</Field>
        <button type="submit" className="btn-primary sm:col-span-5 justify-self-start" data-testid="session-add-button"><Plus size={13} />Aggiungi sessione</button>
      </form>
    </div>
  );
}
