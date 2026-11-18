# Auth testing (JWT Bearer)
- Credentials: /app/memory/test_credentials.md
- Login: POST /api/auth/login {email,password} → {token,user}. Use header `Authorization: Bearer <token>`.
- GET /api/auth/me returns user. Wrong password → 401 "Credenziali non valide". 5 failures → 429 for 15 min.
- Operatore token on admin APIs (/api/contacts, /api/events, /api/invitations/*) → 403. No token → 401.
- Mongo: db.users (bcrypt `$2b$` hashes), unique index users.email.
