# Phase 5 – Multi-tenant (phase-5)

Goal: turn the app into a multi-tenant platform "Nouvelle Eventi" owned by Studio Nouvelle (super-admin). Atelier Signore becomes the first tenant ("canale"); all its existing data moves under it unchanged. Each tenant has fully separated data and its own branding. All earlier journeys (JRN-1…90) stay valid inside the Atelier Signore tenant, except URL changes listed in superseded entries of journeys.md. UI in Italian.

Context decisions (user-confirmed):
- Super-admin = Studio Nouvelle; can create tenants, users, and enter any tenant's data for support; sees a cross-tenant summary.
- Total data separation per tenant: contacts, events, invitations, sessions, clusters, follow-ups, users' roles, settings, texts, reports, exports, anomalies, digest.
- Branding per tenant: logo, colors (primary, accent), email sender display name, privacy text, contact info.
- One login can belong to several tenants with a role per tenant (admin/operatore); after login the user picks the tenant.
- Public URLs: production domain nouvelleventi.it. Wildcard subdomains are not supported by the hosting (one custom domain per deployment), so public URLs are path-based: https://nouvelleventi.it/<tenant-slug>/invito/<token>, /<tenant-slug>/iscrizione/<codice>. The system also supports an optional per-tenant custom host (e.g. ateliersignore.nouvelleventi.it) mapped to the tenant, used automatically if that host reaches the app (future-proof).
- Base public URL for links in emails/QR comes from a configurable setting (PUBLIC_APP_URL), set to https://nouvelleventi.it for production; preview keeps preview URL.

## Functional requirements
Tenancy model
- REQ-127 [always] Every tenant-owned record shall carry a tenant_id, and every admin/operator API shall filter by the active tenant.
- REQ-128 [unwanted] If a user requests a record of a tenant they are not a member of, then the system shall respond 404 (no data leakage).
- REQ-129 [event] When the migration runs, the system shall create tenant "Atelier Signore" (slug atelier-signore) and assign all existing data, users and settings to it.
- REQ-130 [always] Event codes, alternative codes and contact dedupe (email/phone) shall be unique per tenant, not globally (interpreted).

Login & tenant selection
- REQ-131 [event] When a user who belongs to more than one tenant logs in, the system shall show "Scegli il cliente" with the tenant logos and names.
- REQ-132 [event] When a user belongs to exactly one tenant, the system shall open that tenant directly.
- REQ-133 [event] When the user switches tenant from the header menu, the system shall reload the area for the chosen tenant and role.
- REQ-134 [always] The user's role (admin or operatore) and the "fuori lista" permission shall be per tenant.
- REQ-135 [unwanted] If a user is not active in any tenant, then the system shall show "Nessun cliente associato al tuo account".

Super-admin (Studio Nouvelle)
- REQ-136 [always] A super-admin role shall exist; super-admins see a "Piattaforma" area.
- REQ-137 [event] When the super-admin creates a tenant (nome, slug, logo, colori, mittente, privacy, contatti, dominio personalizzato opzionale), the system shall create it with empty data.
- REQ-138 [unwanted] If the slug is already used or not URL-safe, then the system shall show "Slug non valido o già in uso".
- REQ-139 [event] When the super-admin suspends a tenant, the system shall block its users' logins with "Cliente sospeso" and its public pages with "Pagina non disponibile".
- REQ-140 [event] When the super-admin adds a user to a tenant with a role (new or existing email), the system shall grant that membership.
- REQ-141 [event] When the super-admin clicks "Entra" on a tenant, the system shall open that tenant's admin area with a visible banner "Stai operando come Studio Nouvelle su <tenant>".
- REQ-142 [always] Actions performed by the super-admin inside a tenant shall be logged with the super-admin's name.
- REQ-143 [always] The "Piattaforma" dashboard shall show per tenant: eventi (totali/attivi), contatti, inviti, email inviate (ultimi 30 giorni), ingressi registrati, utenti, stato.
- REQ-144 [unwanted] If a tenant admin calls super-admin APIs, then the system shall respond 403.

Branding per tenant
- REQ-145 [always] Admin area, landing pages, public registration, live screen, printable invite and emails shall use the active tenant's logo and colors.
- REQ-146 [always] Emails shall use the tenant's sender display name, reply-to and privacy link (sender address domain stays the platform default) (interpreted).
- REQ-147 [event] When a tenant admin edits branding in Impostazioni, the system shall apply it to that tenant only.

Public URLs
- REQ-148 [always] Personal links and QR codes shall use <PUBLIC_APP_URL>/<tenant-slug>/invito/<token>; registration /<tenant-slug>/iscrizione/<codice>; unsubscribe and tracking links also tenant-prefixed.
- REQ-149 [event] When an old link without tenant slug (/invito/<token>, /iscrizione/<codice>) is opened, the system shall redirect to the Atelier Signore tenant URL (backward compatible).
- REQ-150 [unwanted] If a token is opened under the wrong tenant slug, then the system shall show "Invito non trovato".
- REQ-151 [optional] Where a tenant has a custom host configured and a request arrives on that host, the system shall resolve the tenant from the host without slug in the path.
- REQ-152 [always] Check-in shall only validate invitations of the active tenant; a QR from another tenant shows red "Invito non valido".

Scheduled jobs
- REQ-153 [always] Reminders, waiting-list expiry and follow-up digests shall run per tenant with that tenant's branding and settings.

## Quality requirements
Q-23 Tag: Tenant.Isolation  Scale: cross-tenant records readable/writable via API by tenant users  Meter: scripted probes across every list/detail/export endpoint with 2 tenants  Must: 0  Plan: 0
Q-24 Tag: Migration.Integrity  Scale: Atelier Signore records lost or changed by migration  Meter: counts before/after per collection  Must: 0  Plan: 0
Q-25 Tag: Links.Backcompat  Scale: previously sent personal links that stop working  Meter: open seeded old-format links  Must: 0  Plan: 0
Q-26 Tag: Brand.Isolation  Scale: emails/pages showing another tenant's logo/colors  Meter: 2 tenants, inspect  Must: 0  Plan: 0
