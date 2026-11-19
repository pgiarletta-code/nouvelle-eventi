import { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { homeFor, useAuth } from "@/context/AuthContext";
import { errMsg } from "@/lib/api";
import { applyTheme, PLATFORM_THEME } from "@/lib/brand";
import { PlatformLogo } from "@/components/PlatformBrand";


export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { applyTheme(PLATFORM_THEME); }, []);

  if (user) return <Navigate to={homeFor(user)} replace />;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const u = await login(email, password);
      navigate(homeFor(u), { replace: true });
    } catch (err) {
      setError(errMsg(err, "Credenziali non valide"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-[1.1fr_1fr]">
      <div className="relative hidden lg:flex flex-col justify-between overflow-hidden bg-[#1B2A5E] p-14 text-white" data-testid="login-platform-panel">
        <div className="absolute -right-32 -top-32 h-96 w-96 rounded-full bg-[#12B886]/25 blur-3xl" />
        <div className="absolute -left-20 bottom-0 h-80 w-80 rounded-full bg-[#2F6BFF]/25 blur-3xl" />
        <div className="relative fade-up"><PlatformLogo className="h-52 drop-shadow-[0_20px_40px_rgba(0,0,0,0.35)]" variant="full-white" /></div>
        <div className="relative fade-up">
          <p className="text-[11px] uppercase tracking-[0.3em] text-[#5EEAD4] mb-4">Piattaforma eventi</p>
          <p className="text-3xl xl:text-4xl leading-tight font-semibold max-w-lg">Inviti, iscrizioni e check-in per ogni cliente, in un unico posto.</p>
        </div>
      </div>
      <div className="flex items-center justify-center px-6 py-16 sm:px-12">
        <form onSubmit={submit} className="w-full max-w-sm fade-up" data-testid="login-form">
          <PlatformLogo className="h-12" />
          <div className="h-px w-24 my-10 bg-gradient-to-r from-[#12B886] to-transparent" />
          <h1 className="font-display text-4xl sm:text-5xl font-normal mb-3">Accedi</h1>
          <p className="text-sm text-[#736B63] mb-10">Area riservata a Studio Nouvelle, agli staff dei clienti e agli operatori di ingresso.</p>
          <label className="block mb-6">
            <span className="eyebrow block mb-2">Email</span>
            <input type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} className="input-lux" data-testid="login-email-input" />
          </label>
          <label className="block mb-8">
            <span className="eyebrow block mb-2">Password</span>
            <input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} className="input-lux" data-testid="login-password-input" />
          </label>
          {error && <div className="mb-6 border-l-2 border-[#EF4444] bg-[#FEF2F2] px-4 py-3 text-sm text-[#991B1B]" data-testid="login-error">{error}</div>}
          <button type="submit" disabled={busy} className="btn-primary w-full py-4" data-testid="login-submit-button">
            {busy ? "Accesso in corso…" : "Entra"} <ArrowRight size={14} />
          </button>
        </form>
      </div>
    </div>
  );
}
