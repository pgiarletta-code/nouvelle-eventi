# Phase 4 Journeys (JRN-1…72 remain valid)

- JRN-73 steps: open "Confronto eventi", select the two seeded events. expected: side-by-side counters equal to each event's Report; canale and sede breakdowns; Italian number format.
- JRN-74 steps: select only one event. expected: "Seleziona almeno due eventi".
- JRN-75 steps: export comparison. expected: .xlsx downloads with the same numbers.
- JRN-76 steps: create a follow-up due today, click "Invia riepilogo ora" twice. expected: one digest email per admin listing it; second click sends nothing.
- JRN-77 steps: admin with no due follow-ups / digest disabled. expected: no email sent.
- JRN-78 steps: open event, contact, session and follow-up forms; pick dates. expected: atelier-styled Italian calendar (no native picker), typing dd/mm/yyyy works, saved values correct.
- JRN-79 steps: open picker at 390px. expected: no horizontal overflow, usable.
- JRN-80 steps: enable "Iscrizione pubblica", copy link and iframe snippet. expected: /iscrizione/<codice> opens branded form.
- JRN-81 steps: open /iscrizione/<codice>?fonte=meta&campagna=sposa27, submit valid form. expected: personal page with QR; contact created as lead with fonte Meta and campagna sposa27; invitation confermato; email sent.
- JRN-82 steps: submit without privacy consent. expected: "Devi accettare l'informativa privacy".
- JRN-83 steps: submit again with same email. expected: "Sei già iscritto a questo evento" + resend link option.
- JRN-84 steps: submit with email of existing contact. expected: matched to existing contact, no duplicate.
- JRN-85 steps: full event. expected: waiting list offered.
- JRN-86 steps: disabled registration or concluso event. expected: "Iscrizioni chiuse".
- JRN-87 steps: 11 submissions from same IP in 10 min. expected: 11th rejected "Troppi tentativi, riprova più tardi".
- JRN-88 steps: open "Promemoria WhatsApp" on event. expected: lists confirmed guests without email who have a phone.
- JRN-89 steps: click WhatsApp on one. expected: wa.me link with phone and prefilled reminder (event, date, session, link); marked "promemoria WhatsApp inviato" with time.
- JRN-90 steps: edit reminder WhatsApp text with {nome}. expected: link uses edited text with name replaced.
