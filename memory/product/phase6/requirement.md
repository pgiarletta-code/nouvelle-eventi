# Phase 6 – Font, Login Home, Landing di presentazione (phase-6)

Goal: thicker, more readable typography everywhere (Jost, a free Futura-like geometric font), an emotional login home, and a public marketing landing page for Nouvelle Eventi at the domain root. All earlier journeys stay valid. UI in Italian. Production is live at https://nouvelleventi.it, so the user must Republish after this phase.

User decisions:
- Font: Jost (Futura alternative) EVERYWHERE — platform, tenant areas (incl. Atelier Signore), invitee pages, emails (with web-safe fallback). Body weight ≥ 400, headings 500-600; no thin weights (<400) anywhere.
- Routing: "/" = public presentation landing with "Accedi" button → "/login" (login home). Logged-in users visiting "/" still see the landing with "Vai all'area" instead of "Accedi" (interpreted).
- Landing content: funzionalità, come funziona, settori (atelier sposa, moda, eventi), "Richiedi una demo" form.
- Images: mix — realistic photos for the login (bridal runway, elegant guests at entrance, QR on phone) and modern clean illustrations in logo navy #1B2A5E / teal #12B886 for features; landing hero may use a photo.

## Functional requirements
Typography
- REQ-154 [always] All text in the app (admin, platform, check-in, live, invitee landing, iscrizione, stampa, privacy) shall use Jost with weights 400-700; no font weight below 400.
- REQ-155 [always] Emails shall declare Jost with fallback "Futura, 'Century Gothic', Arial, sans-serif".
- REQ-156 [always] Contrast and size shall stay readable: body ≥ 15px desktop, ≥ 16px inputs on mobile (no iOS zoom) (interpreted).

Login home (/login)
- REQ-157 [always] The login page shall show a large emotional photo (split layout on desktop, image on top/background on mobile) with the Nouvelle Eventi logo, a short headline and the login form.
- REQ-158 [always] The login flow (credentials, "Scegli il cliente", errors "Credenziali non valide", "Cliente sospeso") shall work exactly as before.
- REQ-159 [always] The login page shall have a link "Scopri Nouvelle Eventi" back to "/".

Presentation landing (/)
- REQ-160 [always] The landing shall have: header (logo, anchors Funzionalità, Come funziona, Settori, Richiedi una demo, button "Accedi"); hero with emotional image, headline, subheadline, CTA "Richiedi una demo" and "Accedi".
- REQ-161 [always] "Funzionalità" shall present with illustrations: inviti digitali con QR, invio email e WhatsApp, pagina personale invitato e conferme, sessioni e lista d'attesa, controllo accessi e check-in, schermo live, report e follow-up, multi-brand.
- REQ-162 [always] "Come funziona" shall show 4 steps: crea l'evento → invita → gli ospiti confermano → check-in con QR e report.
- REQ-163 [always] "Settori" shall show cards for Atelier sposa, Moda e showroom, Eventi e hospitality with photo/illustration.
- REQ-164 [event] When a visitor submits "Richiedi una demo" (nome, cognome, azienda, email, telefono, settore, messaggio, consenso privacy), the system shall store the request, show "Grazie! Ti contatteremo a breve" and email the super-admin(s) a notification.
- REQ-165 [unwanted] If required fields (nome, email, azienda, consenso privacy) are missing or email invalid, then the system shall show field errors and not submit.
- REQ-166 [unwanted] If the same IP submits more than 5 demo requests in 10 minutes, then the system shall reject with "Troppi tentativi, riprova più tardi".
- REQ-167 [always] The Piattaforma area shall have a "Richieste demo" list (data, nome, azienda, email, telefono, settore, messaggio, stato nuova/contattata/chiusa) editable by super-admin.
- REQ-168 [always] The landing shall have a footer with Studio Nouvelle contacts, privacy link and © year; SEO title "Nouvelle Eventi – Inviti digitali, QR e controllo accessi per eventi", meta description and Open Graph image.
- REQ-169 [always] Tenant public URLs (/<slug>/invito/..., /<slug>/iscrizione/..., old redirects) shall keep working unchanged.

## Quality requirements
Q-27 Tag: Font.Weight  Scale: rendered elements with computed font-weight < 400  Meter: browser script on key pages  Must: 0  Plan: 0
Q-28 Tag: Landing.Speed  Scale: LCP seconds on 4G mobile  Meter: Lighthouse-like  Must: 4  Plan: 2.5 (images compressed WebP)
Q-29 Tag: Landing.Mobile  Scale: horizontal overflow at 390px on / and /login  Meter: browser  Must: 0  Plan: 0
Q-30 Tag: Images.Look  Scale: images emotional, on-brand, not generic/stretched  Meter: human  Must: yes  Plan: yes
