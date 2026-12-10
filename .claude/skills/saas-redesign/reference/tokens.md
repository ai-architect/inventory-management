# Design tokens

Declare these once in the global `<style>` block of `client/src/App.vue`, under `:root`. Every component and view uses them through `var(--token)`. Don't hard-code a px or rem value when a token covers it.

```css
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
```

## Usage rules

| Element | Rule |
|---|---|
| Page padding | `var(--space-8)`; at 768px and below, `var(--space-4)` |
| Gap between cards or grid items | `var(--space-6)` |
| Card padding | `var(--space-6)`; card header bottom margin `var(--space-4)` |
| Table cell padding | `var(--space-3) var(--space-4)` |
| Page title | `--text-xl`, weight 700, letter-spacing -0.02em |
| Card title | `--text-md`, weight 600 |
| Body and table text | `--text-base` |
| Labels and table headers | `--text-xs`, uppercase, letter-spacing 0.05em, `--color-text-muted` |
| Cards | `--color-surface`, 1px `--color-border`, `--radius-lg`, `--shadow-sm`; never stack heavy shadows |
| Buttons and inputs | height 36px, `--radius-md`, focus ring `0 0 0 3px var(--color-primary-soft)` plus border `--color-primary` |
| Badges | `--radius-sm`, `--text-xs`, weight 600, the soft status background with the solid status text color |
| Sidebar nav item | height 40px, padding `0 var(--space-3)`, gap `var(--space-3)`, `--radius-md`; active: `--color-primary-soft` background with `--color-primary` text |

## Icons

Use inline SVG with `viewBox="0 0 24 24"`, `fill="none"`, `stroke="currentColor"`, `stroke-width="1.75"`, `stroke-linecap="round"`, `stroke-linejoin="round"`, size 20px. Add `aria-hidden="true"`, because the label carries the meaning. Don't use emojis, icon fonts or icon packages.

| Route | Icon shape |
|---|---|
| `/` Overview | 2x2 grid of rounded squares |
| `/inventory` | box or package |
| `/orders` | clipboard with lines |
| `/spending` Finance | wallet or dollar circle |
| `/demand` Demand Forecast | trending-up line |
| `/reports` | bar chart |
