import { ref, computed, getCurrentScope, onScopeDispose } from 'vue'

// Shared sidebar state (singleton pattern, like useFilters)
const STORAGE_KEY = 'sidebar-collapsed'

const readStored = () => {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'true'
  } catch {
    // Storage can be blocked (private mode); fall back to the default
    return false
  }
}

// The user's persisted preference (manual rail mode)
const isCollapsed = ref(readStored())
// 769px-1024px: the rail is forced regardless of the preference
const isNarrow = ref(false)
// 768px and below: off-canvas drawer, which is never a rail
const isDrawer = ref(false)
// Temporary full-width overlay while in the forced rail; never persisted
const isPeeking = ref(false)

const isRail = computed(() => isCollapsed.value || isNarrow.value)

// matchMedia state is registered once for all consumers and removed when the last one is disposed
const NARROW_QUERY = '(min-width: 769px) and (max-width: 1024px)'
const DRAWER_QUERY = '(max-width: 768px)'
let narrowMql = null
let drawerMql = null
let consumers = 0

const onNarrowChange = (event) => {
  isNarrow.value = event.matches
  // An overlay only makes sense while the rail is forced by the viewport
  if (!event.matches) isPeeking.value = false
}
const onDrawerChange = (event) => {
  isDrawer.value = event.matches
  if (event.matches) isPeeking.value = false
}

const startListening = () => {
  narrowMql = window.matchMedia(NARROW_QUERY)
  drawerMql = window.matchMedia(DRAWER_QUERY)
  isNarrow.value = narrowMql.matches
  isDrawer.value = drawerMql.matches
  narrowMql.addEventListener('change', onNarrowChange)
  drawerMql.addEventListener('change', onDrawerChange)
}

const stopListening = () => {
  narrowMql?.removeEventListener('change', onNarrowChange)
  drawerMql?.removeEventListener('change', onDrawerChange)
  narrowMql = null
  drawerMql = null
}

const toggleCollapsed = () => {
  isCollapsed.value = !isCollapsed.value
  isPeeking.value = false
  try {
    localStorage.setItem(STORAGE_KEY, String(isCollapsed.value))
  } catch {
    // Persisting is best effort
  }
}

const togglePeek = () => {
  isPeeking.value = !isPeeking.value
}

const closePeek = () => {
  isPeeking.value = false
}

export function useSidebar() {
  if (consumers === 0) startListening()
  consumers++
  if (getCurrentScope()) {
    onScopeDispose(() => {
      consumers--
      if (consumers === 0) stopListening()
    })
  }

  return {
    isCollapsed,
    isNarrow,
    isDrawer,
    isPeeking,
    isRail,
    toggleCollapsed,
    togglePeek,
    closePeek
  }
}
