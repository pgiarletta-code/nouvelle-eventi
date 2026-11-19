# Requirements: Atelier Signore – Gestione Eventi

Source: capitolato "MODULO GESTIONE EVENTI, INVITI DIGITALI E CONTROLLO ACCESSI" (Studio Nouvelle per Atelier Signore).
App language: **Italian only** (all UI copy in Italian). Web app (FastAPI + React + Mongo), responsive (check-in used on smartphone/tablet).

## Core Value
Manage the full lifecycle of an Atelier Signore event (sfilata, open day, trunk show…) in one place: create event → choose invitees → send personal digital invitation with QR → invitee confirms on personal page → operator scans QR at the door → attendance (day/time) lands in the contact's "Eventi" history.

## Personas & Roles
- **Admin** (staff Atelier): manages contacts, events, invitations, reports. Email+password login.
- **Operatore ingresso**: logs in with email+password, only sees the check-in interface (select event, scan, search, register presence).
- **Invitato** (cliente/lead): no login; opens a personal link (token) to see invite, confirm/cancel, see QR.

## Features
| id | feature | persona | phase |
|---|---|---|---|
| F-1 | Email/password login with roles Admin and Operatore | Admin, Operatore | 1 |
| F-2 | Local contacts registry (clienti, lead, fonte, sede, consensi WhatsApp/newsletter, data nozze) + manual add/edit + Excel/CSV import | Admin | 1 |
| F-3 | Event creation with core fields (nome, codice univoco, tipologia, descrizione, sede, indirizzo, inizio, fine, max partecipanti, immagine copertina, istruzioni, contatti organizzativi, link mappa, note riservate, stato) | Admin | 1 |
| F-4 | Event statuses: in preparazione, inviti programmati, evento aperto, evento concluso, evento annullato, evento archiviato | Admin | 1 |
| F-5 | Select invitees for an event (manual pick + basic filters: tipo, sede, fonte, consensi) with recipient count and auto-exclusion of already-invited | Admin | 1 |
| F-6 | Personal invitation per contact: unique opaque token QR (no personal data in clear) + alphanumeric alternative code + personal link | Admin | 1 |
| F-7 | Send invitation by email (Emergent-managed Resend) and by WhatsApp link (wa.me prefilled, operator presses send); record send date, channel, status | Admin | 1 |
| F-8 | Personal landing page: view invite, confirm participation, number of companions, cancel, view/download QR, open map | Invitato | 1 |
| F-9 | Check-in interface (responsive): select event, camera QR scan, manual name search, alt code entry, register presence, attendee counter, immediate result (valido, già utilizzato, non valido, evento diverso, invito annullato) | Operatore | 1 |
| F-10 | Record check-in: event, date, exact time, name, operator, device, repeated attempt; visible in contact "Eventi" section | Operatore, Admin | 1 |
| F-11 | Contact "Eventi" section: events invited, send date, channel, delivery status, access date/time, no-show, operator notes | Admin | 1 |
| F-12 | Sessions (day/time slots) per event; invitee chooses/changes session; check-in detects "sessione errata" / "accesso fuori fascia" | Admin, Invitato, Operatore | 2 |
| F-13 | Advanced cluster filters (data nozze entro, lead ultimi 30/60/90gg, campagna Meta, collezione di interesse, provincia/regione, appuntamento effettuato / non fissato, acquisiti da precedente sfilata, fascia di valore) + saved clusters, duplicates detection, consent exclusion, split by sede/sessione/canale | Admin | 2 |
| F-14 | Invitation design per channel (WhatsApp text, email HTML, landing page, printable version) with logo, collection image, conditions | Admin | 2 |
| F-15 | Landing page extras: modify booking, add to calendar, request assistance, privacy notice, update some personal data | Invitato | 2 |
| F-16 | Email tracking returned to contact: consegna, apertura, click, bounce, disiscrizione (where provider allows) | Admin | 2 |
| F-22 | Automatic reminder email the day before the event to confirmed invitees | Invitato | 2 |
| F-23 | Automatic waiting list when seats are full; email notice when a seat frees up | Invitato, Admin | 2 |
| F-24 | Branding from ateliersignore.it (official logo, collection images) across app, emails, landing | All | 2 |
| F-25 | Live room screen: real-time entries, confirmed and latest arrivals | Admin | 3 |
| F-26 | Excel export per event of invitees, confirmations and attendance | Admin | 3 |
| F-27 | Comparison report across past events (attendance, no-show by channel and sede) | Admin | 4 |
| F-28 | Daily morning email to admins with today's follow-ups | Admin | 4 |
| F-29 | Atelier-styled date/time picker replacing native browser pickers | All | 4 |
| F-30 | Public event registration form (shareable link/embed) creating leads + invitations | Lead, Admin | 4 |
| F-31 | Prefilled WhatsApp reminder for confirmed guests without email | Admin | 4 |
| F-17 | Advanced access control: register unlisted guest (if authorized), anomaly reporting, notes, check-out, access point, manual authorization, "partecipante non autorizzato" | Operatore | 3 |
| F-18 | Event reports & follow-up: invited/confirmed/attended/no-show, by channel/sede; post-event commercial activities on contact | Admin | 3 |
| F-19 | Integration with Studio Nouvelle custom CRM via API (sync contacts and event data) | Admin | 4 |
| F-20 | WhatsApp automatic sending via the client's app "nouvellewhatsapp" (Studio Nouvelle; replaces SPOKI per user) with delivery/read/reply/error tracking | Admin | 4 |
| F-21 | Email via MailUp/Mailchimp/Brevo (optional alternative) | Admin | 4 |

