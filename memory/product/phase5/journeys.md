# Phase 5 Journeys (JRN-1…90 remain valid within tenant Atelier Signore; public URLs gain the tenant slug — see JRN-101)

- JRN-91 steps: after migration, log in as admin@ateliersignore.it. expected: opens Atelier Signore directly (single tenant); all previous contacts, events, invitations, follow-ups present with same counts.
- JRN-92 steps: log in as super-admin, open "Piattaforma". expected: list of tenants with counters (eventi, contatti, inviti, email 30gg, ingressi, utenti, stato).
- JRN-93 steps: super-admin creates tenant "Atelier Demo" slug atelier-demo with different logo and colors; tries slug "atelier-signore" again. expected: tenant created empty; duplicate shows "Slug non valido o già in uso".
- JRN-94 steps: super-admin adds an existing user (admin@ateliersignore.it) as operatore to Atelier Demo. expected: at next login the user sees "Scegli il cliente" with both tenants; in Atelier Demo they only see check-in.
- JRN-95 steps: user switches tenant from header. expected: area reloads with other tenant's data and branding.
- JRN-96 steps: Atelier Demo admin lists contacts/events/follow-ups/exports and requests a known Atelier Signore contact id and event id via API. expected: sees only own data; foreign ids return 404.
- JRN-97 steps: create contact with same email in both tenants; create events with same code in both. expected: both allowed (uniqueness per tenant).
- JRN-98 steps: super-admin clicks "Entra" on Atelier Signore and edits a contact note. expected: banner "Stai operando come Studio Nouvelle su Atelier Signore"; change logged with super-admin name.
- JRN-99 steps: tenant admin calls a super-admin API. expected: 403.
- JRN-100 steps: super-admin suspends Atelier Demo. expected: its users get "Cliente sospeso" (users with other tenants can still use those); its public pages show "Pagina non disponibile". Reactivate restores.
- JRN-101 steps: send an invitation email in Atelier Signore; open its link and decode QR. expected: URL is <PUBLIC_APP_URL>/atelier-signore/invito/<token>; page branded Atelier Signore. superseded: none (old links handled by JRN-102).
- JRN-102 steps: open an old-format /invito/<token> and /iscrizione/SFI-2027-01. expected: redirect to /atelier-signore/... and works.
- JRN-103 steps: open an Atelier Signore token under /atelier-demo/invito/<token>. expected: "Invito non trovato".
- JRN-104 steps: operator in Atelier Demo scans/enters an Atelier Signore alt code. expected: red "Invito non valido".
- JRN-105 steps: Atelier Demo sends an invitation email and opens its landing, registration form, live screen and printable invite. expected: Atelier Demo logo, colors, sender name, privacy everywhere; no Atelier Signore branding.
- JRN-106 steps: trigger "Invia promemoria ora" and "Invia riepilogo ora" in Atelier Demo. expected: only Atelier Demo invitees/follow-ups included, Atelier Demo branding.
- JRN-107 steps: user with no active membership logs in. expected: "Nessun cliente associato al tuo account".
- JRN-108 steps: request with Host matching a tenant's configured custom host (simulate header) to /iscrizione/<codice>. expected: resolved to that tenant without slug.
