# Plains of Mordor (`mordor-agy-theme`)

An atmospheric Antigravity dark UI theme plugin set across the volcanic Plains of Gorgoroth—pairing a high-contrast obsidian & moonlight palette with photorealistic, CSS-animated SVG backdrops of Mount Doom, Barad-dûr, the sweeping Eye of Sauron, eerie moonlight, and marching orc patrols.

## Theme Included

- **Plains of Mordor (`mordor-dark`)** — Volcanic obsidian background (`#0d0b0e`), elevated basalt cards (`#17131a`), pale moonlight ash-silver foreground (`#e4e6ed`), molten Eye-of-Sauron ember primary (`#f9641b`), torchlight-gold inline code (`#f3c98b`), eerie moonlight links (`#8eb8e5`), and Dead Marshes sage success accents (`#74c38e`).

Every body-text, primary-control, link, status, inline-code, and syntax-comment color pair is verified automatically against WCAG 2.1 contrast thresholds (`>= 4.5:1` for body and primary controls, `>= 3.0:1` for accents and comments) with **0 LOW** warnings.

## The Animated Backdrops

Two surface-tailored animated SVGs combine an embedded `1344×756` photorealistic matte painting with Gaussian-blurred, `mix-blend-mode: screen` CSS-animated layers aligned to each landmark:

- **`assets/mordor-chat.svg`** (`wallpapers.chat`, `opacity: 0.78`) — Full-pane dark-valued framing with a subtle reading vignette so conversation prose stays crisp and readable.
- **`assets/mordor-home.svg`** (`wallpapers.home`, `opacity: 1`) — Lifted framing (`-55px`) with a smooth bottom fade into `#0d0b0e` so Barad-dûr's twin horns, Mount Doom, and the marching orc patrols sit cleanly above the Home view's vertical fade mask.

### Scene Elements
- **Mount Doom (Left):** Pulsing caldera underglow illuminating the ash plume, **5 staggered flickering magma cracks** glowing through the dark rock flanks, and **3 slowly oozing lava streams** creeping down from the peak (`19s–28s` cycles).
- **Barad-dûr & Eye of Sauron (Right):** Fiery corona and breathing vertical slit pupil nestled directly between the twin curved horns, plus a **volumetric searchlight beam** (`32s` cycle) and synced ground-illumination pool that slowly sweeps across Gorgoroth before dimming.
- **Eerie Moonlight:** Ghostly silver-blue moon halo and **4 diagonal volumetric god-rays** shimmering through drifting storm clouds, paired with slow valley mist.
- **Orc Patrols (Middle-Bottom):** 3 perspective-scaled detachments of tiny soft-edged silhouettes with flickering warm torchlight halos—including a 12-orc squad that visibly **forms up** from scattered positions into a 2-abreast column before marching east across the plain.
- **Reduced Motion:** Full `@media (prefers-reduced-motion: reduce)` support pauses all animations cleanly on a balanced static frame.

## Regenerating the Assets

All tooling uses stdlib Python 3 with no external packages:

```bash
python3 -B tools/generate.py
```

This writes `themes/mordor-dark.json`, `assets/mordor-chat.svg`, and `assets/mordor-home.svg`, and automatically validates:
- WCAG 2.1 contrast ratios (exits non-zero on any `LOW` pair)
- Well-formed UTF-8 XML with `<svg xmlns="http://www.w3.org/2000/svg">` root
- Byte budget (`<= 400 KiB` per SVG, well under the `512 KiB` hard cap)
- Zero `<script>`, zero `<!DOCTYPE`, and zero external URLs

## Installing, Applying & Reverting in Antigravity

- **Install:** Copy (or symlink) `plugin.json`, `README.md`, `themes/`, and `assets/` into `~/.gemini/config/plugins/mordor-plains/`, or install from a packaged release zip.
- **Apply:** Open **Plugins** (or **Settings > Appearance > Preset**), enable **Plains of Mordor**, and click **Apply**. Open **New chat** (Home) or any conversation to preview both animated backdrops.
- **Revert:** Choose `Default` (or any other theme) under **Settings > Appearance > Preset**, or disable/remove the `mordor-plains` plugin folder.
