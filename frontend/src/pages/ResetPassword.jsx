import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CheckCircle2 } from "lucide-react";
import { api, errMsg } from "@/lib/api";
import { applyTheme, PLATFORM_THEME } from "@/lib/brand";
import { PlatformLogo } from "@/components/PlatformBrand";

export default function ResetPassword() {
  const { token } = useParams();
  const [info, setInfo] = useState(null);
  const [pwd, setPwd] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    applyTheme(PLATFORM_THEME);
    api.get(`/auth/reset-password/${token}`, { noTenant: true }).then((r) => setInfo(r.data)).catch((e) => setInfo({ invalid: errMsg(e, "Link non valido o scaduto") }));
  }, [token]);
  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (pwd.length < 8) return setError("La password deve avere almeno 8 caratteri");
    if (pwd !== confirm) return setError("Le password non coincidono");
    setBusy(true);
    try { await api.post("/auth/reset-password", { token, password: pwd }, { noTenant: true }); setDone(true); } catch (x) { setError(errMsg(x)); } finally { setBusy(false); }
  };
  const invite = info?.kind === "invite";
  return (
    <div className="min-h-screen grid place-items-center bg-[#F7F9FC] px-5 py-12">
      <div className="w-full max-w-md rounded-3xl bg-white border border-[#E3E8F2] p-8 sm:p-10 fade-up" data-testid="reset-password-page">
        <PlatformLogo className="h-10 mb-8" />
        {!info ? <p className="eyebrow">Verifica del link…</p> : info.invalid ? (
          <div data-testid="reset-invalid">
            <h1 className="font-display text-3xl text-[#1B2A5E] mb-3">Link non valido</h1>
            <p className="text-[15px] text-[#4B5563] mb-8">{info.invalid}. Puoi richiederne uno nuovo dalla pagina di accesso.</p>
            <Link to="/login" className="lp-btn-primary" data-testid="reset-back-login">Torna all'accesso</Link>
          </div>
        ) : done ? (
          <div data-testid="reset-success">
            <CheckCircle2 size={40} className="text-[#12B886] mb-4" />
            <h1 className="font-display text-3xl text-[#1B2A5E] mb-3">Password aggiornata</h1>
            <p className="text-[15px] text-[#4B5563] mb-8">Ora puoi accedere con la nuova password.</p>
            <Link to="/login" className="lp-btn-primary" data-testid="reset-go-login">Vai all'accesso</Link>
          </div>
        ) : (
          <form onSubmit={submit} data-testid="reset-form">
            <h1 className="font-display text-3xl text-[#1B2A5E] mb-2">{invite ? "Imposta la password" : "Nuova password"}</h1>
            <p className="text-[15px] text-[#4B5563] mb-8">Account: <b className="font-medium">{info.email}</b></p>
            <label className="block mb-5"><span className="eyebrow block mb-2">Nuova password (min. 8 caratteri)</span>
              <input type="password" autoComplete="new-password" value={pwd} onChange={(e) => setPwd(e.target.value)} className="input-lux" data-testid="reset-password-input" /></label>
            <label className="block mb-6"><span className="eyebrow block mb-2">Conferma password</span>
              <input type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} className="input-lux" data-testid="reset-confirm-input" /></label>
            {error && <div className="mb-6 border-l-2 border-[#EF4444] bg-[#FEF2F2] px-4 py-3 text-sm text-[#991B1B]" data-testid="reset-error">{error}</div>}
            <button type="submit" disabled={busy} className="btn-primary w-full py-4" data-testid="reset-submit-button">{busy ? "Salvataggio…" : "Salva password"}</button>
          </form>
        )}
      </div>
    </div>
  );
}
