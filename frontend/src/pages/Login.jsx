import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { errMsg } from "@/lib/api";
import { Brand } from "@/components/AdminLayout";

const HERO = "/brand/collezione-maison.jpg";

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={user.role === "admin" ? "/" : "/check-in"} replace />;

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const u = await login(email, password);
      navigate(u.role === "admin" ? "/" : "/check-in", { replace: true });
    } catch (err) {
      setError(errMsg(err, "Credenziali non valide"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-[1.1fr_1fr]">
      <div className="relative hidden lg:block overflow-hidden grain">
        <img src={HERO} alt="Atelier Signore, dettaglio sartoriale" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#141311]/80 via-[#141311]/10 to-transparent" />
        <div className="absolute bottom-14 left-14 right-14 text-[#FAF8F5] fade-up">
          <p className="text-[11px] uppercase tracking-[0.3em] text-[#D9C291] mb-4">Alta sartoria sposa</p>
          <p className="font-display text-4xl xl:text-5xl leading-tight italic">“Ogni abito è un invito a un giorno che non si dimentica.”</p>
        </div>
      </div>
      <div className="flex items-center justify-center px-6 py-16 sm:px-12">
        <form onSubmit={submit} className="w-full max-w-sm fade-up" data-testid="login-form">
          <Brand />
          <div className="gold-rule w-24 my-10" />
          <h1 className="font-display text-4xl sm:text-5xl font-normal mb-3">Accedi</h1>
          <p className="text-sm text-[#736B63] mb-10">Area riservata allo staff dell'atelier e agli operatori di ingresso.</p>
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
