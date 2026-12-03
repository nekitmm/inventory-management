<template>
  <div class="app-shell" :class="{ 'is-collapsed': sidebarCollapsed }">
    <aside class="sidebar" :class="{ open: drawerOpen }">
      <div class="sidebar-top">
        <div class="sidebar-brand">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <button
          class="sidebar-toggle"
          type="button"
          :aria-label="sidebarCollapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
          :title="sidebarCollapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
          :aria-expanded="!sidebarCollapsed"
          @click="toggleSidebar"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6" /></svg>
        </button>
      </div>

      <nav class="sidebar-nav" aria-label="Main">
        <!-- Links are generated from navItems; the root link is exact-matched so it is not active everywhere -->
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          :exact-active-class="item.exact ? 'is-active' : ''"
          :active-class="item.exact ? '' : 'is-active'"
          class="nav-link"
          :title="sidebarCollapsed ? navLabel(item) : null"
          :aria-label="sidebarCollapsed ? navLabel(item) : null"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path :d="item.icon" />
          </svg>
          <span class="nav-label">{{ navLabel(item) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <!-- Label stays constant ("Dark mode"); aria-pressed carries the on/off state.
             The icon shows the mode a click switches to. -->
        <button
          class="theme-toggle"
          type="button"
          :aria-label="t('theme.toggle')"
          :aria-pressed="isDark"
          :title="isDark ? t('theme.dark') : t('theme.light')"
          @click="toggleTheme"
        >
          <svg v-if="isDark" class="theme-icon" viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
          </svg>
          <svg v-else class="theme-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z" />
          </svg>
          <span class="theme-label">{{ t('theme.toggle') }}</span>
        </button>
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </aside>

    <div class="scrim" v-if="drawerOpen" @click="drawerOpen = false"></div>

    <div class="main-column">
      <header class="topbar">
        <button
          class="menu-button"
          type="button"
          :aria-label="t('nav.openMenu')"
          :aria-expanded="drawerOpen"
          @click="drawerOpen = true"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg>
        </button>
        <FilterBar />
      </header>
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import { useTheme } from './composables/useTheme'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const { isDark, toggleTheme } = useTheme()
    const route = useRoute()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Mobile drawer state; the sidebar is always visible on desktop.
    const drawerOpen = ref(false)
    watch(() => route.path, () => { drawerOpen.value = false })

    const navLabel = (item) => (item.labelKey ? t(item.labelKey) : item.label)

    // ---- Collapsible sidebar (icons-only rail) ----
    const STORAGE_KEY = 'sidebar-collapsed'

    // The user's explicit choice: true / false, or null if they never chose.
    // localStorage can throw (privacy mode, blocked storage), so every access is guarded.
    const readStoredChoice = () => {
      try {
        const v = localStorage.getItem(STORAGE_KEY)
        return v === 'true' ? true : v === 'false' ? false : null
      } catch (e) {
        return null
      }
    }
    const userChoice = ref(readStoredChoice())

    // Mid-width range (just above the drawer breakpoint) auto-collapses to save space.
    const midWidthQuery = typeof window !== 'undefined' && window.matchMedia
      ? window.matchMedia('(min-width: 901px) and (max-width: 1100px)')
      : null
    const isMidWidth = ref(midWidthQuery ? midWidthQuery.matches : false)
    const onMidWidthChange = (e) => { isMidWidth.value = e.matches }
    if (midWidthQuery) midWidthQuery.addEventListener('change', onMidWidthChange)
    onBeforeUnmount(() => {
      if (midWidthQuery) midWidthQuery.removeEventListener('change', onMidWidthChange)
    })

    // An explicit choice always beats the automatic mid-width default; otherwise
    // we only collapse automatically in the mid-width range.
    // The drawer (<= 900px) deliberately ignores this value: the collapsed CSS is
    // scoped to min-width: 901px, because an off-canvas panel should always show labels.
    const sidebarCollapsed = computed(() =>
      userChoice.value !== null ? userChoice.value : isMidWidth.value
    )

    const toggleSidebar = () => {
      userChoice.value = !sidebarCollapsed.value
      try {
        localStorage.setItem(STORAGE_KEY, String(userChoice.value))
      } catch (e) {
        // Storage unavailable: the choice still applies for this session.
      }
    }

    // Single source of truth for the sidebar. Icons are 24px-grid stroke paths
    // (no emoji, per project rules). Every entry uses `labelKey` (translated via navLabel);
    // navLabel still accepts a plain `label` as a fallback for untranslated entries.
    const navItems = [
      { to: '/', labelKey: 'nav.overview', exact: true, icon: 'M4 13h6V4H4v9zm0 7h6v-4H4v4zm10 0h6v-9h-6v9zm0-16v4h6V4h-6z' },
      { to: '/inventory', labelKey: 'nav.inventory', icon: 'M21 8l-9-5-9 5v8l9 5 9-5V8zM3.3 7.5L12 12.5l8.7-5M12 12.5V21' },
      { to: '/orders', labelKey: 'nav.orders', icon: 'M6 6h15l-1.5 9h-12L6 3H3M9 20a1 1 0 100-2 1 1 0 000 2zm9 0a1 1 0 100-2 1 1 0 000 2z' },
      { to: '/spending', labelKey: 'nav.finance', icon: 'M3 8a2 2 0 012-2h14a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V8zm0 3h18M7 15h3' },
      { to: '/demand', labelKey: 'nav.demandForecast', icon: 'M3 17l6-6 4 4 8-8M15 7h6v6' },
      { to: '/restocking', labelKey: 'nav.restocking', icon: 'M20 12a8 8 0 01-14 5.3M4 12a8 8 0 0114-5.3M18 3v4h-4M6 21v-4h4' },
      { to: '/reports', labelKey: 'nav.reports', icon: 'M7 3h7l5 5v13H7V3zm7 0v5h5M10 13h6M10 17h6' }
    ]

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      isDark,
      toggleTheme,
      navItems,
      navLabel,
      sidebarCollapsed,
      toggleSidebar,
      drawerOpen,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/* ---- Base ---- */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  font-size: var(--text-base);
  background: var(--color-bg);
  color: var(--color-text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ---- App shell: sidebar | main ---- */
.app-shell {
  display: grid;
  /* The grid column reads this variable so the main column reflows with the sidebar. */
  --sidebar-current: var(--sidebar-width);
  grid-template-columns: var(--sidebar-current) 1fr;
  transition: grid-template-columns var(--transition);
  min-height: 100vh;
  background: var(--color-bg);
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  padding: var(--space-4);
  /* Above the sticky topbar (z-index 50) so the footer dropdowns, which extend
     past the sidebar edge and upward, are never covered. No overflow clipping here. */
  z-index: 60;
  transition: padding var(--transition);
}

.sidebar-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-2);
}

.sidebar-toggle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  cursor: pointer;
  transition: background var(--transition), color var(--transition);
}

