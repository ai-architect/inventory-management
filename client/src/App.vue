<template>
  <div class="app" :class="appClasses">
    <AppSidebar
      ref="sidebar"
      :open="sidebarOpen"
      @close="onSidebarClose"
      @show-profile-details="showProfileDetails = true"
      @show-tasks="showTasks = true"
    />

    <!-- inert while the drawer is open: keeps Tab and assistive tech out of the background -->
    <div class="main-column" :inert="sidebarOpen">
      <div class="topbar">
        <!-- Hamburger is only displayed at 768px and below (see media query) -->
        <button
          ref="menuToggle"
          type="button"
          class="menu-toggle"
          aria-controls="app-sidebar"
          :aria-label="t('nav.toggleMenu')"
          :aria-expanded="sidebarOpen"
          @click="sidebarOpen = !sidebarOpen"
        >
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <FilterBar />
      </div>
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
import { ref, onMounted, onUnmounted, computed, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import { useSidebar } from './composables/useSidebar'
import FilterBar from './components/FilterBar.vue'
import AppSidebar from './components/AppSidebar.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    AppSidebar,
    ProfileDetailsModal,
    TasksModal
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const route = useRoute()

    // Rail/peek classes on .app drive only the unscoped grid rules below. The sidebar,
    // ProfileMenu and LanguageSwitcher set their own is-rail/is-peek classes from useSidebar.
    // The drawer (768px and below) never gets the class.
    const { isRail, isDrawer, isPeeking } = useSidebar()
    const appClasses = computed(() => ({
      'sidebar-collapsed': isRail.value && !isDrawer.value,
      // Temporary full-width overlay: grid column stays at rail width
      'sidebar-peek': isPeeking.value && !isDrawer.value
    }))

    // Mobile drawer state (only meaningful at 768px and below).
    // Close it on every navigation so the drawer doesn't cover the new page.
    const sidebarOpen = ref(false)
    watch(() => route.fullPath, () => {
      sidebarOpen.value = false
    })

    // Template refs: sidebar component (exposes asideRef) and the hamburger button
    const sidebar = ref(null)
    const menuToggle = ref(null)

    // Why the drawer is closing; set by the sidebar's close event (escape / backdrop)
    let closeReason = null
    const onSidebarClose = (reason) => {
      closeReason = reason
      sidebarOpen.value = false
    }

    // Return focus to the hamburger on close, but only when focus was inside the drawer
    // or the close came from Escape/backdrop. A route change triggered elsewhere must not
    // steal focus. This watcher runs before the DOM update, so activeElement is still in the drawer.
    watch(sidebarOpen, async (isOpen) => {
      if (isOpen) {
        closeReason = null
        return
      }
      const aside = sidebar.value?.asideRef
      const focusWasInside = !!aside && aside.contains(document.activeElement)
      const shouldRestore = focusWasInside || closeReason === 'escape' || closeReason === 'backdrop'
      closeReason = null
      if (!shouldRestore) return
      // Wait for the main column's inert attribute to be removed; inert elements cannot be focused
      await nextTick()
      menuToggle.value?.focus()
    })

    // Leaving drawer mode (resize/rotate) must not leave a stale open state behind,
    // otherwise main would stay inert / the drawer would reappear on shrinking again.
    const drawerQuery = window.matchMedia('(max-width: 768px)')
    const onDrawerQueryChange = (event) => {
      if (!event.matches) sidebarOpen.value = false
    }
    onMounted(() => drawerQuery.addEventListener('change', onDrawerQueryChange))
    onUnmounted(() => drawerQuery.removeEventListener('change', onDrawerQueryChange))
    const apiTasks = ref([])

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
      appClasses,
      sidebar,
      menuToggle,
      onSidebarClose,
      sidebarOpen,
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
:root {
  /* Layout */
  --sidebar-w: 240px;
  --sidebar-w-collapsed: 64px;
  --topbar-h: 64px;
  --content-max-w: 1400px;

  /* Spacing: 4px scale. Use only these steps. */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;
  --space-12: 48px;

  /* Radius */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;

  /* Elevation */
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Neutrals (slate) */
  --color-text: #0f172a;
  --color-text-body: #1e293b;
  --color-text-muted: #64748b;
  --color-text-subtle: #94a3b8;
  --color-border: #e2e8f0;
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-hover: #f1f5f9;

  /* Accent */
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;

  /* Status */
  --color-success: #16a34a;
  --color-success-soft: #f0fdf4;
  --color-info: #2563eb;
  --color-info-soft: #eff6ff;
  --color-warning: #ca8a04;
  --color-warning-soft: #fefce8;
  --color-danger: #dc2626;
  --color-danger-soft: #fef2f2;

  /* Type scale */
  --text-xs: 12px;
  --text-sm: 13px;
  --text-base: 14px;
  --text-md: 16px;
  --text-lg: 20px;
  --text-xl: 28px;

  --transition: 150ms ease;
}

/*
 * z-index scale (keep in sync with component styles):
 *   50    sticky topbar
 *   60    sidebar (base; its dropdowns paint above main-column content)
 *   90    mobile drawer backdrop
 *   100   mobile drawer (sidebar)
 *   1000  TasksModal (sidebar dropdowns are scoped inside the sidebar's 60 context)
 *   2000  detail / profile modals
 * Modals and dropdowns stay above the drawer so they are never hidden by it.
 */

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  font-size: var(--text-base);
  background: var(--color-bg);
  color: var(--color-text-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app {
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns 200ms ease;
}

.main-column {
  /* minmax(0, 1fr) + min-width: 0 stop wide tables from stretching the grid */
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  /* min-height, not height: the filter bar may wrap onto several rows */
  min-height: var(--topbar-h);
  padding: var(--space-2) var(--space-8);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.menu-toggle {
  display: none;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  color: var(--color-text-body);
  cursor: pointer;
  transition: background var(--transition);
}

.menu-toggle:hover {
  background: var(--color-hover);
}

.menu-toggle:focus-visible {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px var(--color-primary-soft);
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max-w);
  margin: 0 auto;
  padding: var(--space-8);
}

/* Collapsed icon rail. Driven by the .sidebar-collapsed class (set from useSidebar for both
   the narrow-viewport auto mode and the manual toggle). The min-width guard keeps the drawer
   breakpoint authoritative even if the class lags behind a resize. */
@media (min-width: 769px) {
  .app.sidebar-collapsed {
    grid-template-columns: var(--sidebar-w-collapsed) minmax(0, 1fr);
  }
}

@media (prefers-reduced-motion: reduce) {
  .app {
    transition: none;
  }
}

/* Off-canvas drawer: sidebar leaves the grid flow, single column */
@media (max-width: 768px) {
  .app {
    grid-template-columns: minmax(0, 1fr);
  }

  .menu-toggle {
    display: inline-flex;
  }

  .topbar {
    padding: var(--space-2) var(--space-4);
  }

  .main-content {
    padding: var(--space-4);
  }
}

.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.02em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-6);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-6);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  transition: box-shadow var(--transition), border-color var(--transition);
}

