# Phase 4 – Extra (phase-4)

Goal: five additions requested after Phase 3: event comparison, daily follow-up email, atelier-styled date picker, public registration form, WhatsApp reminder for guests without email. All earlier journeys (JRN-1…72) stay valid. See ../overview.md F-27…F-31. UI in Italian.

## Functional requirements
Event comparison (F-27)
- REQ-105 [event] When the admin opens "Confronto eventi" and selects 2 or more events (or a date range), the system shall show a side-by-side table with invitati, confermati, entrati, mancata partecipazione, tasso partecipazione per event.
- REQ-106 [always] The comparison shall include breakdowns per canale and per sede for each selected event, with Italian number format.
- REQ-107 [unwanted] If fewer than 2 events are selected, then the system shall show "Seleziona almeno due eventi".
- REQ-108 [event] When the admin clicks "Esporta Excel" in the comparison, the system shall download an .xlsx of the table.

Daily follow-up email (F-28)
- REQ-109 [event] When it is 08:00 Europe/Rome, the system shall email every active admin the list of follow-ups due today or overdue and "da contattare" (contatto, tipo, evento, data, nota) with a link to the Follow-up page.
- REQ-110 [unwanted] If an admin has no due follow-ups, then the system shall not send the email.
- REQ-111 [unwanted] If the digest was already sent today, then the system shall not send it again.
- REQ-112 [always] Each admin can turn the digest on/off in Impostazioni, and there shall be "Invia riepilogo ora".
- REQ-113 [always] Follow-up activities shall have a due date (data scadenza) editable in the follow-up form (interpreted).

Date picker (F-29)
- REQ-114 [always] Every date and date-time field in the app (contacts, events, sessions, follow-up, filters, landing data nozze) shall use an atelier-styled calendar picker in Italian (lunedì first, Italian month names) instead of the browser's native picker.
- REQ-115 [always] The picker shall allow typing dd/mm/yyyy and work on mobile at 390px.

Public registration form (F-30)
- REQ-116 [optional] Where the admin enables "Iscrizione pubblica" on an event, the system shall provide a public URL /iscrizione/<codice-evento> and an embeddable iframe snippet to copy.
- REQ-117 [always] The form shall ask nome, cognome, email, telefono, data nozze (optional), sede preferita, session (if any), accompagnatori, consenso privacy (required), consenso WhatsApp, consenso newsletter, with UTM/fonte capture from the URL (e.g. ?fonte=meta&campagna=xxx).
- REQ-118 [event] When a visitor submits a valid form, the system shall create or match the contact (by email/phone) as lead with the given fonte/campagna, create a confirmed invitation, show the personal page with QR, and send the invitation email.
- REQ-119 [unwanted] If the privacy consent is missing, then the system shall show "Devi accettare l'informativa privacy".
- REQ-120 [unwanted] If the email/phone is already registered for that event, then the system shall show "Sei già iscritto a questo evento" and offer to resend the personal link.
- REQ-121 [unwanted] If the event or session is full, then the system shall offer the waiting list.
- REQ-122 [unwanted] If registration is disabled or the event is concluso/annullato/archiviato, then the system shall show "Iscrizioni chiuse".
- REQ-123 [unwanted] If the same IP submits more than 10 forms in 10 minutes, then the system shall reject with "Troppi tentativi, riprova più tardi" (interpreted).

WhatsApp reminder (F-31)
- REQ-124 [always] The event page shall have a "Promemoria WhatsApp" list of confirmed invitees without email (or with failed reminder email) who have a phone.
- REQ-125 [event] When the admin clicks the WhatsApp button for one of them, the system shall open wa.me with a prefilled Italian reminder (event, date, session, personal link) and mark "promemoria WhatsApp inviato" with timestamp.
- REQ-126 [always] The reminder WhatsApp text shall be editable in the event "Invito" tab with the same placeholders.

## Quality requirements
Q-18 Tag: Form.Spam  Scale: forms accepted from 1 IP in 10 min  Meter: scripted  Must: 10  Plan: 10
Q-19 Tag: Form.Speed  Scale: seconds from submit to personal page  Meter: browser 3 trials  Must: 4  Plan: 2
Q-20 Tag: Digest.Duplicates  Scale: digest emails per admin per day  Meter: trigger twice  Must: 1  Plan: 1
Q-21 Tag: Picker.Mobile  Scale: horizontal overflow at 390px with picker open  Meter: browser  Must: 0  Plan: 0
Q-22 Tag: Comparison.Correctness  Scale: mismatches vs each event's Report  Meter: seeded events  Must: 0  Plan: 0
