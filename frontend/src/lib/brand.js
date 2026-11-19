import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, currentSlug } from "@/lib/api";

const cache = {};
const DEFAULT = { primary: "#1A1816", accent: "#B89758" };
export const PLATFORM_THEME = { colore_primario: "#1B2A5E", colore_accento: "#12B886" };
export const PLATFORM_LOGO = {
  horizontal: "/platform/nouvelle-eventi-horizontal.png", full: "/platform/nouvelle-eventi-logo.png", icon: "/platform/icon-192.png",
  "full-white": "/platform/nouvelle-eventi-logo-white.png", "horizontal-white": "/platform/nouvelle-eventi-horizontal-white.png",
};

export function applyTheme(brand) {
  const root = document.documentElement.style;
  root.setProperty("--brand-primary", brand?.colore_primario || DEFAULT.primary);
  root.setProperty("--brand-accent", brand?.colore_accento || DEFAULT.accent);
  root.setProperty("--gold", brand?.colore_accento || DEFAULT.accent);
}

export function useBrand() {
  const key = currentSlug() || "_";
  const [brand, setBrand] = useState(cache[key] || null);
  useEffect(() => {
    if (cache[key]) { applyTheme(cache[key]); setBrand(cache[key]); return; }
    api.get("/public/settings").then((r) => { cache[key] = r.data; applyTheme(r.data); setBrand(r.data); })
      .catch((e) => setBrand(e?.response?.status ? { unavailable: true } : { logo_url: "/brand/logo.png" }));
  }, [key]);
  return brand;
}

export const resetBrandCache = () => { Object.keys(cache).forEach((k) => delete cache[k]); };

export const brandLogo = (brand) => {
  const url = brand?.logo_url || "/brand/logo.png";
  return url.startsWith("/api/") ? `${process.env.REACT_APP_BACKEND_URL}${url}` : url;
};

export const usePublicBase = () => {
  const { slug } = useParams();
  return slug ? `/${slug}` : "";
};

export const TRACK_LABELS = { consegna: "Consegna", apertura: "Apertura", click: "Click", bounce: "Bounce", reclamo: "Segnalazione spam", disiscrizione: "Disiscrizione" };
