# ReCraft admin dashboard

The web admin panel for ReCraft. It is a Next.js 15 app (App Router, TypeScript, Tailwind CSS v4) on top of the backend's `/api/v1/admin` routes. It has its own light and dark theme and works on desktop, tablet and phone.

## What it covers

| Area | Screens |
|---|---|
| Overview | Queue counts, users, and orders, requests, jobs and catalogue by status |
| Approvals | Seller and craftsman profiles (with map): approve, reject, suspend, lift suspension |
| Content | Material listings, products, portfolio moderation; project templates; price baselines; listing links rebuild |
| Operations | Orders, project requests (public jobs and invited craftsmen), jobs: read-only. Disputes (resolve), transport (fee, transporter, progress) |
| Community | Reviews (hide/unhide), reports (actioned/dismissed), conversations (read-only threads) |
| System | Users (activate/deactivate), platform settings, activity log |

Every action that changes something writes to the activity log on the backend. Reject, remove, suspend, deactivate, hide and unpublish need a reason of 3–500 characters. Approve, publish, unhide and activate take an optional note.

## Run locally

Start the backend first (see the root README), then create an admin account. Admins are never created through the API:

```bash
cd backend
python -m scripts.create_admin you@example.com --create --full-name "ReCraft Admin" --phone 03001234567
# or promote an existing account:  python -m scripts.create_admin you@example.com
```

Then, in another terminal:

```bash
cd admin
npm install
copy .env.example .env.local     # macOS/Linux: cp .env.example .env.local
npm run dev                      # http://localhost:3001
```

| Variable | Meaning |
|---|---|
| `API_BASE_URL` | Where this server reaches the backend, e.g. `http://127.0.0.1:8000/api/v1`. It is used only on the server and never sent to browsers. |
| `COOKIE_SECURE` | `true` behind HTTPS, so the session cookies are Secure. |

## How sign-in works

- The login form posts to `/api/auth/login`, a route handler in this app. That handler calls the backend's `/auth/login` and refuses any account that is not an admin.
- The access and refresh tokens are kept in httpOnly, SameSite=Lax cookies, so page scripts never see a token.
- The browser calls `/api/proxy/<backend path>`. The proxy adds the bearer token and forwards the call to the backend.
- On a 401 the proxy refreshes the tokens once, rotates the cookies and retries. If that also fails, the app sends you to `/login`.
- The backend revokes the whole session if an old refresh token is presented again. To avoid that, requests that arrive together share one refresh (`src/lib/server/session.ts`).
- `src/middleware.ts` sends you to `/login` when there is no session cookie.

## Scripts

| Command | What it does |
|---|---|
| `npm run dev` | Development server on port 3001 |
| `npm run build` / `npm start` | Production build (standalone output) and server |
| `npm run gen:api` | Regenerates `src/lib/api/schema.d.ts` from `docs/openapi.json` |
| `npm run typecheck` | `tsc --noEmit` |
| `npm run lint` | ESLint |
| `npm test` | Vitest: formatters, API error parsing, the shared token refresh |

After any change to the backend API, run `python -m scripts.export_openapi` in `backend/`, then `npm run gen:api` here. CI fails if the generated types are out of date.

## Layout

```
src/app/(auth)/login         sign-in page
src/app/(panel)/...          one folder per area: page.tsx (list) and [id]/page.tsx (detail)
src/app/api/auth, api/proxy  route handlers: session cookies and the backend proxy
src/components/ui            the panel's own components (table, filters, modal, toast, badges, ...)
src/components/layout        sidebar, top bar, navigation
src/components/map           OpenStreetMap pins (Leaflet)
src/features                 panels shared by several pages (orders, jobs, requests)
src/lib                      API client and types, formatters, hooks
src/theme                    colour tokens for light and dark, theme switcher
```

## Responsive layout

| Width | Layout |
|---|---|
| 1280 px and wider | Full sidebar |
| 768–1279 px | The sidebar shrinks to icons |
| Below 768 px | Menu button with a drawer. Tables become stacked cards and detail pages use one column. |

List filters live in the URL, so a link or the back button keeps them.

## Deploy

`deploy/docker-compose.yml` builds this folder into the `admin` service. Caddy serves it at `ADMIN_ADDRESS`, which defaults to port 8080 on the server IP. Set `ADMIN_ADDRESS` to a domain such as `admin.example.com` to get HTTPS, and set `ADMIN_COOKIE_SECURE=true` with it. See `deploy/README.md`.
