<template>
  <!-- Backdrop only exists visually at 768px and below (display: none otherwise) -->
  <div
    class="sidebar-backdrop"
    :class="{ visible: open }"
    @click="$emit('close', 'backdrop')"
  ></div>

  <aside
    id="app-sidebar"
    ref="asideRef"
    class="sidebar"
    :class="{ open, 'is-rail': showRail, 'is-peek': showPeek }"
  >
    <div class="brand">
      <!-- Initials replace the full brand when the sidebar is a 64px rail -->
      <div class="brand-mark" aria-hidden="true">{{ initials }}</div>
      <div class="brand-text">
        <div class="brand-name">{{ t('nav.companyName') }}</div>
        <div class="brand-subtitle">{{ t('nav.subtitle') }}</div>
      </div>
    </div>

    <nav class="sidebar-nav" :aria-label="t('nav.mainNavigation')">
      <ul class="nav-list">
        <li v-for="(item, index) in navItems" :key="item.to">
          <router-link v-slot="{ href, navigate, isActive, isExactActive }" :to="item.to" custom>
            <!-- Overview ('/') is a prefix of every route, so it must use the exact match -->
            <a
              :ref="(el) => setNavLinkRef(el, index)"
              :href="href"
              class="nav-link"
              :class="{ active: item.to === '/' ? isExactActive : isActive }"
              :title="t(item.labelKey)"
              :aria-current="(item.to === '/' ? isExactActive : isActive) ? 'page' : null"
              @click="navigate"
            >
              <svg
                class="nav-icon"
                viewBox="0 0 24 24"
                width="20"
                height="20"
                fill="none"
                stroke="currentColor"
                stroke-width="1.75"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
                v-html="item.icon"
              ></svg>
              <span class="nav-label">{{ t(item.labelKey) }}</span>
            </a>
          </router-link>
        </li>
      </ul>
    </nav>

    <div class="sidebar-footer">
      <!-- Hidden in drawer mode (768px and below) via CSS. Label is hidden in rail mode, so
           aria-label/title always carry the name of the action. -->
      <button
        ref="toggleRef"
        type="button"
        class="nav-link collapse-toggle"
        :aria-label="toggleLabel"
        :title="toggleLabel"
        :aria-expanded="isExpanded"
        @click="onToggle"
      >
        <svg
          class="nav-icon"
          viewBox="0 0 24 24"
          width="20"
          height="20"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <!-- Points left when expanded (collapse), right when collapsed (expand) -->
          <path :d="isExpanded ? 'M15 6l-6 6 6 6' : 'M9 6l6 6-6 6'" />
        </svg>
        <span class="nav-label">{{ t('nav.collapseSidebar') }}</span>
      </button>
      <LanguageSwitcher />
      <ProfileMenu
        @show-profile-details="$emit('show-profile-details')"
        @show-tasks="$emit('show-tasks')"
      />
    </div>
  </aside>
</template>

<script>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from '../composables/useI18n'
import { useSidebar } from '../composables/useSidebar'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'

// Icon bodies are static, hard-coded SVG fragments (no user input), so v-html is safe here.
const navItems = [
  {
    to: '/',
    labelKey: 'nav.overview',
    icon: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>'
  },
  {
    to: '/inventory',
    labelKey: 'nav.inventory',
    icon: '<path d="M21 8l-9-5-9 5v8l9 5 9-5V8z"/><path d="M3 8l9 5 9-5"/><path d="M12 13v8"/>'
  },
  {
    to: '/orders',
    labelKey: 'nav.orders',
    icon: '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1"/><path d="M9 11h6M9 15h6"/>'
  },
  {
    to: '/restocking',
    labelKey: 'nav.restocking',
    icon: '<path d="M2 6h12v10H2z"/><path d="M14 10h4l4 3v3h-8"/><circle cx="7" cy="18" r="2"/><circle cx="18" cy="18" r="2"/>'
  },
  {
    to: '/spending',
    labelKey: 'nav.finance',
    icon: '<circle cx="12" cy="12" r="9"/><path d="M14.5 9.5c-.5-.9-1.4-1.5-2.5-1.5-1.4 0-2.5.8-2.5 2s1.1 1.7 2.5 2 2.5.8 2.5 2-1.1 2-2.5 2c-1.1 0-2-.6-2.5-1.5"/><path d="M12 6.5V8M12 16v1.5"/>'
  },
  {
    to: '/demand',
    labelKey: 'nav.demandForecast',
    icon: '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>'
  },
  {
    to: '/reports',
    labelKey: 'nav.reports',
    icon: '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>'
  }
]

