import { ref, computed } from 'vue'

// Singleton theme state (same style as useI18n / useFilters): every caller of
// useTheme() shares the same refs.
const STORAGE_KEY = 'app-theme'
const DARK_QUERY = '(prefers-color-scheme: dark)'

// localStorage can throw (privacy mode, blocked storage), so every access is guarded.
const readStored = () => {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    return v === 'light' || v === 'dark' ? v : null
  } catch (e) {
    return null
  }
}

const getQuery = () =>
  typeof window !== 'undefined' && window.matchMedia ? window.matchMedia(DARK_QUERY) : null

const systemTheme = () => {
  const q = getQuery()
  return q && q.matches ? 'dark' : 'light'
}

// Whether the user explicitly picked a theme (stored). While false we follow the OS.
const hasExplicitChoice = ref(readStored() !== null)
const theme = ref(readStored() || systemTheme())

const apply = (value) => {
  if (typeof document !== 'undefined') document.documentElement.dataset.theme = value
}

// OS-level changes only matter while the user has not made an explicit choice.
let mediaQuery = null
const onSystemChange = (e) => {
  theme.value = e.matches ? 'dark' : 'light'
  apply(theme.value)
}
const startWatchingSystem = () => {
  if (mediaQuery) return
  mediaQuery = getQuery()
  if (mediaQuery) mediaQuery.addEventListener('change', onSystemChange)
}
const stopWatchingSystem = () => {
  if (mediaQuery) mediaQuery.removeEventListener('change', onSystemChange)
  mediaQuery = null
}

// Call once before mounting the app (main.js) so the correct theme is on <html>
// before first paint of Vue content. index.html has an inline script doing the
// same earlier still, to cover the time before the JS bundle loads.
export function initTheme() {
  apply(theme.value)
  if (!hasExplicitChoice.value) startWatchingSystem()
}

// Remove the OS listener (used by tests / HMR; the app itself lives for the page lifetime).
export function disposeTheme() {
  stopWatchingSystem()
}

if (import.meta.hot) import.meta.hot.dispose(stopWatchingSystem)

export function useTheme() {
  const isDark = computed(() => theme.value === 'dark')

  const setTheme = (value) => {
    if (value !== 'light' && value !== 'dark') return
    theme.value = value
    hasExplicitChoice.value = true
    // An explicit choice overrides the OS, so stop listening to it.
    stopWatchingSystem()
    apply(value)
    try {
      localStorage.setItem(STORAGE_KEY, value)
    } catch (e) {
      // Storage unavailable: the choice still applies for this session.
    }
  }

  const toggleTheme = () => setTheme(theme.value === 'dark' ? 'light' : 'dark')

  return { theme, isDark, setTheme, toggleTheme }
}