.stat-card:hover {
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.02em;
}

.stat-card.warning .stat-value {
  color: var(--color-warning);
}

.stat-card.success .stat-value {
  color: var(--color-success);
}

.stat-card.danger .stat-value {
  color: var(--color-danger);
}

.stat-card.info .stat-value {
  color: var(--color-info);
}

.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-6);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-6);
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
  font-size: var(--text-md);
  font-weight: 600;
  color: var(--color-text);
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-bg);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: 600;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-hover);
  color: var(--color-text-body);
  font-size: var(--text-base);
}

tbody tr {
  transition: background-color var(--transition);
}

tbody tr:hover {
  background: var(--color-bg);
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

/* Status variants: soft background + solid text (tokens only).
   Aliases used by views (increasing/decreasing/stable/high/medium/low) map onto the same four statuses. */
.badge.success,
.badge.increasing {
  background: var(--color-success-soft);
  color: var(--color-success);
}

.badge.warning,
.badge.medium {
  background: var(--color-warning-soft);
  color: var(--color-warning);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--color-danger-soft);
  color: var(--color-danger);
}

.badge.info,
.badge.low {
  background: var(--color-info-soft);
  color: var(--color-info);
}

/* No dedicated neutral token exists; use the neutral hover/muted pair */
.badge.stable {
  background: var(--color-hover);
  color: var(--color-text-muted);
}

.loading {
  text-align: center;
  padding: var(--space-12);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid var(--color-danger);
  color: var(--color-danger);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
