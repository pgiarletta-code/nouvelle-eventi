# Phase 3 Journeys (JRN-1…55 remain valid)

- JRN-56 steps: admin adds access points "Ingresso principale" and "Ingresso VIP"; operator selects VIP and checks in a guest. expected: check-in record and contact history show "Ingresso VIP".
- JRN-57 steps: admin opens "Utenti", creates a new operator and enables "può registrare ospiti fuori lista". expected: new operator can log in and sees "Registra ospite fuori lista".
- JRN-58 steps: authorized operator registers unlisted guest with email of an existing contact. expected: matched to existing contact, invitation "fuori lista" status entrato, counter +1.
- JRN-59 steps: unlisted guest with new phone. expected: new contact created with fonte manuale and history entry.
- JRN-60 steps: unauthorized operator on check-in; also call the API directly. expected: button not shown; API 403.
- JRN-61 steps: after a check-in add a note; press "Segnala anomalia" with tipo and text. expected: note in contact "Eventi"; anomaly listed on admin event page with time and operator.
- JRN-62 steps: admin blocks an invitation, operator scans its code. expected: red "Partecipante non autorizzato".
- JRN-63 steps: enable check-out; scan entered guest in check-out mode. expected: "Uscita registrata"; "Presenti in sala" -1.
- JRN-64 steps: check-out mode on a guest who never entered. expected: amber "Nessun ingresso registrato".
- JRN-65 steps: re-scan the checked-out guest in check-in mode. expected: entry allowed, flagged "accesso ripetuto" in history.
- JRN-66 steps: open contact with multiple access types. expected: tags primo accesso / accesso ripetuto / fuori fascia / autorizzato manualmente / fuori lista and check-out time shown.
- JRN-67 steps: open "Schermo live", do a check-in from another device. expected: within 5-10s Entrati +1 and guest at top of last arrivals with time; no email/phone shown.
- JRN-68 steps: open event "Report". expected: all counters and breakdowns per sede, sessione, canale, fonte match the invitation data; partecipazione % correct.
- JRN-69 steps: add follow-up "appuntamento" with esito to a contact. expected: shown in contact "Eventi" under that event.
- JRN-70 steps: from report select "Mancata partecipazione", click "Crea follow-up". expected: one "da contattare" activity per no-show contact in Follow-up list; filter by evento works; "Segna come fatto" updates status.
- JRN-71 steps: click "Esporta Excel". expected: .xlsx downloads with sheets Invitati, Presenze, Riepilogo matching app data.
- JRN-72 steps: operator token calls export API. expected: 403.
