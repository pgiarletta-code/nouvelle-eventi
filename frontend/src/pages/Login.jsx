import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { homeFor, useAuth } from "@/context/AuthContext";
import { api, errMsg } from "@/lib/api";
import { applyTheme, PLATFORM_THEME } from "@/lib/brand";
import { PlatformLogo } from "@/components/PlatformBrand";

const PHOTO = "/landing/login-bridal-runway.webp";
const PHOTO_SM = "/landing/login-bridal-runway-sm.webp";

const PhotoPanel = () => (
  <div className="relative hidden lg:block overflow-hidden bg-[#2A211A]" data-testid="login-platform-panel">
    <img src={PHOTO} alt="Sfilata sposa in un atelier, ospiti in sala" className="absolute inset-0 h-full w-full object-cover object-center scale-[1.02]" fetchPriority="high" data-testid="login-photo" />
    <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-black/35" />
    <div className="relative h-full flex flex-col justify-between p-12 xl:p-16 text-white">
      <PlatformLogo className="h-24 xl:h-28 w-fit drop-shadow-[0_10px_30px_rgba(0,0,0,0.45)]" variant="full-white" />
      <div className="max-w-xl fade-up">
        <p className="text-xs uppercase tracking-[0.3em] text-[#5EEAD4] mb-4 font-medium">Ogni invito, un'emozione</p>
        <p className="text-4xl xl:text-5xl leading-[1.1] font-semibold">Dal primo invito all'ultimo ospite in sala.</p>
        <p className="mt-5 text-base text-white/85 max-w-md">Inviti digitali, conferme, check-in con QR e report: tutto quello che serve per eventi che si ricordano.</p>
      </div>
    </div>
  </div>
);

const MobilePhoto = () => (
  <div className="relative lg:hidden h-72 sm:h-80 overflow-hidden bg-[#2A211A]" data-testid="login-photo-mobile">
    <img src={PHOTO_SM} alt="" className="absolute inset-0 h-full w-full object-cover object-[50%_30%]" fetchPriority="high" />
    <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-black/30" />
    <div className="absolute bottom-5 left-5 right-5 flex items-end justify-between gap-4 text-white">
      <PlatformLogo className="h-16" variant="full-white" />
      <p className="text-sm font-medium text-right max-w-[11rem] leading-snug">Dal primo invito all'ultimo ospite in sala.</p>
    </div>
  </div>
);

function ForgotForm({ initialEmail, onBack }) {
  const [email, setEmail] = useState(initialEmail || "");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setError(""); setBusy(true);
    try { const { data } = await api.post("/auth/forgot-password", { email }, { noTenant: true }); setMsg(data.message); } catch (x) { setError(errMsg(x)); } finally { setBusy(false); }
  };
  return (
    <form onSubmit={submit} className="w-full max-w-sm fade-up" data-testid="forgot-form">
      <button type="button" onClick={onBack} className="inline-flex items-center gap-2 text-xs uppercase tracking-[0.18em] font-medium text-[#1B2A5E] hover:text-[#12B886] mb-10" data-testid="forgot-back-button"><ArrowLeft size={14} />Torna all'accesso</button>
      <h1 className="font-display text-4xl text-[#1B2A5E] mb-3">Password dimenticata</h1>
      <p className="text-[15px] text-[#4B5563] mb-8">Inserisci la tua email: ti invieremo un link per impostare una nuova password (valido 60 minuti).</p>
      {msg ? <div className="border-l-2 border-[#12B886] bg-[#ECFDF5] px-4 py-3 text-sm text-[#065F46]" data-testid="forgot-success">{msg}</div> : (
        <>
          <label className="block mb-6"><span className="eyebrow block mb-2">Email</span>
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="input-lux" data-testid="forgot-email-input" /></label>
          {error && <div className="mb-6 border-l-2 border-[#EF4444] bg-[#FEF2F2] px-4 py-3 text-sm text-[#991B1B]" data-testid="forgot-error">{error}</div>}
          <button type="submit" disabled={busy} className="btn-primary w-full py-4" data-testid="forgot-submit-button">{busy ? "Invio…" : "Invia link"}</button>
        </>
      )}
    </form>
  );
}

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [forgot, setForgot] = useState(false);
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
    <div className="min-h-screen lg:grid lg:grid-cols-[1.15fr_1fr] bg-white">
      <PhotoPanel />
      <MobilePhoto />
      <div className="flex items-center justify-center px-5 py-10 sm:px-12 lg:py-16">
        {forgot ? <ForgotForm initialEmail={email} onBack={() => setForgot(false)} /> : <form onSubmit={submit} className="w-full max-w-sm fade-up" data-testid="login-form">
          <Link to="/" className="inline-flex items-center gap-2 text-xs uppercase tracking-[0.18em] font-medium text-[#1B2A5E] hover:text-[#12B886] transition-colors mb-10" data-testid="login-discover-link">
            <ArrowLeft size={14} />Scopri Nouvelle Eventi
          </Link>
          <PlatformLogo className="h-11 hidden lg:block" />
          <div className="h-px w-24 my-8 bg-gradient-to-r from-[#12B886] to-transparent hidden lg:block" />
          <h1 className="font-display text-4xl sm:text-5xl mb-3 text-[#1B2A5E]">Accedi</h1>
          <p className="text-[15px] text-[#4B5563] mb-9">Area riservata a Studio Nouvelle, agli staff dei clienti e agli operatori di ingresso.</p>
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
          <button type="button" onClick={() => setForgot(true)} className="mt-6 text-sm font-medium text-[#1B2A5E] underline underline-offset-4 hover:text-[#12B886]" data-testid="forgot-password-link">Password dimenticata?</button>
        </form>}
      </div>
    </div>
  );
}
