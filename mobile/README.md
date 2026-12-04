# ReCraft mobile app (Flutter)

The ReCraft Marketplace app for Android and iOS. It talks to the FastAPI backend in
`../backend` and follows the ReCraft V1.0 designs in Figma.

## Run it

```sh
flutter pub get
flutter run                                   # Android emulator → backend on your PC
flutter run --dart-define=API_BASE_URL=http://192.168.1.20:8000/api/v1   # real phone on Wi-Fi
flutter test
flutter analyze
```

The default API address `http://10.0.2.2:8000/api/v1` is how the Android emulator reaches
`uvicorn` running on your computer. Start the backend with `--host 0.0.0.0` when you test on a
real phone.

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
    constants/              asset paths (app_assets.dart), user-facing text (app_strings.dart)
    theme/
      tokens/               palette, typography, spacing/radii/sizes: the only place for values
      app_theme.dart        builds ThemeData from the tokens
      theme_provider.dart   the active palette; change it here to switch themes
      theme_context.dart    context.palette / context.type
    motion/                 animation tokens and reusable animations (import motion.dart)
    network/                API client, error type, token storage, token refresh
    widgets/                design-system components (buttons, brand, illustration)
  features/<feature>/
    application/            providers and controllers (state and logic)
    data/                   repositories calling ApiClient (added with the first API feature)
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

## Screens so far

| Screen | Source |
|---|---|
| Splash | Own design on the welcome palette: mark, wordmark, tagline, progress thread |
| Welcome | Figma "ReCraft · Welcome" (node 31:7986); illustration layers from Figma |
| Log in, Create account | Placeholders until their Figma frames are built |

Fonts (Roboto, Roboto Condensed) are bundled under `assets/fonts` (SIL Open Font License,
`OFL-Roboto.txt`), so text looks the same offline and on first launch.
