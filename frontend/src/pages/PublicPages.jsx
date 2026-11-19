import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, errMsg } from "@/lib/api";
import { useBrand } from "@/lib/brand";
import { PublicShell } from "@/pages/Invito";

export function Privacy() {
  const brand = useBrand();
  return (
    <PublicShell brand={brand}>
      <article className="px-6 py-12 fade-up" data-testid="privacy-page">
        <p className="eyebrow mb-3">{brand?.nome || "Atelier Signore"}</p>
        <h1 className="font-display text-4xl mb-8">Informativa privacy</h1>
        <div className="text-sm leading-relaxed text-[#2C2926] whitespace-pre-line" data-testid="privacy-text">{brand?.privacy_text || "Caricamento…"}</div>
        <button onClick={() => window.history.back()} className="btn-outline mt-10" data-testid="privacy-back-button">Torna indietro</button>
      </article>
    </PublicShell>
  );
}

export function Disiscrizione() {
  const { token } = useParams();
  const brand = useBrand();
  const [state, setState] = useState(null);
  const [done, setDone] = useState("");
  useEffect(() => { api.get(`/public/unsubscribe/${token}`).then((r) => setState(r.data)).catch((e) => setDone(errMsg(e))); }, [token]);
  const confirm = () => api.post(`/public/unsubscribe/${token}`).then(() => setDone("Disiscrizione completata. Non riceverà più comunicazioni promozionali.")).catch((e) => setDone(errMsg(e)));
  return (
    <PublicShell brand={brand}>
      <section className="px-6 py-16 text-center" data-testid="unsubscribe-page">
        <h1 className="font-display text-4xl mb-6">Gestione iscrizione</h1>
        {done ? <p className="text-sm" data-testid="unsubscribe-result">{done}</p> : state && (
          <>
            <p className="text-sm text-[#57514A] mb-8">Gentile {state.nome}, confermi di non voler più ricevere comunicazioni da {brand?.nome || "Atelier Signore"}.</p>
            <button onClick={confirm} className="btn-primary" data-testid="unsubscribe-confirm-button">Conferma disiscrizione</button>
          </>
        )}
      </section>
    </PublicShell>
  );
}
