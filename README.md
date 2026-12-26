# Plains of Mordor

A dark Antigravity UI theme set across the volcanic plains of Gorgoroth — obsidian surfaces, ember-orange accents, and a moody animated backdrop featuring Mount Doom, Barad-dûr, drifting storm clouds, and tiny torch-lit orc patrols marching across the valley.

> **Where's Light Mode?**
> *One does not simply put a light mode in Mordor.* This theme is dark mode only — if you're looking for sunshine, wander over to [The Shire](https://github.com/devicenul/shire-theme-agy).

![Plains of Mordor — Dark](docs/preview-dark.jpg)

*Static preview of the backdrop — inside Antigravity, the caldera breathes, the Eye sweeps, storm clouds drift across the moon, and tiny torch-lit orc patrols march across the valley.*

## What's Inside

- **Obsidian & Ember Palette (`mordor-dark`)** — Deep volcanic obsidian (`#0d0b0e`), basalt cards (`#17131a`), ash-silver text (`#e4e6ed`), molten ember primary accents (`#f9641b`), torchlight-gold inline code (`#f3c98b`), and moonlight-blue links (`#8eb8e5`). Every text and accent pair clears WCAG 2.1 contrast checks.
- **Animated Home & Chat Backdrops** — Two lightweight CSS-animated SVGs (`~205–209 KiB`, no JavaScript, full `prefers-reduced-motion` support, with a calmer Chat profile):
  - **Mount Doom** with a breathing caldera glow, faint rising volcanic ash plume, flickering magma cracks, and slow-oozing lava streams.
  - **Barad-dûr & the Eye of Sauron** slowly sweeping a volumetric beam across the plains.
  - **Moon & Drifting Storm Clouds** — Slow-moving layered storm clouds that pass in front of the moon to cover and uncover it (while passing behind Barad-dûr's spire), with moonlight halo and god-rays dimming in sync.
  - **Marching Orc Patrols** — Tiny torch-bearing detachments forming up and patrolling the lower plains.

## How to Install

### Option 1: From a Release Zip (Easiest)

1. Grab `mordor-plains-theme.zip` from the [Releases](https://github.com/devicenul/mordor-agy-theme/releases) page — or if you'd rather have all nine realms of Middle-earth in a single install, grab the all-in-one [Middle-earth Theme Bundle (`devicenul/lotr-agy-theme`)](https://github.com/devicenul/lotr-agy-theme).
2. Unzip it into your Antigravity plugins folder so you end up with:
   ```text
   ~/.gemini/config/plugins/mordor-plains/
     plugin.json
     README.md
     themes/mordor-dark.json
     assets/mordor-home.svg
     assets/mordor-chat.svg
   ```

### Option 2: Straight from This Repo

```bash
git clone https://github.com/devicenul/mordor-agy-theme.git
mkdir -p ~/.gemini/config/plugins/mordor-plains
cp -r mordor-agy-theme/{plugin.json,README.md,themes,assets} ~/.gemini/config/plugins/mordor-plains/
```

*(If you're hacking on the theme, you can symlink the files or re-copy `themes/` and `assets/` after rebuilding.)*

## Applying (and Escaping) Mordor

- **Apply:** Open **Plugins** in Antigravity, enable **Plains of Mordor**, and click **Apply** on the theme card (or pick **Plains of Mordor** under **Settings > Appearance > Preset**). Open **New chat** (Home) or any conversation to see the animated backdrops.
- **Revert:** Switch back to `Default` (or any other preset) under **Settings > Appearance > Preset**, or disable/delete `~/.gemini/config/plugins/mordor-plains/`.

## Tweaking & Rebuilding

Everything is generated deterministically with stdlib Python 3 — no third-party packages required:

```bash
python3 -B tools/generate.py
```

This regenerates `themes/mordor-dark.json`, `assets/mordor-chat.svg`, and `assets/mordor-home.svg`, and runs WCAG contrast, XML well-formedness, and `<= 400 KiB` SVG budget checks automatically (the same checks enforced in [CI](.github/workflows/build.yml)).
