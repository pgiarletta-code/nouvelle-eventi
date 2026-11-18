# Phase 3 – Accessi avanzati e report (REQ-79…REQ-104) — 18/11/2026

## Implemented
- Utenti page (admin): create operators/admins, flag "può registrare ospiti fuori lista", activate/deactivate, reset password; enforced on backend (403 / "Utente disattivato")
- Access points per event + check-out toggle (tab Accessi); check-in stores access point; modes Ingresso / Check-out
- Access history per invitation (accessi[]): primo accesso, accesso ripetuto (re-entry after exit), fuori fascia, autorizzato manualmente, fuori lista, check-out time; shown as tags in contact Eventi
- Unlisted guest registration (match by email/phone or create contact fonte manuale), check-in notes, anomalies (QR illeggibile, persona diversa, comportamento, altro) listed on event page
- Blocca/Sblocca accesso → scan shows red "Partecipante non autorizzato"
- Live screen /live/:id (full-screen, polling 4s, Entrati/Confermati/Presenti in sala, per session, last 10 arrivals as "Nome C.", no contact data)
- Report tab (counters + breakdown sede/sessione/canale/fonte), "Crea follow-up" from segment, follow-ups on contacts, Follow-up list page with filters and "Segna come fatto"
- Excel export (openpyxl) sheets Invitati, Presenze, Riepilogo — admin only
- Seed v3: SFI access points + checkout, Chiara multi-access history, fuori lista Alessia, blocked BLOC2027, anomaly, 2 follow-ups, operator accoglienza@ (authorized)
- Tests: backend/tests/test_atelier_phase3.py (16 pass), phase1+2 44 pass

## Backlog
- P2: shadcn calendar instead of native date inputs; Phase 4 integrations (CRM API, nouvellewhatsapp, alt. email providers)


# Phase 2 – Atelier Signore Gestione Eventi (REQ-44…REQ-78) — 18/11/2026

## Implemented
- Branding from ateliersignore.it (official logo SVG/PNG, atelier/collection images in /frontend/public/brand), atelier contact defaults
- Impostazioni: logo upload (object storage), privacy text, default sender name
- Event tabs: Invitati, Sessioni, Lista d'attesa, Testi; invite wizard; invitation detail dialog
- Sessions with capacity, atomic capacity enforcement, waiting list (FIFO), 24h offer (capped at session start), admin "simula scadenza" hook, APScheduler expiry job
- Reminders: daily 09:00 Europe/Rome + manual "Invia promemoria ora", idempotent per invitation; blocked for cancelled/archived events
- Email tracking: own open pixel + click redirect (real); Resend delivered/bounced/complained only via Svix-signed webhook /api/webhooks/email when RESEND_WEBHOOK_SECRET is set, otherwise "Non disponibile"
- Unsubscribe link -> consenso newsletter false (logged in contact history)
- Extended contact fields/import columns, audience filters, session-aware check-in ("Sessione errata" + "Autorizza comunque"), printable A5 invitation
- Email retry on 429/5xx (3 attempts); preview emails have no tracking
- Tests: backend/tests/test_atelier_phase2.py (14 pass) + Phase 1 suite

## Backlog
- P1: configure Resend webhook secret for delivery/bounce statistics
- P2: custom date picker instead of native inputs; Phase 3 scope


# PRD – Atelier Signore · Gestione Eventi

## Original problem statement
Build Phase 1 (MVP) of "Atelier Signore – Gestione Eventi" (FastAPI + React + MongoDB), scope F-1…F-11 from /app/memory/product/overview.md, phase1/requirement.md, phase1/journeys.md. Italian UI with verbatim strings, Europe/Rome dates dd/mm/yyyy HH:mm, JWT roles admin/operatore, local contacts (external_crm_id for Phase 4 CRM), CSV/XLSX import with dedupe, cover on Emergent Object Storage, opaque token + alt code invitations, QR = personal URL only, email via Emergent Resend, WhatsApp wa.me link (channel abstraction for Phase 4 nouvellewhatsapp), mobile-first atomic check-in, contact "Eventi" history, bridal atelier design, seed data, OpenAPI at /api/openapi.json.

## Architecture
- Backend /app/backend: server.py (app, indexes, startup seed), core.py (db, JWT auth, BaseDocument, helpers), models.py, routes_auth / routes_contacts / routes_events / routes_invitations / routes_public / routes_checkin, channels.py (EmailChannel, WhatsAppLinkChannel – CHANNELS registry), emailer.py (Emergent Resend proxy + guardrail gate), storage.py (Emergent Object Storage), seed.py.
- Frontend /app/frontend/src: pages Login, Dashboard, EventForm, EventDetail, Contacts, ContactDetail, CheckIn, InvitationLanding; components event/*, contacts/*, checkin/* (html5-qrcode), DateTimeField (shadcn Calendar, it locale).
- Mongo collections: users, login_attempts, contacts, events, invitations, checkin_logs, files, meta.

## Personas
Admin (staff atelier), Operatore ingresso (check-in only), Invitato (public landing, no login).

## Implemented (2026-11-18)
- F-1 JWT login, roles, operatore redirect to /check-in, admin APIs 403 for operatore, brute-force lockout.
- F-2 Contacts CRUD, search/filters, CSV + XLSX import with email/phone dedupe ("Importati X contatti, Y duplicati saltati").
- F-3/F-4 Event guided form, auto code (editable), validation field errors, 6 stati, cover upload to object storage, counters.
- F-5/F-6 Invitee selection with filters + recipient count, "N già invitati esclusi", token_urlsafe + 7-char alt code (unique indexes).
- F-7 Branded Italian HTML email (cover, info, button, QR PNG, alt code), errore with reason; wa.me prefilled link + recording.
- F-8 Landing: confirm 0-5 companions, capacity "Posti esauriti", cancel, QR + Scarica QR, map, closed-event handling, "Invito non trovato".
- F-9/F-10 Check-in: event select, camera QR, alt code, name search "Registra ingresso", full-width colored banners, counter, atomic conditional update, logs (operator, UA, timestamp, method), repeated attempts counted.
- F-11 Contact "Eventi" section incl. "Mancata partecipazione" and editable note operatore.
- Testing: iteration_1 – backend 31/31, frontend all flows passed; minor issues fixed afterwards.

## Backlog
- P1: Phase 2 – sessions, advanced clusters, invitation design per channel, landing extras, email tracking (F-12…F-16).
- P2: Phase 3 – advanced access control, reports (F-17, F-18).
- P2: Phase 4 – Studio Nouvelle CRM API, nouvellewhatsapp API channel, other email providers (F-19…F-21).
- Tech: aggregate counters (N+1), distributed lock for capacity if multi-worker, configurable PUBLIC_APP_URL per environment on deploy.
