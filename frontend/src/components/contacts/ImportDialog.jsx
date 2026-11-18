import { useRef, useState } from "react";
import { FileSpreadsheet } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api, errMsg } from "@/lib/api";

export default function ImportDialog({ open, onOpenChange, onDone }) {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const ref = useRef();

  const reset = (v) => { onOpenChange(v); if (!v) { setFile(null); setResult(null); setError(""); } };
  const upload = async () => {
    const fd = new FormData();
    fd.append("file", file);
    setBusy(true); setError(""); setResult(null);
    try {
      const { data } = await api.post("/contacts/import", fd);
      setResult(data);
      onDone();
    } catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };

  return (
    <Dialog open={open} onOpenChange={reset}>
      <DialogContent className="max-w-lg rounded-none bg-[#FAF8F5]" data-testid="import-dialog">
        <DialogHeader>
          <p className="eyebrow">Importazione</p>
          <DialogTitle className="font-display text-3xl font-normal">Importa contatti</DialogTitle>
          <DialogDescription className="text-sm text-[#736B63]">File .csv o .xlsx con intestazioni: nome, cognome, email, telefono, tipo, fonte, sede, data nozze, consenso whatsapp, consenso newsletter, note.</DialogDescription>
        </DialogHeader>
        <button onClick={() => ref.current?.click()} className="w-full border border-dashed border-[#DDD2C1] bg-white py-10 flex flex-col items-center gap-3 hover:border-[#B89758]" data-testid="import-dropzone">
          <FileSpreadsheet size={26} className="text-[#B89758]" />
          <span className="text-sm">{file ? file.name : "Seleziona un file"}</span>
        </button>
        <input ref={ref} type="file" accept=".csv,.xlsx" className="hidden" onChange={(e) => { setFile(e.target.files?.[0] || null); setResult(null); }} data-testid="import-file-input" />
        {result && (
          <div className="border-l-2 border-[#10B981] bg-[#ECFDF5] px-4 py-3 text-sm text-[#065F46]" data-testid="import-result-message">
            {result.message}
            {result.non_validi > 0 && <div className="text-xs mt-1">{result.non_validi} righe senza email né telefono ignorate</div>}
          </div>
        )}
        {error && <div className="border-l-2 border-[#EF4444] bg-[#FEF2F2] px-4 py-3 text-sm text-[#991B1B]" data-testid="import-error">{error}</div>}
        <div className="flex justify-end gap-3">
          <button className="btn-outline" onClick={() => reset(false)} data-testid="import-close-button">Chiudi</button>
          <button className="btn-primary" disabled={!file || busy} onClick={upload} data-testid="import-submit-button">{busy ? "Importazione…" : "Importa"}</button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
