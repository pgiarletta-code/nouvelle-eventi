# Phase 4 – Extra (REQ-105…REQ-126) — 18/11/2026

## Implemented
- Confronto eventi (/confronto): selection or date range, counters via the same build_report as the Report tab, breakdowns by canale/sede, xlsx export; <2 events → "Seleziona almeno due eventi"
- Follow-up digest: 08:00 Europe/Rome APScheduler job + "Invia riepilogo ora"; idempotent per admin/day (digest_log); per-admin toggle + receiving email in Impostazioni; data_scadenza on follow-ups (form + inline edit, Scaduto/Oggi labels)
- DateField: single atelier-styled Italian picker (typing dd/mm/yyyy with mask, ISO accepted, react-day-picker it locale, lun first); replaced every native date/datetime input
- Public registration /iscrizione/:codice: per-event toggle, copyable link + iframe snippet, UTM fonte/campagna, required privacy, dedupe by email/phone, capacity/waitlist, closed states, IP rate limit 10/10min (ingress IP, not spoofable), invitation email sent in background, resend-link flow, embeddable (no X-Frame-Options)
- Promemoria WhatsApp tab: confirmed guests with phone and no email (or failed email reminder), wa.me with editable "whatsapp_promemoria" text, mark sent with timestamp
- Seed v4: SFI registration enabled, follow-up due today (Martina), admin digest email delivered+admin@resend.dev; VALE2026 = confirmed guest without email
- Tests: backend/tests/test_atelier_phase4.py (21 pass, 1 skip) + phases 1-3

## Backlog
- Phase 5: Studio Nouvelle CRM API + nouvellewhatsapp integration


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

## Phase 5 – Multi-tenant "Nouvelle Eventi" (2026-11-18) – REQ-127…REQ-153
- Central isolation: `tenancy.py` TenantDB wrapper injects tenant_id into every query/insert of tenant-owned collections (contacts, events, invitations, checkin_logs, clusters, followups, anomalies, settings, digest_log) from a contextvar set by auth (JWT `tid`) or public resolver (slug path/header `X-Tenant-Slug`, custom_host Host, token owner, default atelier-signore). Foreign ids → 404.
- Per-tenant unique indexes (tenant_id+codice, tenant_id+alt_code, tenant_id+cluster nome, contact dedupe per tenant); legacy global indexes dropped at startup.
- Idempotent migration `migrate_tenancy.py` at every startup: creates Atelier Signore tenant, assigns legacy docs, creates memberships from legacy user roles, logs before/after/orphans in meta (type migration_v5) → zero_loss true (155 contatti, 64 eventi, 145 inviti, 30 check-in log… all assigned).
- Memberships (role + fuori-lista + digest prefs per tenant), login → area / Scegli il cliente / Piattaforma, tenant switcher, super-admin Piattaforma (CRUD, logo, colors, reply-to, privacy, contacts, custom host, suspend/reactivate, members, counters, Entra impersonation + banner + audit log).
- Per-tenant theming (CSS vars + logo/wordmark) on admin, landing, iscrizione, live, stampa, emails (colors + reply-to); tenant-neutral default texts/privacy/ICS.
- Public URLs /<slug>/invito|iscrizione|privacy|disiscrizione, tenant-prefixed tracking /api/t/<slug>/…; legacy links redirect; suspended/unknown → "Pagina non disponibile".
- Scheduled jobs (promemoria, digest, scadenza offerte) run per active tenant.
- Preview-only seed: Atelier Demo + multi-tenant user (guarded by preview PUBLIC_APP_URL + meta seed_v5).
- Tests: tests/test_atelier_phase5.py + test_atelier_phase5_fixes.py pass (44/44).
### Backlog
- P1: tenant archive/delete; per-tenant sender domain; CRM/WhatsApp integration (Phase 5 overview).

### Phase 5 polish (2026-11-19)
- Default privacy text for non-default tenants is built from the tenant's own name/address/email (`tenant_privacy`); stale stored texts referencing Atelier Signore are dropped at startup (`fix_tenant_defaults`). WhatsApp texts, ICS and email footer are tenant-neutral.
- "Archivia cliente" / "Ripristina" in Piattaforma (stato `archiviato`, hidden from list/totals unless "Mostra archiviati"; blocks login/public pages; Atelier Signore cannot be archived). tscheck-* test tenants archived on preview.
- Platform branding: Nouvelle Eventi logo assets in frontend/public/platform (trimmed logo, horizontal, wordmark, square icons 32/64/192/512, favicon.ico). Used on login, Scegli il cliente, Piattaforma header, Pagina non disponibile; tab title "Nouvelle Eventi"; "Powered by Nouvelle Eventi" on tenant public pages and emails. Platform colours navy #1B2A5E + teal #12B886.
- 2026-11-19: Platform logo assets regenerated with TRUE transparent background (rembg isnet + hole-fill for the calendar, colour-to-alpha with white decontamination for the lettering; no white halo). Added white-text variants (`*-white.png`) used on the navy login panel. Piattaforma header has "Scarica logo PNG" dropdown. Source + rebuild script in /app/scripts/brand/.

## Phase 6 – Presentation site & typography (2026-11-19) – REQ-154…REQ-169
- Jost (self-hosted @fontsource/jost 400/500/600/700) everywhere; thin weights removed; emails use Jost, Futura, Century Gothic, Arial stack.
- /login split layout with generated bridal-runway photo, white logo, headline; mobile photo header.
- "/" presentation landing: sticky header with anchors + Accedi/Vai all'area, hero photo, 8 feature illustrations (fal.ai Recraft v3 vector, navy/teal), Come funziona (4 steps), Settori (3 photos, FLUX 1.1 Pro Ultra), Richiedi una demo form, footer with privacy. SEO meta + og:image. Images WebP in frontend/public/landing (generator: /app/scripts/brand/gen_landing_images.py).
- db.demo_requests (platform-level), IP rate limit 5/10min, super-admin email notification; Piattaforma "Richieste demo" tab with stato nuova/contattata/chiusa.
- Admin home moved to /eventi.
- 2026-11-19: Demo notifications go to the platform setting "Email notifiche richieste demo" (db.platform_settings, editable in Piattaforma → Richieste demo; fallback env DEMO_NOTIFY_EMAIL, default pgiarletta@studionouvelle.it), no longer to super-admin account emails. Each request stores notifica {to, esito, message_id|motivo}. "Invia email di prova" button (POST /api/platform/settings/test-demo-notify).
- 2026-11-19: Super-admin password is re-applied from SUPERADMIN_EMAIL/SUPERADMIN_PASSWORD at startup whenever the env secret changes (SHA-256 fingerprint in meta `superadmin_env`; never logged). Login email lookup trims spaces and is case-insensitive. Test: tests/test_superadmin_env.py.
- 2026-11-19 (b): Added GET /api/health (build ver…459 chars truncated…sted. Tests: tests/test_password_reset.py, tests/test_superadmin_env.py.
