import { useEffect, useRef, useState } from "react";
import { Html5Qrcode } from "html5-qrcode";
import { Camera, CameraOff } from "lucide-react";

export default function QrScanner({ onScan }) {
  const [active, setActive] = useState(false);
  const [error, setError] = useState("");
  const cb = useRef(onScan);
  const last = useRef({ v: "", t: 0 });
  cb.current = onScan;

  useEffect(() => {
    if (!active) return undefined;
    const scanner = new Html5Qrcode("qr-reader", { verbose: false });
    let started = false;
    let cancelled = false;
    const stop = () => scanner.stop().then(() => scanner.clear()).catch(() => {});
    setError("");
    scanner.start(
      { facingMode: "environment" },
      { fps: 12, qrbox: (w, h) => { const s = Math.floor(Math.min(w, h) * 0.72); return { width: s, height: s }; } },
      (text) => {
        const now = Date.now();
        if (text === last.current.v && now - last.current.t < 3000) return;
        last.current = { v: text, t: now };
        cb.current(text);
      },
      () => {}
    ).then(() => { started = true; if (cancelled) stop(); })
      .catch(() => { setError("Fotocamera non disponibile: consenti l'accesso o usa il codice alternativo."); setActive(false); });
    return () => { cancelled = true; if (started) stop(); };
  }, [active]);

  return (
    <div data-testid="qr-scanner">
      <div className={`relative overflow-hidden bg-[#141311] ${active ? "aspect-square" : "aspect-[4/3]"} w-full`}>
        <div id="qr-reader" className="w-full h-full" />
        {!active && (
          <button onClick={() => setActive(true)} className="absolute inset-0 flex flex-col items-center justify-center gap-4 text-[#FAF8F5]" data-testid="qr-scanner-start-button">
            <span className="h-16 w-16 rounded-full border border-[#B89758] grid place-items-center"><Camera size={26} className="text-[#D9C291]" /></span>
            <span className="text-xs uppercase tracking-[0.2em]">Attiva fotocamera</span>
          </button>
        )}
      </div>
      {active && (
        <button onClick={() => setActive(false)} className="btn-outline w-full mt-3" data-testid="qr-scanner-stop-button"><CameraOff size={14} />Ferma fotocamera</button>
      )}
      {error && <p className="mt-3 text-sm text-[#991B1B]" data-testid="qr-scanner-error">{error}</p>}
    </div>
  );
}