.sidebar-toggle:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.sidebar-toggle svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.5;
  stroke-linecap: round;
  stroke-linejoin: round;
  transition: transform var(--transition);
}

.sidebar-brand {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-2) var(--space-3);
}

.brand-name {
  font-size: var(--text-lg);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: -0.02em;
}

.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  margin-top: var(--space-5);
}

.nav-link {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  text-decoration: none;
  white-space: nowrap; /* keep labels on one line while the width animates */
  transition: background var(--transition), color var(--transition);
}

.nav-link:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.nav-link.is-active {
  background: var(--color-accent-soft);
  color: var(--color-accent);
}

.nav-link:focus-visible,
.theme-toggle:focus-visible,
.menu-button:focus-visible,
.sidebar-toggle:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

.nav-icon,
.menu-button svg {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}

/* Theme switch: same footprint and look as the language button so the footer reads as one group. */
.theme-toggle {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  padding: var(--space-2) var(--space-3);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  color: var(--color-text-secondary);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  cursor: pointer;
  transition: background var(--transition), color var(--transition);
}

.theme-toggle:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.theme-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}

/* Let the switcher and profile buttons fill the sidebar width. */
.sidebar-footer .language-button,
.sidebar-footer .profile-button {
  width: 100%;
}

.sidebar-footer .profile-name {
  flex: 1;
  min-width: 0;
  text-align: left;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* The footer sits at the bottom of the screen, so dropdowns must open upward
   (their default is downward and right-aligned, which would leave the viewport).
   The extra .sidebar class beats the components' scoped selectors. */
.sidebar .sidebar-footer .dropdown-menu {
  top: auto;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: auto;
}

/* ---- Collapsed (icons-only) rail: desktop only ----
   Scoped to min-width: 901px on purpose. At <= 900px the sidebar is an off-canvas
   drawer and must always show full labels, so none of these rules may apply there
   even when the collapsed state is true. */
@media (min-width: 901px) {
  .app-shell.is-collapsed {
    --sidebar-current: var(--sidebar-width-collapsed);
  }

  .app-shell.is-collapsed .sidebar {
    padding: var(--space-4) var(--space-2);
  }

  .app-shell.is-collapsed .sidebar-top {
    justify-content: center;
  }

  .app-shell.is-collapsed .sidebar-toggle svg {
    transform: rotate(180deg); /* chevron points right = "expand" */
  }

  /* Visually hide text but keep it in the accessibility tree (display:none would
     remove it from screen readers). */
  .app-shell.is-collapsed .brand-name,
  .app-shell.is-collapsed .brand-subtitle,
  .app-shell.is-collapsed .nav-label,
  .app-shell.is-collapsed .sidebar-footer .language-label,
  .app-shell.is-collapsed .sidebar-footer .theme-label,
  .app-shell.is-collapsed .sidebar-footer .profile-name {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }

  .app-shell.is-collapsed .sidebar-brand {
    padding: 0;
  }

  .app-shell.is-collapsed .nav-link {
    justify-content: center;
    padding: var(--space-2);
  }

  .app-shell.is-collapsed .sidebar-footer .chevron {
    display: none;
  }

  .app-shell.is-collapsed .sidebar-footer .language-button,
  .app-shell.is-collapsed .sidebar-footer .profile-button {
    justify-content: center;
    padding: var(--space-1);
  }

  .app-shell.is-collapsed .sidebar-footer .language-button {
    padding: var(--space-2);
  }

  /* Compact icon-only button; the label stays in the accessibility tree via aria-label. */
  .app-shell.is-collapsed .sidebar-footer .theme-toggle {
    justify-content: center;
    padding: var(--space-2);
  }

  /* Dropdowns keep opening upward from the left edge; they are wider than the
     rail and overlay the main column (the sidebar does not clip overflow). */
}

.main-column {
  min-width: 0; /* lets wide tables scroll inside their card instead of stretching the grid */
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-5);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

/* FilterBar has its own scoped, standalone-header styles (sticky offset for the
   old 70px nav, 1600px container). Neutralize those here so it sits flush in the
   top bar; three classes beat its scoped single-class selectors. */
.app-shell .topbar .filters-bar {
  flex: 1;
  min-width: 0;
  position: static;
  background: transparent;
  border-bottom: none;
  padding: var(--space-3) 0;
}

.app-shell .topbar .filters-container {
  max-width: none;
  padding: 0;
}

.app-shell .topbar .filters-grid {
  flex-wrap: wrap;
}

.main-content {
  max-width: var(--content-max);
  width: 100%;
  margin: 0 auto;
  padding: var(--space-5);
}

.menu-button,
.scrim {
  display: none;
}

.menu-button {
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  color: var(--color-text);
  cursor: pointer;
}

/* Below tablet width the sidebar becomes an off-canvas drawer. */
@media (max-width: 900px) {
  .app-shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    height: 100dvh;
    width: var(--sidebar-width);
    z-index: 100;
    padding: var(--space-4); /* drawer always uses the full-width layout */
    transform: translateX(-100%);
    transition: transform var(--transition);
  }

  .sidebar.open {
    transform: none;
    box-shadow: var(--shadow-md);
  }

  .scrim {
    display: block;
    position: fixed;
    inset: 0;
    background: var(--color-overlay);
    z-index: 90;
  }

  .menu-button {
    display: inline-flex;
  }

  /* The drawer has no collapsed mode, so the rail toggle is hidden. */
  .sidebar-toggle {
    display: none;
  }

  .topbar {
    padding: 0 var(--space-4);
  }

  .main-content {
    padding: var(--space-4);
  }
}

