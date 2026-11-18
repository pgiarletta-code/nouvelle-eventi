import "@/App.css";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider, RequireRole } from "@/context/AuthContext";
import AdminLayout from "@/components/AdminLayout";
import Login from "@/pages/Login";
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
import { Disiscrizione, Privacy } from "@/pages/PublicPages";

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/invito/:token" element={<Invito />} />
            <Route path="/invito/:token/stampa" element={<StampaInvito />} />
            <Route path="/privacy" element={<Privacy />} />
            <Route path="/disiscrizione/:token" element={<Disiscrizione />} />
            <Route path="/check-in" element={<RequireRole roles={["admin", "operatore"]}><CheckIn /></RequireRole>} />
            <Route path="/live/:id" element={<RequireRole roles={["admin"]}><LiveScreen /></RequireRole>} />
            <Route element={<RequireRole roles={["admin"]}><AdminLayout /></RequireRole>}>
              <Route path="/" element={<Dashboard />} />
              <Route path="/eventi/nuovo" element={<EventForm />} />
              <Route path="/eventi/:id" element={<EventDetail />} />
              <Route path="/eventi/:id/modifica" element={<EventForm />} />
              <Route path="/contatti" element={<Contacts />} />
              <Route path="/contatti/:id" element={<ContactDetail />} />
              <Route path="/impostazioni" element={<Impostazioni />} />
              <Route path="/utenti" element={<Utenti />} />
              <Route path="/follow-up" element={<FollowUp />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AuthProvider>
        <Toaster position="top-center" toastOptions={{ style: { borderRadius: 0, fontFamily: "Plus Jakarta Sans", border: "1px solid #EBE3D7" } }} />
      </BrowserRouter>
    </div>
  );
}

export default App;
