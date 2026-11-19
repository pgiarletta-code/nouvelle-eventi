# Phase 6 Journeys (earlier journeys remain valid; login URL is /login)

- JRN-109 steps: open admin dashboard, event page, check-in, live screen, invitee landing, iscrizione, Piattaforma. expected: all text in Jost; no computed font-weight < 400.
- JRN-110 steps: open an invitation email HTML. expected: font-family starts with Jost with Futura/Century Gothic fallback.
- JRN-111 steps: open "/" not logged in. expected: landing with header anchors, hero image, headline, "Richiedi una demo" and "Accedi" buttons.
- JRN-112 steps: click anchors Funzionalità, Come funziona, Settori. expected: smooth scroll to sections with illustrations, 4 steps, 3 sector cards.
- JRN-113 steps: click "Accedi". expected: /login with emotional photo, logo and form; "Scopri Nouvelle Eventi" goes back to "/".
- JRN-114 steps: log in as admin@ateliersignore.it, multi@studionouvelle.it, superadmin; wrong password. expected: same flows as before (area / Scegli il cliente / Piattaforma / "Credenziali non valide").
- JRN-115 steps: logged-in user opens "/". expected: landing shows "Vai all'area" instead of "Accedi".
- JRN-116 steps: submit demo form valid. expected: "Grazie! Ti contatteremo a breve"; request listed in Piattaforma "Richieste demo" as nuova; notification email sent to super-admin.
- JRN-117 steps: submit without azienda/consenso or with bad email. expected: field errors, nothing stored.
- JRN-118 steps: 6 demo submissions from same IP in 10 min. expected: 6th "Troppi tentativi, riprova più tardi".
- JRN-119 steps: super-admin changes a request to "contattata". expected: persists after reload.
- JRN-120 steps: open / and /login at 390px. expected: no horizontal overflow, images adapt, inputs ≥16px.
- JRN-121 steps: open /atelier-signore/invito/<token>, /invito/<token>, /atelier-signore/iscrizione/SFI-2027-01. expected: unchanged behavior.
- JRN-122 steps: view page source of "/". expected: SEO title, meta description, og:image present.
