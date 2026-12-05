# Reflecta backend API

## Run locally on Windows

Create a PostgreSQL login role and an empty database owned by it (for example
using pgAdmin). The defaults below expect PostgreSQL on port 5432. From the
repository root in PowerShell, run:

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
$env:POSTGRES_DB = 'reflecta'
$env:POSTGRES_USER = 'reflecta'
$env:POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Local PostgreSQL password" -AsSecureString)).Password
python backend/manage.py migrate
python backend/manage.py createsuperuser
python backend/manage.py runserver 127.0.0.1:8000
```

Set `POSTGRES_HOST` or `POSTGRES_PORT` if PostgreSQL uses a different address.
The development admin is at http://127.0.0.1:8000/admin/. Use the account created
above for the first API login. Additional local test users can be created in
the admin. The server settings are for local development.

## Frontend contract

Base URL is `http://127.0.0.1:8000/api/v1`. Keep trailing slashes.
Both `http://localhost:3000` and `http://127.0.0.1:3000` are allowed browser origins.
Send `Content-Type: application/json` for JSON request bodies. For authenticated
requests send `Authorization: Token <token>`.

| Method and path (relative to base) | Request | Success |
| --- | --- | --- |
| POST /auth/register/ | `{"username":"demo","password":"..."}` | 201 `{"id":1,"username":"demo"}` |
| POST /auth/login/ | `{"username":"demo","password":"..."}` | 200 `{"token":"..."}` |
| GET /auth/me/ | — | 200 `{"id":1,"username":"demo"}` |
| POST /auth/logout/ | — | 204, invalidates the account's current token |
| GET /journals/?page=1 | — | 200 paginated list, newest first |
| POST /journals/ | `{"text":"..."}` | 201 journal object |
| GET /journals/42/ | — | 200 journal object |
| PATCH /journals/42/ | `{"text":"..."}` | 200 updated journal object |
| PUT /journals/42/ | `{"text":"..."}` | 200 updated journal object |
| DELETE /journals/42/ | — | 204, empty body |

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 42,
      "text": "Today I went for a walk.",
      "created_at": "2026-12-05T12:00:00Z",
      "updated_at": "2026-12-05T12:00:00Z"
    }
  ]
}
```

The list returns up to 20 items per page. Text must contain a non-whitespace
character and be at most 20,000 characters. Field validation returns 400 with a
body such as `{"text":["Enter valid non-empty text."]}`. Invalid credentials
return 400. Missing or invalid tokens on protected routes return 401. A journal
ID outside the signed-in user's records returns 404.

### Next.js example

For browser-side requests during local development, set this in the frontend's
own `.env.local`:

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

```ts
const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
const login = await fetch(`${baseUrl}/auth/login/`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ username, password }),
});
if (!login.ok) throw new Error(`Login failed (${login.status})`);
const { token } = await login.json();

const response = await fetch(`${baseUrl}/journals/`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Token ${token}`,
  },
  body: JSON.stringify({ text: "My first journal entry" }),
});
if (!response.ok) throw new Error(`Save failed (${response.status})`);
const journal = await response.json();
```

Use a local test account. The frontend needs the Django API URL and the test
account credentials, never the PostgreSQL password. Email verification, password reset, transcription,
NLP analysis, and RAG are outside the current Django API contract.

### Signup flow

Call `POST /auth/register/` without an Authorization header. Django checks
password strength and returns only the account ID and username. Call
`POST /auth/login/` next to obtain a token. Duplicate usernames and invalid
passwords return 400 with a `username` or `password` field error.
