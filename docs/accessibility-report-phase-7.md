# LocalLift — Phase 7 Accessibility & Responsive Review

- **Mobile-First Layouts:** Every page uses responsive Tailwind v4 grids (`grid-cols-1`/`2` mobile → `md`/`lg` desktop), collapsible sidebar drawer on mobile (`DashboardShell`), horizontal table overflow wrappers (`overflow-x-auto`), and minimum `40px–48px` touch targets.
- **Brand Contrast:** Royal Blue (`#2455D6`), Deep Navy (`#14213D`), Clean White (`#FFFFFF`), and Soft Surface (`#F5F7FC`) provide strong foreground/background legibility.
- **Devanagari Typography:** `Noto Sans Devanagari` loaded alongside `Inter` with relaxed line height (`1.6`) so Marathi and Hindi *matras* render crisply on Android, iOS, and desktop.
- **Semantics & Keyboard Support:** `<nav>`, `<main>`, `<header>`, `<footer>`, `aria-label`, `aria-expanded`, `role="alert"` error banners, `focus-visible` ring styles on buttons & inputs, and explicit form labels.
- **Known Follow-Up:** Manual screen-reader testing (NVDA/TalkBack) and real-device Android/iOS browser checks are recommended before public launch.
