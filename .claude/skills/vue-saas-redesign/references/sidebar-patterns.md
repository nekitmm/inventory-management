# Sidebar shell patterns

Read this when building the app shell (step 3). The code is a starting point; adapt names, i18n calls and the extras the app already has.

## Contents
- Layout structure
- Template
- Styles
- Responsive drawer
- Pitfalls

## Layout structure

```
.app-shell  (CSS grid: sidebar | main)
├── aside.sidebar         fixed width, full height, own scroll
│   ├── .sidebar-brand
│   ├── nav.sidebar-nav   links built from one array
│   └── .sidebar-footer   language switcher, profile menu
└── .main-column
    ├── header.topbar     menu button (mobile), page-level controls, filter bar
    └── main.main-content  <router-view />, max-width --content-max, centered
```

## Template

Build links from data so the active-state logic lives in one place. Take the real routes and labels from the app's router and i18n keys.

```vue
<script setup>
// Single source of truth for navigation. `to` must match router paths;
// `exact` is needed for "/" or it matches every route.
const navItems = [
  { to: '/', labelKey: 'nav.overview', icon: 'home', exact: true },
  { to: '/inventory', labelKey: 'nav.inventory', icon: 'box' },
  // ...one entry per route in the original top nav
]
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar" :class="{ open: drawerOpen }">
      <div class="sidebar-brand">{{ t('nav.companyName') }}</div>
      <nav class="sidebar-nav" aria-label="Main">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          :exact-active-class="item.exact ? 'is-active' : ''"
          :active-class="item.exact ? '' : 'is-active'"
          class="nav-link"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true"><!-- inline icon path --></svg>
          <span>{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>
      <div class="sidebar-footer"><!-- existing LanguageSwitcher + ProfileMenu --></div>
    </aside>
    <div class="scrim" v-if="drawerOpen" @click="drawerOpen = false" />
    <div class="main-column">
      <header class="topbar">
        <button class="menu-button" aria-label="Open menu" @click="drawerOpen = true">...</button>
        <!-- existing FilterBar or page-level controls -->
      </header>
      <main class="main-content"><router-view /></main>
    </div>
  </div>
</template>
```

Close the drawer on navigation: `watch(() => route.path, () => (drawerOpen.value = false))`.

If the project uses the Options API or `setup()` instead of `<script setup>`, match the existing style.

## Styles

```css
.app-shell { display: grid; grid-template-columns: var(--sidebar-width) 1fr; min-height: 100vh; background: var(--color-bg); }
.sidebar { position: sticky; top: 0; height: 100vh; display: flex; flex-direction: column;
  background: var(--color-surface); border-right: 1px solid var(--color-border); padding: var(--space-4); }
.sidebar-nav { display: flex; flex-direction: column; gap: var(--space-1); flex: 1; overflow-y: auto; margin-top: var(--space-5); }
.nav-link { display: flex; align-items: center; gap: var(--space-3); padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm); color: var(--color-text-muted); font-size: var(--text-sm);
  font-weight: var(--weight-medium); text-decoration: none; transition: background var(--transition), color var(--transition); }
.nav-link:hover { background: var(--color-surface-muted); color: var(--color-text); }
.nav-link.is-active { background: var(--color-accent-soft); color: var(--color-accent); }
.nav-link:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }
.nav-icon { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.5; }
.main-column { min-width: 0; } /* min-width: 0 lets wide tables scroll instead of stretching the grid */
.topbar { height: var(--topbar-height); display: flex; align-items: center; gap: var(--space-4);
  padding: 0 var(--space-5); background: var(--color-surface); border-bottom: 1px solid var(--color-border); }
.main-content { max-width: var(--content-max); margin: 0 auto; padding: var(--space-5); }
.menu-button, .scrim { display: none; }
```

## Responsive drawer

```css
@media (max-width: 900px) {
  .app-shell { grid-template-columns: 1fr; }
  .sidebar { position: fixed; inset: 0 auto 0 0; width: var(--sidebar-width); z-index: 30;
    transform: translateX(-100%); transition: transform var(--transition); }
  .sidebar.open { transform: none; box-shadow: var(--shadow-md); }
  .scrim { display: block; position: fixed; inset: 0; background: rgba(15, 23, 42, 0.4); z-index: 20; }
  .menu-button { display: inline-flex; }
}
```

## Pitfalls

- **`min-width: 0` on the main column.** Without it, a wide table forces the whole grid wider than the viewport and the page scrolls sideways.
- **`100vh` on mobile browsers** includes the URL bar; prefer `100dvh` where supported for the drawer height.
- **Exact vs prefix matching.** `/` must be exact. Nested routes (`/orders/123`) should keep `/orders` highlighted, which `active-class` gives you.
- **Global filter bars** that sat under the old header belong in the top bar or at the top of the content area; they must still sit inside `.main-column` so they don't overlap the sidebar.
- **Old CSS.** Remove `.top-nav`, `.nav-tabs` and similar selectors once replaced; leftovers cause confusing overrides.
- **Fixed positioning inside modals or dropdowns** can be clipped by `overflow` on the sidebar or main column; test the profile menu and any popovers.
