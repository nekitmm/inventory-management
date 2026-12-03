# Design tokens and component styling

Read this when creating the token layer (step 2) and restyling shared components (step 4).

## Contents
- Token set
- Component targets
- Why these values

## Token set

Adapt the colors to the app's palette; keep the structure. Define on `:root`.

```css
:root {
  /* Color: neutrals (slate by default) */
  --color-bg: #f8fafc;            /* page background */
  --color-surface: #ffffff;       /* cards, sidebar, inputs */
  --color-surface-muted: #f1f5f9; /* table headers, hover rows */
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;

  /* Color: accent and status */
  --color-accent: #2563eb;
  --color-accent-soft: #eff6ff;   /* active nav item background */
  --color-success: #059669;  --color-success-soft: #d1fae5;
  --color-warning: #d97706;  --color-warning-soft: #fef3c7;
  --color-danger:  #dc2626;  --color-danger-soft:  #fee2e2;
  --color-info:    #2563eb;  --color-info-soft:    #dbeafe;

  /* Spacing: 4px base, use only these */
  --space-1: 4px;  --space-2: 8px;   --space-3: 12px; --space-4: 16px;
  --space-5: 24px; --space-6: 32px;  --space-7: 48px;

  /* Type */
  --font-sans: Inter, system-ui, -apple-system, "Segoe UI", sans-serif;
  --text-xs: 12px; --text-sm: 14px; --text-base: 15px; --text-lg: 18px; --text-xl: 24px;
  --weight-regular: 400; --weight-medium: 500; --weight-semibold: 600;

  /* Shape and depth */
  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 14px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Layout */
  --sidebar-width: 248px;
  --topbar-height: 56px;
  --content-max: 1400px;

  /* Motion */
  --transition: 150ms ease;
}
```

## Component targets

Restyle the app's existing class names with these looks. Use tokens only, no raw values.

- **Page header**: title `--text-xl` semibold, optional muted subtitle `--text-sm`, `--space-5` bottom margin.
- **Card**: surface background, 1px border, `--radius-md`, `--shadow-sm`, padding `--space-5`. Card header separated by a bottom border, title `--text-lg` semibold.
- **Stat tile**: card variant; small muted label, large semibold value, status shown by a thin colored left edge or soft tinted icon chip rather than a fully colored box. Laid out with CSS Grid, `repeat(auto-fit, minmax(220px, 1fr))`, gap `--space-4`.
- **Table**: no outer vertical borders; header row on `--color-surface-muted` with `--text-xs` uppercase muted labels; rows separated by 1px borders, hover tint, cell padding `--space-3 --space-4`; wrap in a container with `overflow-x: auto` so wide tables scroll inside the card, not the page.
- **Badge**: pill shape, `--text-xs` medium weight, soft background plus matching strong text color for each status (success, warning, danger, info); map any existing modifier classes (`increasing`, `stable`, `high`...) onto these four.
- **Buttons**: primary (accent fill), secondary (surface with border), danger; `--radius-sm`, `--text-sm` medium, height 36px, visible `:focus-visible` ring, `:disabled` at reduced opacity with `not-allowed` cursor.
- **Inputs and selects**: 36px height, 1px border, `--radius-sm`, accent-colored focus ring; labels `--text-sm` medium above the control.
- **Loading and error states**: centered, muted text in a card; errors use `--color-danger-soft` with danger text.
- **Modals**: dimmed backdrop, surface panel with `--radius-lg` and `--shadow-md`, max-width 560px, close button top right.

## Why these values

- A 4px spacing scale and a fixed set of type sizes are what make a UI feel "designed": nearly every inconsistent-looking screen comes from one-off pixel values, so forbidding them is the fix.
- Soft tinted status colors with strong text read as professional and stay readable; solid saturated blocks look dated and shout.
- Borders plus a tiny shadow separate surfaces without heavy chrome, which is the common SaaS look.
- Keeping contrast at WCAG AA (4.5:1 for body text) matters more than the exact hex; check any color you change from the app's palette.
