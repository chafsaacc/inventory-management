---
name: saas-redesign
description: Redesign a Vue 3 app's UI into a modern SaaS-style interface with a vertical left sidebar instead of a top nav bar, consistent spacing, clean card layouts and a polished professional look. Use when asked to modernize, restyle or "SaaS-ify" the frontend layout or navigation.
---

# SaaS Redesign for Vue 3 Apps

Turn a top-nav Vue 3 app into a modern SaaS dashboard layout without changing what any page does. This is a visual and layout change only: routes, data loading, filters, i18n and API calls stay exactly as they are.

## Before you start

1. Read the app shell (usually `src/App.vue`) and list every `router-link`, global component (filters, language switcher, profile menu, modals) and global style.
2. Read the router (`src/main.js` or `src/router`) so every route gets a sidebar entry.
3. Check how text is translated (for example `t('nav.x')` from a `useI18n` composable). Every new label must go through it, with entries added for every locale.
4. Note any sticky elements and their `top` offsets. They will need updating once the header height changes.

## Target layout

```
┌──────────┬──────────────────────────────────────┐
│ Logo     │ Top bar: page context · lang · user  │
│──────────│──────────────────────────────────────│
│ ◻ Nav 1  │ Filter bar (sticky, if the app has   │
│ ◼ Nav 2  │ one)                                 │
│ ◻ Nav 3  │──────────────────────────────────────│
│          │                                      │
│          │ Page content (cards on a soft        │
│          │ background, max-width container)     │
│ « Collapse│                                     │
└──────────┴──────────────────────────────────────┘
```

- **Sidebar**: fixed on the left, full height, white or very dark slate. About 240px wide expanded and 72px collapsed. Logo at the top, nav items in the middle, collapse toggle at the bottom.
- **Nav items**: inline SVG icon (20px, `stroke="currentColor"`, no icon library needed) plus label. The active item gets a tinted background and accent text color. Hover gets a subtle background.
- **Top bar**: about 64px, sticky, white with a bottom border. Holds the language switcher and profile menu, right-aligned.
- **Content**: soft gray background (`#f8fafc`), 24 to 32px padding, max-width around 1440px.

## Collapsible sidebar

- Keep a `sidebarCollapsed` ref in the shell. Persist it to `localStorage`, wrapped in try/catch because storage can be unavailable.
- Collapsed mode shows icons only. Hide labels with a class, not `v-if`, so the width transition stays smooth. Add a `title` attribute or `aria-label` to each link so icon-only items still have names.
- Below about 1024px wide, start collapsed by default. Below about 640px, force collapsed.
- Shift the main column with `margin-left` bound to the sidebar width, and animate it with a 200ms transition.

## Visual system

Use one consistent set of tokens, defined once as CSS custom properties on `:root` in the global stylesheet:

- Spacing on a 4px scale: 4, 8, 12, 16, 20, 24, 32.
- Radius: 8px for controls, 12px for cards.
- Cards: white, 1px `#e2e8f0` border, soft shadow (`0 1px 2px rgba(15, 23, 42, 0.04)`), 20 to 24px padding.
- Text: headings `#0f172a`, body `#334155`, muted `#64748b`.
- Accent: a single brand blue (for example `#2563eb`), used for active nav, primary buttons and focus rings.
- Status colors: keep any existing green, blue, yellow and red meanings.
- Tables: uppercase 12px muted headers, light row dividers, row hover tint.

Respect the project's design rules (for example, no emojis in the UI).

## Steps

1. Add the design tokens to the global stylesheet and point existing global classes (`.card`, `.stat-card`, `.page-header`, tables, badges) at them. Restyling shared classes updates every page at once.
2. Replace the top nav in the app shell with the sidebar plus top bar. Move the language switcher and profile menu into the top bar.
3. Build the nav from a single array, `{ path, labelKey, icon }`, rendered with `v-for` and keyed by `path`.
4. Fix sticky offsets (for example, a filter bar that used `top: 70px`) to match the new top bar height, and widen or narrow containers to match the content area.
5. Add the collapse toggle and responsive defaults.
6. Add any new labels to every locale file.

## Verify

- `npm run build` finishes with no errors.
- Every route opens from the sidebar and shows as active when selected.
- Filters, language switching and the profile menu still work.
- Switch to every locale. No raw translation keys (like `nav.reports`) should appear.
- Check the layout at about 1440px, 1024px and 375px wide. Collapse and expand the sidebar. No horizontal page scroll.
