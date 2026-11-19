import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "@/lib/api";
import { PlatformLogo } from "@/components/PlatformBrand";

export function LegacyRedirect({ path }) {
  const params = useParams();
  const navigate = useNavigate();
  const [unavailable, setUnavailable] = useState(false);
  useEffect(() => {
    const rest = path.replace(":token", params.token || "").replace(":codice", params.codice || "");
    const url = params.token ? `/public/resolve/${params.token}` : "/public/resolve";
    api.get(url, { params: { host: window.location.hostname, ...(params.codice ? { codice: params.codice } : {}) }, noTenant: true })
      .then((r) => navigate(`/${r.data.slug || "atelier-signore"}/${rest}${window.location.search}`, { replace: true }))
      .catch(() => setUnavailable(true));
  }, [path, params.token, params.codice, navigate]);
  if (unavailable) return <PaginaNonDisponibile />;
  return <div className="min-h-screen grid place-items-center eyebrow" data-testid="legacy-redirect">Reindirizzamento…</div>;
}

export const PaginaNonDisponibile = () => (
  <div className="min-h-screen grid place-items-center px-6 bg-white" data-testid="page-unavailable">
    <div className="text-center max-w-md flex flex-col items-center">
      <PlatformLogo className="h-28 mb-8" variant="full" />
      <h1 className="font-display text-4xl sm:text-5xl mb-4 text-[#1B2A5E]">Pagina non disponibile</h1>
      <p className="text-sm text-[#736B63]">Il link non è valido oppure la pagina non è al momento accessibile.</p>
    </div>
  </div>
);
