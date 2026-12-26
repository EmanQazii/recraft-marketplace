# ReCraft mobile app (Flutter)

The ReCraft Marketplace app for Android and iOS. It talks to the FastAPI backend in
`../backend` and follows the ReCraft V1.0 designs in Figma.

## Run it

```sh
flutter pub get
flutter run --dart-define-from-file=env/emulator.json   # Android emulator (also the default)
flutter run --dart-define-from-file=env/usb.json        # real phone on a USB cable
flutter test
flutter analyze
```

### Testing on a real phone

**USB (works on any network, recommended).** University and public Wi-Fi block devices from
talking to each other, so a phone on the same Wi-Fi still can't reach your laptop. Over USB it
always works:

1. On the phone, turn on Developer options > USB debugging, plug it in and accept the prompt.
2. From the repo root: `powershell -ExecutionPolicy Bypass -File scripts/dev-phone.ps1`.
   It runs `adb reverse tcp:8000 tcp:8000` and starts the backend.
3. In another terminal: `cd mobile; flutter run --dart-define-from-file=env/usb.json`.

Run `adb reverse` again (or the script) whenever the cable is unplugged.

**Wi-Fi (home network or the phone's own hotspot).** Join the laptop to the phone's hotspot
(or the same home Wi-Fi), find the laptop's address with `ipconfig`, copy
`env/lan.example.json` to `env/lan.json` with that address, start the backend with
`--host 0.0.0.0`, allow Python through Windows Firewall on private networks, then
`flutter run --dart-define-from-file=env/lan.json`.

In debug builds a connection error names the address the app tried.

| `--dart-define` | Default | Meaning |
|---|---|---|
| `API_BASE_URL` | `http://10.0.2.2:8000/api/v1` | Backend address |
| `APP_ENV` | `dev` | `dev`, `staging` or `prod`. Request logging is off in `prod` |

## Structure

```
lib/
  main.dart                 starts the app inside a Riverpod ProviderScope
  app/
    app.dart                MaterialApp with the active theme and router
    router/                 every route (app_routes.dart) and how it is shown (app_router.dart)
  core/                     shared by all features; never imports from features/
    config/                 AppConfig from --dart-define
    constants/              shared asset paths (app_assets.dart) and shared text (app_strings.dart)
    forms/                  validators mirroring backend rules, FormSubmitter (submit/errors/shake)
    storage/                SharedPreferences provider for small non-secret settings
    theme/
      tokens/               palette, typography, spacing/radii/sizes: the only place for values
      app_theme.dart        builds ThemeData from the tokens
      theme_provider.dart   the active palette; change it here to switch themes
      theme_context.dart    context.palette / context.type
    motion/                 animation tokens and reusable animations (import motion.dart)
    network/                API client, error type, token storage, token refresh
    widgets/                design-system components: buttons, forms (text field, consent),
                            selection (checkbox/radio mark, choice card), layout (brand header,
                            entry layout), feedback (banner, sheet, step progress), icons
  features/<feature>/
    <feature>_strings.dart  the feature's user-facing text
    domain/                 plain models and enums
    application/            providers and controllers (state and logic)
    data/                   repositories calling ApiClient, or local stores
    presentation/           screens, and widgets/ used only by this feature
```

### Rules that keep it clean

- **No raw values in widgets.** Colours come from `context.palette`, text from `context.type`,
  sizes from `AppSpacing` / `AppRadii` / `AppSizes`, durations from `AppMotion`.
- **Themes are data.** A new theme is a new `AppPalette` (and optionally `AppTypography`)
  instance set in `theme_provider.dart`. Components never mention a specific colour.
- **Components before screens.** If a Figma component appears on two screens, it lives in
  `core/widgets/`. `AppButton` maps the Figma "Primary action" and "Secondary action".
- **One way to the backend.** Screens call a provider, the provider calls a repository, the
  repository calls `ApiClient`. Every failure arrives as `ApiException` with the backend
  error `code` (see `GET /api/v1/meta/error-codes`) and a message safe to show.
- **Navigation by constant.** `context.push(AppRoutes.login)`, never a string path.
  Transitions are chosen in the router, not in the screen.

## Network layer

- `ApiClient` gets, posts, puts, patches and deletes with a `decode` function for the typed
  result. `authenticated: false` for login, register and other public calls.
- `AuthInterceptor` adds `Authorization: Bearer …`. On `401 TOKEN_EXPIRED` it calls
  `POST /auth/refresh` once (refresh tokens are single use), saves the new pair, and replays the
  request. Requests failing together wait for that one refresh. If refreshing fails, tokens are
  cleared and the router returns to the welcome screen.
- Tokens are kept in the Keychain (iOS) or encrypted storage (Android).

## Motion

| Building block | Use |
|---|---|
| `Entrance` / `Entrance.pop` | One-time fade + slide or grow, with `delay: AppMotion.staggered(i)` |
| `IdleMotion` | Slow endless bob or sway (the welcome plant, the splash mark) |
| `PressScale` | Tactile shrink on press (used by `AppButton`) |
| `PageTransitions.fade` / `.rise` | Route transitions, picked per route in the router |

All of them respect the system "remove animations" setting.

## Session and navigation

`sessionProvider` holds the signed-in user (restored on launch with `GET /me`). The router
guard keeps signed-out users on Welcome / Log In / Sign Up, keeps signed-in users off them,
and sends users who have not finished onboarding there before home.

## Screens so far

| Screen | Source | Backend |
|---|---|---|
| Splash | Own design: mark, wordmark, tagline, progress thread | `GET /me` to restore a session |
| Welcome | Figma "ReCraft · Welcome" (31:7986) | — |
| Log In | Figma "ReCraft · Log In" (38:294) | `POST /auth/login` |
| Sign Up | Figma "ReCraft · Sign Up" (38:283) + Phone field (backend requires it) | `POST /auth/register` |
| Forgot password | Sheet: no reset endpoint exists yet | — |
| Onboarding 1–3 | Figma "Onboarding 1–3" as one swipeable carousel, plus Skip | — |
| Interests | Figma "Onboarding 4" | stored on device per user |
| Main focus | Figma "Onboarding 5" | stored on device per user |
| Home shell | Figma "ReBuild / Bottom navigation": Explore, Plan, Activity, Chat, Studio. Tabs keep their state; the start tab follows the onboarding focus | `GET /conversations/unread-count`, `GET /notifications/unread-counts` (badges, every 60 s) |
| Studio | Figma "Studio Home" (24:145); workspace cards for every application status | `GET /me/capabilities` |
| Profile & Settings | Figma "Profile & Settings" (195:2653) without rows the backend cannot serve (addresses, privacy, editing details) | `/me`, `/me/capabilities`, `POST /auth/logout` |
| Log out | Figma "Confirm log out" (195:2942) as a sheet | — |
| Explore | Figma "Explore Materials / Products / Craftsmen": categories, a carousel and an endless list per tab | `/material-types`, `/products/categories`, `/template-categories`, `/listings`, `/products`, `/craftsmen` |
| Results | Figma "Material / Product Category Results", also plain search: material-type chips, live search, sort, filters | same search endpoints |
| Filters | Figma "Filters" as a sheet, with only the filters the backend supports | — |
| Material, Product details, Craftsman profile | Figma 166:447, 166:453, 166:456: gallery with full-screen zoom, facts, seller or maker, more like this | `/listings/{id}`, `/products/{id}`, `/craftsmen/{id}` |
| Save (heart) | On every card and detail page; updates at once, reverts if the server refuses | `/saved/ids`, `POST`/`DELETE /saved/{type}/{id}` |
| Selected Items | Figma 171:1560: items from Explore with quantities, kept on the device per user (the backend has no cart) | — |
| Purchase Request | Figma 171:1579: buyer details from the account, receiving options with live fees, address, note; one order per item | `/delivery/estimate`, `POST /orders` |
| Request Submitted | Figma 171:1598, also listing items that could not be sent and why | — |
| Purchase Request Details | Figma 171:1605 plus a timeline and the buyer actions the backend allows (cancel, accept/decline a new fee) | `GET /orders/{id}`, `/orders/{id}/cancel`, `accept-fee`, `decline-fee` |
| My Purchase Requests | Simple list, reached from the Activity tab | `GET /orders?role=buying` |
| Plan Home | Figma 24:139: search, Start a New Plan, My Projects with stage filters, "Project Ideas for You" (ranked for the buyer) and "Quick to Make" (the backend has no popularity) | `GET /plans`, `/projects/for-me`, `/projects?sort=quickest` |
| Project Ideas | Search and category chips over every project (no Figma frame) | `/projects`, `/template-categories` |
| Project Details | Figma 174:1651 with parts, steps, extras, safety; Customize opens size sliders within the project's limits | `/projects/{slug}`, `/saved/template/{id}` |
| Material Matching | Figma 174:1658: verdict, listings that fit, parts to buy new, costs; continuing saves the plan | `POST /plans/preview`, `POST /plans` |
| Choose What to Do Next | Figma 174:1677 | — |
| Material Selection | Figma 174:1692: listings per part; chosen ones go to Selected Items at the plan's quantities | `/listings/{id}` |
| Find Craftsmen | Figma 174:1711: ranked for the project's skill with their labour rate; up to 3 | `/craftsmen?template=` |
| Project Request | Figma 174:1730 plus who provides the materials, budget and delivery address; photos uploaded after | `POST /requests`, `POST /requests/{id}/images` |
| Quote Comparison | Figma 174:1749 with quote details, choosing a quote and cancelling the request | `/requests/{id}`, `POST /quotes/{id}/accept`, `/requests/{id}/cancel` |
| Seller Workspace | Figma 183:1825: counts, quick actions, newest listings and requests; opened from Studio. "Add Product" moves to the Craftsman Workspace (products belong to craftsmen in the backend) | `GET /me/stats`, `/sellers/me/listings`, `/orders?role=selling` |
| My Material Listings | Figma 183:1842: search, All / Active / Sold / Inactive, rejection reason, options (submit, mark sold, deactivate, relist; the backend has no delete) | `/sellers/me/listings?status=`, `POST /listings/{id}/submit`, `sold-out`, `archive`, `relist` |
| Create / Edit Material Listing | Figma 183:1860: photos, category and type, length × width × thickness in a chosen unit, pieces, condition (grade), colour, finish, price per piece, pickup point from the seller profile, delivery; preview then submit | `/material-types`, `/sellers/me`, `POST`/`PUT /listings`, `/listings/{id}/images`, `submit` |
| Purchase Requests | Figma 183:1912: All / Pending / Responded | `GET /orders?role=selling&status=` |
| Purchase Request Details (seller) | Figma 204:3106 plus the seller's actions the backend allows (accept, decline, change delivery fee, ready, out for delivery, completed, cancel), totals and timeline | `GET /orders/{id}`, `/orders/{id}/confirm`, `reject`, `revise-fee`, `ready`, `out-for-delivery`, `complete`, `cancel` |
| Craftsman Workspace | Figma 187:2355: new requests and active jobs with counts, quick actions (services, portfolio, products), public profile; opened from Studio | `/requests?role=crafting`, `/jobs?role=crafting`, `GET /me/stats` |
| Project Requests | Figma 187:2433: New / Responded / Closed by the craftsman's own invitation | `GET /requests?role=crafting` |
| Project Request Details (craftsman) | Figma 204:3110 plus the buyer's wishes, budget, the craftsman's quote, decline with reason, View Job once chosen | `GET /requests/{id}`, `POST /requests/{id}/decline` |
| Submit a Quote | Figma 187:2451, prefilled from the quote draft: labour, completion days, material arrangement the request allows, the material and extra lines, collect or deliver, offcut consent, live total | `GET /requests/{id}/quote-draft`, `POST /requests/{id}/quotes` |
| Active Jobs | Figma 187:2468: All / In Progress / Done | `GET /jobs?role=crafting&status=` |
| Job Details | No Figma frame: agreed amounts, paid and owed, schedule, buyer phone, payments, timeline; mark ready, complete, record payment, cancel | `GET /jobs/{id}`, `/jobs/{id}/ready`, `complete`, `cancel`, `payments` |
| Manage Services | Figma 187:2398: one service per project category with description and starting price (every category listed, so no "Add Another Service" sheet) | `GET`/`PUT /craftsmen/me/services`, `/template-categories` |
| My Portfolio | Figma 187:2415 with category chips, review state, Add/Edit Project sheet (187:3087), delete | `/craftsmen/me/portfolio`, `/craftsmen/me/portfolio/{id}/images` |
| My Product Listings, Create/Edit Product | Figma 183:1877 and 183:1895, moved here from the Seller Workspace (products belong to craftsmen); restock added | `/craftsmen/me/products`, `POST`/`PUT /products`, `/products/{id}/images`, `submit`, `sold-out`, `archive`, `relist`, `restock` |
| Provider Application | Figma 199:2830–199:2846 as one route with four steps: choose role (seller, craftsman or both; roles already approved or under review are locked with the reason), your details (contact from the account, location pin from the phone or a city centre, city, address, delivery settings), role details (business name; name buyers see, specializations, experience, about, previous-work photos added to the portfolio), review with Edit and confirmation. Phone and email codes and identity documents are left out: verification is future work and providers are verified by admin review | `POST`/`PUT /sellers/me`, `/craftsmen/me`, `/craftsmen/me/portfolio` (+ images), `POST /sellers/me/submit`, `/craftsmen/me/submit` |
| Application Submitted | Figma 199:2850 | — |
| Application Status | Figma 199:2854: a card per role with its state, the reviewer's reason, what is missing, and Open Workspace / Continue / Edit & Resubmit; opened from Studio | `GET /me/capabilities`, `/sellers/me`, `/craftsmen/me` |
| Activity | Figma 24:141: updates by day with the kind of update, title, detail and time, filtered by the user's Activity chips (plus Account); a shortcut to My Purchase Requests. Notifications carry no photo, so the photo slot shows the category icon. Tapping marks it read and opens the order, request, quote, job, listing, product or application from the right side | `GET /notifications?chip=`, `POST /notifications/{id}/read`, `GET /jobs/{id}` (a customer's job opens on its request) |
| Notifications | Figma 195:2695 from the bell: unread dots, Mark All as Read, All / Unread Only, the rejection reason with Edit and Resubmit | `GET /notifications?unread=`, `POST /notifications/read-all` |
| Saved Items | Figma 195:2670 from Profile & Settings: All / Materials / Products / Project Ideas (saved craftsmen under All), one card style for every kind, View and Remove from Saved; items that went away stay, marked | `GET /saved?type=`, `DELETE /saved/{type}/{id}` |
| Chat Inbox | Figma 24:143: search, All / Unread / Buying / Selling & Crafting, the other person's role and the item, last message, unread dot; refreshed every 30 s | `GET /conversations` |
| Chat Conversation | Figma 195:2688: name and role, the related item with View, messages by day, sending with retry, older messages on scroll; polls every 5 s and marks messages read. No "+" button: the backend has no attachments | `GET /conversations/{id}`, `/messages?after=&before=`, `POST /messages`, `POST /read` |
| Open Chat | Contact Seller / Buyer and Open Chat on listings, products, purchase requests, jobs and project requests open (or find) the thread. A craftsman's profile has no item to talk about, so it explains where to start one | `POST /conversations` |

The location pin uses `geolocator` (location permission on Android and iOS). When the phone
cannot give a position, the user picks a city and its centre is used.

Image URLs from a local backend (`localhost`) are rewritten to the API host
(`AppConfig.mediaUrl`), so photos load on the emulator and on a phone.

The font, Plus Jakarta Sans, is bundled under `assets/fonts` (SIL Open Font License,
`OFL-PlusJakartaSans.txt`), so text looks the same offline and on first launch.
