# Themes

`config.yml` chooses one palette for GitHub's dark theme and one for the light theme:

```yaml
theme:
  default: "light"
  dark: "mint"
  light: "mint"
```

The profile currently uses `mint`, and `theme.default` is `light`: that is the picture shown when the visitor's colour scheme is unknown. Switch either palette, or set `default` to `dark`, and regenerate.

| Palette | Look |
| --- | --- |
| `mint` | Fresh green field, mint active stars, warm dormant dust. Default for this profile. |
| `raw` | High-contrast ink on paper, square corners, almost no glow. |
| `deep-sky` | Night sky, stars in their real colours. Original galaxy-profile default. |
| `cyanotype` | Prussian blue and paper white, one warm accent. |
| `ember` | Charcoal and warm firelight. |
| `ink` | Quiet paper and black ink. |
| `moss` | Deep forest green and dry earth. |

Each palette has a dark and a light drawing. GitHub picks the file from the visitor's colour scheme. If that scheme is unknown, the README falls back to `theme.default`.

Install once with uv, then run either command:

```bash
uv sync
profile generate
readme generate
```

Preview files for every palette are written to `assets/theme-previews/` by:

```bash
profile preview
readme preview
```

Build the CLI package:

```bash
uv build
```
