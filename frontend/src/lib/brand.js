import { useEffect, useState } from "react";
import { api } from "@/lib/api";

let cache = null;

export function useBrand() {
  const [brand, setBrand] = useState(cache);
  useEffect(() => {
    if (cache) return;
    api.get("/public/settings").then((r) => { cache = r.data; setBrand(r.data); }).catch(() => setBrand({ logo_url: "/brand/logo.png" }));
  }, []);
  return brand;
}

export const resetBrandCache = () => { cache = null; };

export const brandLogo = (brand) => {
  const url = brand?.logo_url || "/brand/logo.png";
  return url.startsWith("/api/") ? `${process.env.REACT_APP_BACKEND_URL}${url}` : url;
};

export const TRACK_LABELS = { consegna: "Consegna", apertura: "Apertura", click: "Click", bounce: "Bounce", reclamo: "Segnalazione spam", disiscrizione: "Disiscrizione" };