## Phases
- **Phase 1 – MVP**: core loop end to end (login, contacts + CSV, event, invite, send email/WhatsApp link, landing confirm + QR, check-in scan, contact history). F-1…F-11. Docs: [phase1/requirement.md](phase1/requirement.md), [phase1/journeys.md](phase1/journeys.md)
- **Phase 2 – Inviti avanzati**: sessions, advanced clusters, invitation design per channel, landing extras, email tracking, reminder, waiting list, official branding. F-12…F-16, F-22, F-23, F-24. Docs: [phase2/requirement.md](phase2/requirement.md), [phase2/journeys.md](phase2/journeys.md)
- **Phase 3 – Accessi avanzati e report**: F-17, F-18, F-25, F-26. Docs: [phase3/requirement.md](phase3/requirement.md), [phase3/journeys.md](phase3/journeys.md)
- **Phase 4 – Extra**: F-27…F-31. Docs: [phase4/requirement.md](phase4/requirement.md), [phase4/journeys.md](phase4/journeys.md)
- **Phase 5 – Multi-tenant "Nouvelle Eventi"**: Studio Nouvelle super-admin, Atelier Signore as first tenant, total data separation, per-tenant branding, multi-tenant logins, path-based public URLs on nouvelleventi.it (+ optional custom host per tenant). Docs: [phase5/requirement.md](phase5/requirement.md), [phase5/journeys.md](phase5/journeys.md)
- **Phase 6 – Font Jost, Login home, Landing di presentazione**. Docs: [phase6/requirement.md](phase6/requirement.md), [phase6/journeys.md](phase6/journeys.md)
- **Phase 7 – Integrazioni esterne**: CRM API, nouvellewhatsapp, other email providers. F-19…F-21 (need docs/keys from the client), per tenant.

## UI/UX Rules
- Elegant bridal-atelier aesthetic (ivory/white, black typography, gold accent), clean and luxurious, not generic.
- All copy in Italian. Dates in Europe/Rome, format dd/mm/yyyy HH:mm.
- Check-in screen: mobile-first, huge clear result banner (green = valido, red = errore, amber = già utilizzato), works one-handed.
- Landing page: mobile-first, branded, no login.

## Integrations
| need | choice |
|---|---|
| Email sending | Emergent-managed Resend (no user key) |
| WhatsApp | Phase 1: wa.me link with prefilled message (manual send). Phase 4: SPOKI API (client key + Meta-approved template) |
| CRM | Phase 1: local contacts + CSV/Excel import. Phase 4: Studio Nouvelle custom CRM API (docs pending) |
| Images (cover) | Emergent Object Storage |
| Auth | JWT email+password, roles admin/operatore |
| QR | generated server/client side from opaque random token |

## Edge Cases
- QR contains only an opaque random token; scanning a token of another event → "Evento diverso"; second scan → "Invito già utilizzato" with first access time, and the attempt is logged.
- Cancelled invite scanned → "Invito annullato".
- Event at max partecipanti: confirmations beyond the limit are refused with a clear message.
- Contact without email cannot be sent by email; without phone cannot get WhatsApp link.
- CSV import with duplicate email/phone → skipped and reported.
- Event annullato/concluso: landing page shows status, no confirm.

## Seed Data
- 1 admin, 1 operatore (credentials in /app/memory/test_credentials.md).
- ~12 demo contacts (mix clienti/lead, sedi, fonti, consents), Italian names.
- 1 demo event "Sfilata Collezione Sposa 2027" with a few invitations in different states (inviato, confermato, annullato, entrato).