/* ---- Page header ---- */
.page-header {
  margin-bottom: var(--space-5);
}

.page-header h2 {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.02em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

/* ---- Stat cards: neutral tile, status shown by a thin left edge ---- */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-5);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-4) var(--space-5);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  border-left: 3px solid var(--color-border-strong);
  box-shadow: var(--shadow-sm);
  transition: box-shadow var(--transition), border-color var(--transition);
}

.stat-card:hover {
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-2xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: -0.02em;
}

.stat-card.warning { border-left-color: var(--color-warning); }
.stat-card.success { border-left-color: var(--color-success); }
.stat-card.danger  { border-left-color: var(--color-danger); }
.stat-card.info    { border-left-color: var(--color-info); }

/* ---- Cards ---- */
.card {
  background: var(--color-surface);
  border-radius: var(--radius-md);
  padding: var(--space-5);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: -0.01em;
}

/* ---- Tables: scroll inside the card, never the page ---- */
.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-surface-muted);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: var(--weight-semibold);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-border);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}

tbody tr {
  transition: background-color var(--transition);
}

tbody tr:hover {
  background: var(--color-surface-muted);
}

/* ---- Badges: soft pill with matching strong text ---- */
.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: 999px;
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  white-space: nowrap;
}

/* Existing modifier classes are mapped onto the four status colors. */
.badge.success,
.badge.increasing {
  background: var(--color-success-soft);
  color: var(--color-success-text);
}

.badge.warning,
.badge.medium {
  background: var(--color-warning-soft);
  color: var(--color-warning-text);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.badge.info,
.badge.low {
  background: var(--color-info-soft);
  color: var(--color-info-text);
}

.badge.stable {
  background: var(--color-neutral-soft);
  color: var(--color-neutral-text);
}

/* ---- Loading and error states ---- */
.loading {
  text-align: center;
  padding: var(--space-7);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid var(--color-danger);
  color: var(--color-danger-text);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-sm);
}
</style>
