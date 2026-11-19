import { createContext, useContext, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { api, TENANT_KEY, TOKEN_KEY } from "@/lib/api";
import { resetBrandCache } from "@/lib/brand";

const AuthCtx = createContext(null);

const remember = (u) => {
  if (u?.tenant) localStorage.setItem(TENANT_KEY, u.tenant.slug);
  else localStorage.removeItem(TENANT_KEY);
  return u;
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);

  const loadMe = async () => {
    const { data } = await api.get("/auth/me");
    resetBrandCache();
    setUser(remember(data));
    return data;
  };

  useEffect(() => {
    if (!localStorage.getItem(TOKEN_KEY)) return setUser(false);
    loadMe().catch(() => {
      localStorage.removeItem(TOKEN_KEY);
      setUser(false);
    });
  }, []);

  const login = async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    localStorage.setItem(TOKEN_KEY, data.token);
    return loadMe();
  };

  const selectTenant = async (tenantId) => {
    const { data } = await api.post("/auth/select-tenant", { tenant_id: tenantId });
    localStorage.setItem(TOKEN_KEY, data.token);
    return loadMe();
  };

  const exitTenant = async () => {
    const { data } = await api.post("/auth/exit-tenant");
    localStorage.setItem(TOKEN_KEY, data.token);
    return loadMe();
  };

  const logout = () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(TENANT_KEY);
    setUser(false);
  };

  return <AuthCtx.Provider value={{ user, login, logout, selectTenant, exitTenant }}>{children}</AuthCtx.Provider>;
}

export const useAuth = () => useContext(AuthCtx);

export const homeFor = (u) => {
  if (!u?.tenant) return u?.is_superadmin ? "/piattaforma" : "/scegli-cliente";
  return u.role === "admin" ? "/eventi" : "/check-in";
};

const Loading = () => <div className="min-h-screen grid place-items-center eyebrow" data-testid="auth-loading">Caricamento…</div>;

export function RequireRole({ roles, children }) {
  const { user } = useAuth();
  if (user === null) return <Loading />;
  if (!user) return <Navigate to="/login" replace />;
  if (!user.tenant) return <Navigate to={homeFor(user)} replace />;
  if (!roles.includes(user.role)) return <Navigate to="/check-in" replace />;
  return children;
}

export function RequireAuth({ superadmin, children }) {
  const { user } = useAuth();
  if (user === null) return <Loading />;
  if (!user) return <Navigate to="/login" replace />;
  if (superadmin && !user.is_superadmin) return <Navigate to={homeFor(user)} replace />;
  return children;
}