export default {
  name: 'AppSidebar',
  components: { LanguageSwitcher, ProfileMenu },
  props: {
    open: {
      type: Boolean,
      default: false
    }
  },
  emits: ['close', 'show-profile-details', 'show-tasks'],
  setup(props, { emit }) {
    const { t } = useI18n()
    const route = useRoute()
    const { isRail, isNarrow, isDrawer, isPeeking, toggleCollapsed, togglePeek, closePeek } = useSidebar()

    // State classes on our own root (see the style comment on why not :global ancestors)
    const showRail = computed(() => isRail.value && !isDrawer.value && !isPeeking.value)
    const showPeek = computed(() => isPeeking.value && !isDrawer.value)

    // Full-width layout is shown when not a rail, or while the narrow-screen overlay is open
    const isExpanded = computed(() => !isRail.value || isPeeking.value)
    const toggleLabel = computed(() => t(isExpanded.value ? 'nav.collapseSidebar' : 'nav.expandSidebar'))

    // At 769-1024px the rail is forced, so the button opens/closes a temporary overlay instead
    // of changing (and persisting) the user's preference.
    const onToggle = () => {
      if (isNarrow.value) togglePeek()
      else toggleCollapsed()
    }

    // Initials derived from the translated company name (first letter of up to two words)
    const initials = computed(() => {
      const name = t('nav.companyName') || ''
      const letters = name.trim().split(/\s+/).filter(Boolean).slice(0, 2).map(w => Array.from(w)[0])
      return letters.join('').toUpperCase()
    })

    // Escape closes the mobile drawer; the listener lives on document so focus location doesn't matter
    const onKeydown = (event) => {
      if (event.key === 'Escape' && props.open) {
        emit('close', 'escape')
      } else if (event.key === 'Escape' && isPeeking.value) {
        closePeek()
        // Keep keyboard users anchored where they were
        toggleRef.value?.focus()
      }
    }

    // Click outside the overlay collapses it. pointerdown (not click) so it closes before
    // the target's own handler runs; clicks inside the aside, including footer dropdowns, are ignored.
    const onPointerDown = (event) => {
      if (isPeeking.value && asideRef.value && !asideRef.value.contains(event.target)) {
        closePeek()
      }
    }

    // Navigating collapses the overlay
    watch(() => route.fullPath, closePeek)

    // Template refs: the <aside> (used by App to check where focus is) and the first nav link
    const asideRef = ref(null)
    const firstNavLink = ref(null)
    const toggleRef = ref(null)

    // Function ref inside v-for: only the first link is needed
    const setNavLinkRef = (el, index) => {
      if (index === 0) firstNavLink.value = el
    }

    // On open, move focus into the drawer. Wait a tick so the .open class (visibility: visible)
    // has been applied; a visibility: hidden element cannot take focus.
    watch(() => props.open, async (isOpen) => {
      if (!isOpen) return
      await nextTick()
      firstNavLink.value?.focus()
    })

    onMounted(() => {
      document.addEventListener('keydown', onKeydown)
      document.addEventListener('pointerdown', onPointerDown)
    })
    onUnmounted(() => {
      document.removeEventListener('keydown', onKeydown)
      document.removeEventListener('pointerdown', onPointerDown)
    })

    return {
      t,
      navItems,
      initials,
      asideRef,
      toggleRef,
      isExpanded,
      showRail,
      showPeek,
      toggleLabel,
      onToggle,
      setNavLinkRef
    }
  }
}
</script>

<style scoped>
/* Base z-index: the footer dropdowns spill out of the sidebar into the content column
   and must paint above positioned content there. Above topbar (50), below drawer (100). */
.sidebar {
  position: sticky;
  top: 0;
  z-index: 60;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  /* Keep the grid column from growing with long labels */
  min-width: 0;
  /* Explicit width (not stretch) so the rail <-> full change can animate and so the
     peek overlay can be wider than its 64px grid cell */
  width: var(--sidebar-w);
  transition: width 200ms ease, box-shadow 200ms ease;
}

