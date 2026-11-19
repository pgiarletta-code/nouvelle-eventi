import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";

const STATI = [["nuova", "Nuova", "bg-[#E8F1FF] text-[#1B2A5E]"], ["contattata", "Contattata", "bg-[#ECFDF5] text-[#065F46]"], ["chiusa", "Chiusa", "bg-[#F3F4F6] text-[#4B5563]"]];

export function DemoRequests() {
  const [list, setList] = useState(null);
  const [filter, setFilter] = useState("");
  const load = () => api.get("/platform/demo-requests", { params: filter ? { stato: filter } : {} }).then((r) => setList(r.data)).catch((e) => toast.error(errMsg(e)));
  useEffect(() => { load(); }, [filter]); // eslint-disable-line react-hooks/exhaustive-deps
  const setStato = async (r, stato) => {
    try { await api.patch(`/platform/demo-requests/${r.id}`, { stato }); toast.success("Stato aggiornato"); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div data-testid="demo-requests">
      <NotifySettings />
      <div className="flex flex-wrap gap-2 mb-6">
        {[["", "Tutte"], ...STATI].map(([k, l]) => (
          <button key={k || "all"} onClick={() => setFilter(k)} className={`px-4 py-2 rounded-full text-sm font-medium border transition-colors ${filter === k ? "bg-[#1B2A5E] text-white border-[#1B2A5E]" : "bg-white text-[#1B2A5E] border-[#D5DEEA] hover:border-[#1B2A5E]"}`} data-testid={`demo-filter-${k || "all"}`}>{l}</button>
        ))}
      </div>
      {list === null ? <p className="eyebrow">Caricamento…</p> : !list.length ? (
        <p className="py-10 text-[#4B5563]" data-testid="demo-requests-empty">Nessuna richiesta demo.</p>
      ) : (
        <div className="overflow-x-auto border border-[#E3E8F2] bg-white rounded-2xl">
          <table className="w-full text-sm min-w-[960px]">
            <thead className="bg-[#F7F9FC] text-left text-xs uppercase tracking-[0.14em] text-[#1B2A5E]">
              <tr>{["Data", "Nome", "Azienda", "Email", "Telefono", "Settore", "Messaggio", "Stato"].map((h) => <th key={h} className="px-4 py-3 font-semibold">{h}</th>)}</tr>
            </thead>
            <tbody>
              {list.map((r) => (
                <tr key={r.id} className="border-t border-[#EEF2F7] align-top" data-testid={`demo-row-${r.id}`}>
                  <td className="px-4 py-3 whitespace-nowrap text-[#4B5563]">{fmtDateTime(r.created_at)}</td>
                  <td className="px-4 py-3 font-medium text-[#1B2A5E]">{r.nome} {r.cognome}</td>
                  <td className="px-4 py-3">{r.azienda}</td>
                  <td className="px-4 py-3"><a href={`mailto:${r.email}`} className="underline underline-offset-2">{r.email}</a></td>
                  <td className="px-4 py-3 whitespace-nowrap">{r.telefono || "–"}</td>
                  <td className="px-4 py-3">{r.settore || "–"}</td>
                  <td className="px-4 py-3 max-w-[280px] whitespace-pre-line text-[#374151]">{r.messaggio || "–"}</td>
                  <td className="px-4 py-3">
                    <select value={r.stato} onChange={(e) => setStato(r, e.target.value)}
                      className={`rounded-full px-3 py-1.5 text-xs font-semibold border-0 ${STATI.find((s) => s[0] === r.stato)?.[2] || ""}`} data-testid={`demo-stato-${r.id}`}>
                      {STATI.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function NotifySettings() {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get("/platform/settings").then((r) => setEmail(r.data.demo_notify_email)).catch(() => {}); }, []);
  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { const { data } = await api.put("/platform/settings", { demo_notify_email: email }); setEmail(data.demo_notify_email); toast.success("Email notifiche salvata"); } catch (x) { toast.error(errMsg(x)); } finally { setBusy(false); }
  };
  const test = async () => {
    setBusy(true);
    try { const { data } = await api.post("/platform/settings/test-demo-notify"); toast.success(`Email di prova inviata a ${data.to}`); } catch (x) { toast.error(errMsg(x)); } finally { setBusy(false); }
  };
  return (
    <form onSubmit={save} className="mb-8 rounded-2xl border border-[#E3E8F2] bg-white p-5 flex flex-wrap items-end gap-3" data-testid="demo-notify-settings">
      <label className="flex-1 min-w-[260px]">
        <span className="block text-xs uppercase tracking-[0.14em] font-semibold text-[#1B2A5E] mb-2">Email notifiche richieste demo</span>
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="lp-input" data-testid="demo-notify-email-input" />
      </label>
      <button type="submit" disabled={busy} className="lp-btn-primary" data-testid="demo-notify-save-button">Salva</button>
      <button type="button" disabled={busy} onClick={test} className="px-5 py-3 rounded-full border border-[#D5DEEA] text-sm font-semibold text-[#1B2A5E] hover:border-[#1B2A5E]" data-testid="demo-notify-test-button">Invia email di prova</button>
    </form>
  );
}
