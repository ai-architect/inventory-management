---
name: saas-redesign
description: Redesign the inventory app's Vue 3 UI into a modern SaaS-style layout with a left vertical sidebar, a token-based spacing scale and polished, consistent styling. Use when asked to redesign, modernize or restyle the frontend, or to move the top navigation into a sidebar.
---

# SaaS redesign: sidebar layout and design tokens

This skill turns the Factory Inventory Management frontend (`client/`) from a top-nav layout into a SaaS-style application shell. It is specific to this repository.

## Ground rules

- **Delegate every `.vue` edit to the `vue-expert` subagent**, as root `CLAUDE.md` requires. Give it this file and `reference/tokens.md` (both in this skill's folder), the target files and the acceptance checklist. Edit `.js` locale files yourself or include them in the same delegation.
- **Styling and layout only.** Keep routes (`client/src/main.js`), `api.js`, the `useFilters`/`useI18n`/`useAuth` behavior, modal and task logic, and every data computation. Don't touch `server/`.
- **No emojis.** Icons are inline SVG, as specified in `reference/tokens.md`. No icon packages and no new npm dependencies.
- **All visible text goes through `t()`.** Add any new keys to both `locales/en.js` and `locales/ja.js`.
- Use unique `v-for` keys (not the index). Use the Composition API `setup()` pattern from `client/CLAUDE.md`.
- **Comment non-obvious layout logic**, such as breakpoints, drawer state and z-index choices.
- Use only the tokens from `reference/tokens.md` for spacing, radius, color and type size.

## Target layout

```
+-----------+-------------------------------------------------+
| LOGO      |  [=]  Page area topbar: FilterBar (compact)     |  <- sticky, --topbar-h
| subtitle  +-------------------------------------------------+
|           |                                                 |
| Overview  |   <main> max-width --content-max-w,             |
| Inventory |          padding --space-8                      |
| Orders    |                                                 |
| Finance   |   <router-view />                               |
| Demand    |                                                 |
| Reports   |                                                 |
|           |                                                 |
| --------- |                                                 |
| Language  |                                                 |
| Profile   |                                                 |
+-----------+-------------------------------------------------+
  --sidebar-w (240px), fixed, full height
```

- `.app` is a CSS Grid with `grid-template-columns: var(--sidebar-w) 1fr`.
- **Sidebar** (`<aside>`): `position: sticky; top: 0; height: 100vh`, white surface with a right border. It has three regions in a flex column:
  1. **Brand:** `nav.companyName` (weight 700, `--text-md`) with `nav.subtitle` underneath (`--text-xs`, muted).
  2. **Nav:** a `<nav aria-label>` containing a list of router-links, each with an icon and a label.
  3. **Footer:** pinned to the bottom with `margin-top: auto`, separated by a top border. It holds `LanguageSwitcher` and `ProfileMenu`.
- **Main column:**
  - A sticky topbar (`--topbar-h`, white, bottom border) holds the hamburger (visible on mobile only) and `FilterBar`, rendered as one compact horizontal row of selects.
  - Below it, `<main class="main-content">` wraps `<router-view />`.
- **Responsive:**
  - At 1024px and below, the sidebar shrinks to `--sidebar-w-collapsed`: icons only, with the brand reduced to its initials and labels hidden. Each link gets a `title` set to its translated label.
  - At 768px and below, the sidebar becomes an off-canvas drawer: `position: fixed`, `transform: translateX(-100%)`. A hamburger in the topbar opens it, and it closes on route change, a backdrop click or Escape. The grid becomes a single column.

## Files and changes

| File | Change |
|---|---|
| `client/src/components/AppSidebar.vue` | **New.** Composition API. Nav items are a `navItems` array of `{ to, labelKey, icon }`, rendered with `v-for :key="item.to"`. Overview needs `exact-active-class` so it isn't always active. Accepts an `open` prop and emits `close` for the mobile drawer. Renders `LanguageSwitcher` and `ProfileMenu` in the footer and re-emits their `show-profile-details` and `show-tasks` events. |
| `client/src/App.vue` | Replace `<header class="top-nav">` with `<AppSidebar>`, and wrap `FilterBar` and `<main>` in the main column with a topbar. Add a `sidebarOpen` ref and close it in a `watch` on `$route`. Keep the modal and task code unchanged. Rewrite the global `<style>`: add the `:root` tokens and convert the shared classes (`.page-header`, `.stats-grid`, `.stat-card`, `.stat-label`, `.stat-value`, `.card`, `.card-header`, `.card-title`, `.table-container`, table cells, `.badge` variants, `.loading`, `.error`) to tokens. Delete the `.top-nav`, `.nav-container`, `.nav-tabs` and `.logo` rules. |
| `client/src/components/FilterBar.vue` | **Style only.** Remove its own full-width bar background, border and padding so it sits inline in the topbar. Use compact 36px selects with the label inside or above in `--text-xs`, and tokens throughout. Keep the template bindings and options. |
| `client/src/components/LanguageSwitcher.vue`, `ProfileMenu.vue` | Make both fit the sidebar footer: full width, left aligned, with dropdowns that open **upward** (`bottom: 100%`) so they don't run off the screen. When the sidebar is collapsed, show only the avatar or language code. |
| `client/src/locales/en.js`, `ja.js` | Add `nav.reports` (Reports / レポート) and `nav.toggleMenu` (Toggle navigation / メニューを切り替え). Replace the hard-coded "Reports" label. |
| `client/src/views/*.vue` | **Spacing pass only.** In scoped styles, replace hard-coded padding, margin, gap, radius, font-size and color values with tokens. Remove scoped rules that duplicate the global shared classes. Don't change templates except to swap in shared class names. |

## Procedure

1. Take "before" screenshots of every route at 1440px with Playwright (see Verification). If the Playwright browser is missing, run `mcp__playwright__browser_install`.
2. Read `App.vue`, `FilterBar.vue`, `LanguageSwitcher.vue`, `ProfileMenu.vue`, both locale files, and the style blocks of the views.
3. Delegate to `vue-expert` in two passes:
   - **Pass A (the shell):** tokens in App.vue, the new AppSidebar, the App.vue restructure, FilterBar, LanguageSwitcher, ProfileMenu and the locales.
   - **Pass B (the views):** the token spacing pass over `views/*.vue` and the detail modals.
4. Run the verification checklist after each pass. Send any failures back to `vue-expert` with the screenshot evidence.
5. Ask the `code-reviewer` agent to review the diff, then fix what it confirms.
6. Show the user before and after screenshots. Don't commit unless asked.

## Known pitfalls (from the first run)

- **The sidebar narrows the content area by 240px.** Grids that fit in the old full-width layout may wrap unevenly or overflow. On the first run:
  - The Dashboard's 5 KPI cards wrapped 4+1 at 1440px.
  - The Dashboard summary `.chart-card` row overflowed at 900px and below.
  - The Reports `.bar-wrapper` overflowed at 600px.
  Check every route for overflow at 1440, 1024, 900 and 600px. Don't rely on screenshots alone.
- **A drawer that is only translated off screen can still receive keyboard focus.** Hide it from Tab when closed, using `visibility: hidden` with a delayed transition or `inert`.
- **The open drawer needs focus management:**
  - Focus the first nav link on open.
  - Return focus to the hamburger on Escape or a backdrop click.
  - Set `inert` on `.main-column` while the drawer is open.
  - Add `aria-controls` on the hamburger.
  - Reset `sidebarOpen` from a `matchMedia('(max-width: 768px)')` listener when the viewport leaves drawer mode.
- **Hidden labels need replacement names.** When rail mode hides button text, add an `aria-label` to the button (LanguageSwitcher).
- **Never write `:global(.x) .child` in a scoped style.** Vue compiles it to just `.x` and silently drops `.child`. When the collapse toggle was built, `:global(.sidebar-collapsed) .nav-label { display: none }` hid the whole `.app`. Instead, have child components read the state (`useSidebar()`) and put a class on their own root, such as `.sidebar.is-rail .nav-label`.
- **Collapsible sidebar:** state lives in `composables/useSidebar.js`:
  - `isCollapsed` is the manual toggle, persisted to `localStorage` key `sidebar-collapsed`.
  - `isNarrow` is the automatic rail at 769-1024px.
  - `isRail` is `isCollapsed || isNarrow`.
  - At 769-1024px the toggle "peeks": it shows the sidebar as a temporary full-width overlay and doesn't save anything.
  - Drawer mode (768px and below) ignores all of these.
- **Give `.sidebar` an explicit z-index (60)** so its upward dropdowns paint above positioned content in the main column.
- **Give the sidebar `<nav>` its own `aria-label` key** (`nav.mainNavigation`). Don't reuse the hamburger's label.

## Browser setup

The Playwright MCP server (`.mcp.json`) uses the `chrome` channel, which needs `sudo` to install. If `mcp__playwright__browser_install` fails, there are two options:
- The user runs `! sudo npx playwright install chrome`.
- Script the checks yourself with Playwright's own Chromium, which needs no sudo. Install it in the scratchpad: `npm i playwright && npx playwright install chromium`, then run node scripts that call `chromium.launch()`.

For before/after comparison, serve the untouched UI from a detached worktree:
1. `git worktree add --detach <scratchpad>/before HEAD`.
2. Symlink `client/node_modules` into it.
3. Run `npx vite --port 3100`.
4. Remove the worktree when you're done.

To check for overflow, evaluate `document.documentElement.scrollWidth - innerWidth` on every route at each width. It must be 0.

## Verification checklist

Run this against `http://localhost:3000`, starting the servers with `/start` if needed.

- [ ] No route has horizontal page overflow at 1440, 1024, 900 or 600px.
- [ ] At 1440px, all six routes render, the sidebar is visible, exactly one nav item is active and it matches the route, and the FilterBar sits in the topbar.
- [ ] At 900px, the sidebar is a 64px icon rail and hovering an icon shows its label through `title`.
- [ ] At 600px, the sidebar is hidden. The hamburger opens the drawer, and clicking a link navigates and closes it. The backdrop and Escape also close it.
- [ ] The LanguageSwitcher and ProfileMenu dropdowns open fully on screen. Profile details and Tasks modals still open.
- [ ] Switching to Japanese translates the sidebar labels, including Reports, and shows currency in JPY.
- [ ] Changing each filter on the Dashboard and Orders still refreshes their data.
- [ ] The console shows no new errors. A 404 from `/api/tasks` was already there and is expected.
- [ ] `grep -rnP '[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]' client/src` finds no emojis.
- [ ] Remaining hard-coded spacing in the styles is minimal and justified. Check with `grep -nE 'padding|margin|gap' client/src/**/*.vue`.
- [ ] `cd tests && uv run pytest` passes; the backend is unchanged.
