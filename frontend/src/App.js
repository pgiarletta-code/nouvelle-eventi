import "@/App.css";
import { useEffect } from "react";
import { BrowserRouter, Navigate, Outlet, Route, Routes, useParams } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider, RequireAuth, RequireRole } from "@/context/AuthContext";
import AdminLayout from "@/components/AdminLayout";
import Login from "@/pages/Login";
import Landing from "@/pages/Landing";
import ResetPassword from "@/pages/ResetPassword";
import Dashboard from "@/pages/Dashboard";
import EventForm from "@/pages/EventForm";
import EventDetail from "@/pages/EventDetail";
import Contacts from "@/pages/Contacts";
import ContactDetail from "@/pages/ContactDetail";
import CheckIn from "@/pages/CheckIn";
import Invito from "@/pages/Invito";
import StampaInvito from "@/pages/StampaInvito";
import Impostazioni from "@/pages/Impostazioni";
import Utenti from "@/pages/Utenti";
import FollowUp from "@/pages/FollowUp";
import LiveScreen from "@/pages/LiveScreen";
import Confronto from "@/pages/Confronto";
import Iscrizione from "@/pages/Iscrizione";
import SceltaCliente from "@/pages/SceltaCliente";
import Piattaforma from "@/pages/Piattaforma";
import { Disiscrizione, Privacy } from "@/pages/PublicPages";
import { LegacyRedirect } from "@/components/LegacyRedirect";
import { setPublicSlug } from "@/lib/api";
import { useBrand } from "@/lib/brand";
import { PaginaNonDisponibile } from "@/components/LegacyRedirect";

function TenantTitle({ name }) {
  useEffect(() => { if (name) document.title = name; }, [name]);
  return null;
}

function TenantPublic() {
  const { slug } = useParams();
  setPublicSlug(slug);
  const brand = useBrand();
  if (!brand) return <div className="min-h-screen grid place-items-center eyebrow">Caricamento…</div>;
  if (brand.unavailable) return <PaginaNonDisponibile />;
  return <><TenantTitle name={brand.nome} /><Outlet key={slug} /></>;
}

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/login" element={<Login />} />
            <Route path="/reset-password/:token" element={<ResetPassword />} />
            <Route path="/scegli-cliente" element={<RequireAuth><SceltaCliente /></RequireAuth>} />
            <Route path="/piattaforma" element={<RequireAuth superadmin><Piattaforma /></RequireAuth>} />
            <Route path="/:slug" element={<TenantPublic />}>
              <Route path="invito/:token" element={<Invito />} />
              <Route path="invito/:token/stampa" element={<StampaInvito />} />
              <Route path="iscrizione/:codice" element={<Iscrizione />} />
              <Route path="privacy" element={<Privacy />} />
              <Route path="disiscrizione/:token" element={<Disiscrizione />} />
            </Route>
            <Route path="/invito/:token" element={<LegacyRedirect path="invito/:token" />} />
            <Route path="/invito/:token/stampa" element={<LegacyRedirect path="invito/:token/stampa" />} />
            <Route path="/iscrizione/:codice" element={<LegacyRedirect path="iscrizione/:codice" />} />
            <Route path="/privacy" element={<LegacyRedirect path="privacy" />} />
            <Route path="/disiscrizione/:token" element={<LegacyRedirect path="disiscrizione/:token" />} />
            <Route path="/check-in" element={<RequireRole roles={["admin", "operatore"]}><CheckIn /></RequireRole>} />
            <Route path="/live/:id" element={<RequireRole roles={["admin"]}><LiveScreen /></RequireRole>} />
            <Route element={<RequireRole roles={["admin"]}><AdminLayout /></RequireRole>}>
              <Route path="/eventi" element={<Dashboard />} />
              <Route path="/eventi/nuovo" element={<EventForm />} />
              <Route path="/eventi/:id" element={<EventDetail />} />
              <Route path="/eventi/:id/modifica" element={<EventForm />} />
              <Route path="/contatti" element={<Contacts />} />
              <Route path="/contatti/:id" element={<ContactDetail />} />
              <Route path="/impostazioni" element={<Impostazioni />} />
              <Route path="/utenti" element={<Utenti />} />
              <Route path="/follow-up" element={<FollowUp />} />
              <Route path="/confronto" element={<Confronto />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AuthProvider>
        <Toaster position="top-center" toastOptions={{ style: { borderRadius: 0, fontFamily: "Jost, Futura, sans-serif", border: "1px solid #EBE3D7" } }} />
      </BrowserRouter>
    </div>
  );
}

export default App;