.sidebar-backdrop {
  display: none;
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-5) var(--space-4);
  min-height: var(--topbar-h);
  /* Clip (rather than wrap or spill) the text while the width animates */
  overflow: hidden;
}

.brand-mark {
  display: none;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  border-radius: var(--radius-md);
  background: var(--color-primary);
  color: var(--color-surface);
  font-size: var(--text-sm);
  font-weight: 700;
  letter-spacing: 0.02em;
}

.brand-name {
  font-size: var(--text-md);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.02em;
}

.brand-subtitle {
  margin-top: var(--space-1);
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.sidebar-nav {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-2) var(--space-3);
}

.nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-link {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  font-size: var(--text-base);
  font-weight: 500;
  text-decoration: none;
  /* Labels are nowrap; clip them while the width animates */
  white-space: nowrap;
  overflow: hidden;
  transition: background var(--transition), color var(--transition);
}

.nav-link:hover {
  background: var(--color-hover);
  color: var(--color-text);
}

.nav-link:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px var(--color-primary-soft);
}

.nav-link.active {
  background: var(--color-primary-soft);
  color: var(--color-primary);
}

.nav-icon {
  flex-shrink: 0;
}

.nav-label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-footer {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
}

/* Toggle button: a <button> dressed as a nav item (shares .nav-link) */
.collapse-toggle {
  width: 100%;
  border: 0;
  background: transparent;
  font-family: inherit;
  text-align: left;
  cursor: pointer;
}

/* Collapsed rail: icons only, brand reduced to initials, labels hidden.
   Driven by .is-rail on .sidebar (from useSidebar), so the forced narrow-viewport rail and
   the user's manual rail share these rules. .is-rail is off while the overlay is peeking.
   The min-width guard keeps the drawer (768px and below) from ever picking these up.
   Do not use :global(X) .child here: Vue's scoped compiler drops everything after :global(),
   turning the rule into a bare X selector that hits an ancestor (e.g. hides .app). */
@media (min-width: 769px) {
  .sidebar.is-rail {
    width: var(--sidebar-w-collapsed);
  }

  .sidebar.is-rail .brand {
    justify-content: center;
    padding: var(--space-4) var(--space-2);
  }

  .sidebar.is-rail .brand-mark {
    display: flex;
  }

  .sidebar.is-rail .brand-text,
  .sidebar.is-rail .nav-label {
    display: none;
  }

  .sidebar.is-rail .sidebar-nav {
    padding: var(--space-2);
  }

  .sidebar.is-rail .nav-link {
    justify-content: center;
    padding: 0;
  }

  .sidebar.is-rail .sidebar-footer {
    padding: var(--space-2);
    /* Dropdowns overflow the 64px rail to the right, so don't clip them */
    overflow: visible;
  }

  /* Temporary overlay: the sidebar is wider than its grid cell and floats above the content
     (z-index 60 from .sidebar, above the topbar's 50) without moving the grid column */
  .sidebar.is-peek {
    width: var(--sidebar-w);
    box-shadow: var(--shadow-md);
  }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .nav-link {
    transition: none;
  }
}

/* Off-canvas drawer: full-width layout again (labels visible) but hidden off-screen until opened */
@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: var(--sidebar-w);
    /* Above the topbar (50) and backdrop (90); below modals/dropdowns (1000+) */
    z-index: 100;
    transform: translateX(-100%);
    /* A translated-off-screen element is still reachable with Tab. visibility: hidden
       removes the closed drawer from the tab order and accessibility tree; its transition
       is delayed by the slide duration so the slide-out animation still plays first. */
    visibility: hidden;
    transition: transform 200ms ease, visibility 0s linear 200ms;
    box-shadow: none;
  }

  .sidebar.open {
    transform: translateX(0);
    /* Become visible immediately (no delay) so the slide-in is seen and focus can enter */
    visibility: visible;
    transition: transform 200ms ease, visibility 0s;
    box-shadow: var(--shadow-md);
  }

  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 90;
    background: rgba(15, 23, 42, 0.4);
    opacity: 0;
    pointer-events: none;
    transition: opacity 200ms ease;
  }

  .sidebar-backdrop.visible {
    opacity: 1;
    pointer-events: auto;
  }

  /* Drawer always has full labels, so the toggle (a desktop-only control) is hidden */
  .collapse-toggle {
    display: none;
  }
}
</style>
