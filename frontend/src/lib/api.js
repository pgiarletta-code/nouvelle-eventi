import axios from "axios";

export const BACKEND = process.env.REACT_APP_BACKEND_URL;
export const api = axios.create({ baseURL: `${BACKEND}/api` });
export const TOKEN_KEY = "as_token";
export const TENANT_KEY = "as_tenant_slug";

let publicSlug = null;
export const setPublicSlug = (s) => { publicSlug = s || null; };
export const currentSlug = () => publicSlug || localStorage.getItem(TENANT_KEY) || "";

api.interceptors.request.use((config) => {
  const t = localStorage.getItem(TOKEN_KEY);
  if (t) config.headers.Authorization = `Bearer ${t}`;
  const slug = currentSlug();
  if (slug && !config.noTenant) config.headers["X-Tenant-Slug"] = slug;
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (error) => {
    const url = error?.config?.url || "";
    if (error?.response?.status === 401 && !url.includes("/auth/login") && localStorage.getItem(TOKEN_KEY)) {
      localStorage.removeItem(TOKEN_KEY);
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export const assetUrl = (p) => (p ? `${BACKEND}${p}` : null);

export function errMsg(e, fallback = "Si è verificato un errore") {
  const d = e?.response?.data?.detail;
  if (!d) return fallback;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((x) => x?.msg).filter(Boolean).join(" ") || fallback;
  return d.message || fallback;
}

export const fieldErrors = (e) => e?.response?.data?.detail?.fields || {};
