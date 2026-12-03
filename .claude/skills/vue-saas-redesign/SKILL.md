---
name: vue-saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface - a fixed vertical navigation sidebar on the left in place of a top nav bar, a shared design-token system for consistent spacing, type, radius and shadows, and polished cards, tables, badges, buttons and form controls. Use this skill whenever the user asks to modernize, restyle, re-skin, polish or "make professional" a Vue app, wants a sidebar or left navigation instead of top tabs, asks for a dashboard-style or SaaS look, or complains that the UI feels inconsistent, cramped or dated - even if they never say "redesign" or "sidebar".
---

# Vue 3 SaaS redesign

Turn a Vue 3 app with a top navigation bar into a modern SaaS-style interface: a left sidebar, one consistent set of design tokens, and restyled shared components. The goal is a visual and structural change only. Routes, data fetching, state, translations and business logic must behave exactly as before, because the user asked for a new look, not new features, and a redesign that quietly breaks a filter or a route is worse than no redesign.

## Workflow

### 1. Inspect before changing anything

Every app is different, so learn what exists first. Read:

- `package.json` - Vue version, router, any UI library (Element Plus, Vuetify, Tailwind, PrimeVue...). If a UI library is present, work with its theming system instead of fighting it, and tell the user.
- The router file (usually `main.js` / `router/index.js`) - the full route list is the source of truth for sidebar items.
- The root component (`App.vue`) - the current nav, header extras (language switcher, profile menu, filter bars), modals, and the global `<style>` block.
- Two or three representative views - how they use cards, tables, badges, stat tiles and buttons, and which class names they rely on.
- The i18n setup, if any, and project rules (`CLAUDE.md`, README). Honor them: for example a "no emojis in UI" rule, a required palette, or a rule that `.vue` edits go through a particular subagent.

Write down three lists before editing: **nav items** (path, label or i18n key, any badge), **header extras** that must survive the move (language switcher, profile menu, global filters), and **global class names** that views already use. Views depend on those class names, so the redesign should restyle them in place rather than rename them. This is what keeps the change low-risk.

### 2. Establish design tokens

Create the token layer first (see `references/design-tokens.md` for the full set and rationale). Put it in a dedicated stylesheet (e.g. `src/styles/tokens.css`) imported once from `main.js`, or at the top of the global style block if the app has no stylesheet files. Reuse the app's existing palette as the base. If it has one (slate, brand blue), keep it, because recoloring a brand is a different request. Otherwise default to slate neutrals with one accent.

Tokens come first because consistency is the whole point: once spacing, radius, type and color come from variables, every later component choice is a lookup, not a judgment call.

### 3. Build the app shell

Replace the top nav with the layout in `references/sidebar-patterns.md`: a fixed-width left sidebar (brand at the top, nav links in the middle, user and utilities at the bottom), and a main column holding a slim top bar for page-level controls, then the page content.

Key rules:

- Generate nav links from one array, not copy-pasted `router-link`s. This removes the repeated active-state logic and makes adding a tab a one-line change. Use `router-link`'s built-in `router-link-active` / `router-link-exact-active` classes instead of manual `$route.path` comparisons. Exact-match the root `/` link or it will look active on every page.
- Preserve every nav item and its translation key. If a label is a hard-coded string, leave it or route it through i18n only if the app already has a pattern for that. Don't invent new locale keys silently.
- Move header extras (language switcher, profile menu, filter bar) into the sidebar footer or the top bar. Don't delete them.
- Keep the sidebar accessible: a `<nav aria-label>`, visible focus rings, `aria-current="page"` on the active link, and keyboard-reachable controls.
- Make it responsive: below a tablet breakpoint the sidebar becomes an off-canvas drawer opened from a menu button in the top bar, and closes on route change. A sidebar that eats a phone screen makes the app unusable on mobile.
- Icons: if the project forbids emojis or has no icon library, use small inline SVGs (24px grid, 1.5px stroke, `currentColor`). Never use emoji as icons.

### 4. Restyle shared components in place

Update the global styles for cards, stat tiles, tables, badges, buttons, inputs/selects, page headers, loading and error states, and modals, using only tokens. Details and target looks are in `references/design-tokens.md`. Keep existing class names and modifiers (`.card`, `.stat-card.success`, `.badge.info`...) so views keep working without edits.

Then sweep the views for things that fight the new system: hard-coded hex colors, one-off paddings and font sizes, and fixed widths or `100vw` assumptions that break next to a sidebar. Replace them with tokens where it is a safe, local change. If a view has a large bespoke style block, restyle only what clashes and mention the rest to the user rather than rewriting it.

### 5. Verify

A redesign is a visual change, so look at it:

- Run the build (`npm run build` or `npx vite build`) and fix errors.
- Start the dev server and view every route at desktop and mobile widths (use the project's browser-testing tool if it names one, e.g. Playwright MCP). Check: active link highlighting, no horizontal scroll, tables don't overflow the main column, modals still center over the content, the drawer opens and closes.
- Switch language if the app has i18n; longer labels must not break the sidebar.

Report honestly what you verified and what you couldn't.

## Delegation and project rules

If the project says Vue files must be edited by a specific subagent or go through a particular workflow, follow it. If the named subagent doesn't exist in this session, say so and use a general-purpose agent with the same brief.

## What to tell the user at the end

Summarize in a few lines: the new shell and where its files live, the token file, which global components were restyled, any views left partly unconverted, and anything you could not verify. Offer follow-ups (dark mode via the token layer, collapsible sidebar) instead of doing them unprompted.

## Don'ts

- Don't change routes, API calls, store logic or translations' meaning.
- Don't add a UI library or CSS framework the project doesn't already use.
- Don't recolor the brand or palette unless asked.
- Don't leave both the old top nav styles and the new sidebar styles in place; delete the dead CSS you replaced so the next person isn't misled.
- Don't comment-out or drop features like filters that lived in the old header.
