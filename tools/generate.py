#!/usr/bin/env python3
"""
Deterministic stdlib-only generator for the Plains of Mordor Antigravity theme plugin.

Outputs:
  - themes/mordor-dark.json
  - assets/mordor-chat.svg
  - assets/mordor-home.svg

Also validates WCAG 2.1 contrast ratios, XML well-formedness, forbidden tokens,
and the <= 400 KiB SVG byte budget.
"""
import base64
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_IMG = ROOT / "tools" / "source" / "mordor-matte-base.jpg"
THEMES_DIR = ROOT / "themes"
ASSETS_DIR = ROOT / "assets"
SVG_BUDGET_BYTES = 400 * 1024  # 400 KiB soft budget (512 KiB hard cap)

THEME_DARK = {
    "id": "mordor-dark",
    "label": "Plains of Mordor",
    "mode": "dark",
    "seeds": {
        "background": "#0d0b0e",
        "foreground": "#e4e6ed",
        "primary": "#f9641b",
        "primaryForeground": "#0d0907",
        "codeForeground": "#f3c98b",
        "sidebar": "#120f14",
        "card": "#17131a",
        "homeGlow": "#ff551430",
        "border": "#c8a8981f",
        "cardBorder": "#d4b4a428",
        "link": "#8eb8e5",
        "success": "#74c38e",
        "warning": "#f0b14b",
        "error": "#f26b6b",
        "sidebarStrong": "#09070a",
        "cardStrong": "#1e1922",
        "borderStrong": "#e4b89847",
        "cardBorderStrong": "#f0c4a459",
    },
    "syntax": {
        "comment": "#8c8596",
        "punctuation": "#a6a0b0",
        "property": "#8eb8e5",
        "deleted": "#f26b6b",
        "inserted": "#74c38e",
        "tag": "#f9783c",
        "constant": "#f0b14b",
        "number": "#f59e56",
        "string": "#9bc995",
        "attrName": "#e5c07b",
        "builtin": "#7dc4d8",
        "operator": "#d49a6a",
        "variable": "#e4e6ed",
        "attrValue": "#9bc995",
        "keyword": "#c792ea",
        "function": "#f78c4a",
        "className": "#f2c97d",
        "regex": "#e0829d",
    },
    "wallpapers": {
        "home": {
            "src": "assets/mordor-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/mordor-chat.svg",
            "rendering": "auto",
            "opacity": 0.72,
        },
    },
}


def rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_wcag(theme: dict) -> bool:
    seeds = theme["seeds"]
    syntax = theme["syntax"]
    checks = [
        ("foreground / background", seeds["foreground"], seeds["background"], 4.5),
        ("foreground / card", seeds["foreground"], seeds["card"], 4.5),
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 3.0),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 3.0),
        ("link / background", seeds["link"], seeds["background"], 3.0),
        ("link / card", seeds["link"], seeds["card"], 3.0),
        ("success / background", seeds["success"], seeds["background"], 3.0),
        ("success / card", seeds["success"], seeds["card"], 3.0),
        ("warning / background", seeds["warning"], seeds["background"], 3.0),
        ("warning / card", seeds["warning"], seeds["card"], 3.0),
        ("error / background", seeds["error"], seeds["background"], 3.0),
        ("error / card", seeds["error"], seeds["card"], 3.0),
    ]
    for token, fg in syntax.items():
        for bg_key in ("background", "card", "cardStrong"):
            checks.append((f"syntax.{token} / {bg_key}", fg, seeds[bg_key], 4.5))
    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        status = "PASS" if ratio >= req else "LOW"
        if status == "LOW":
            ok = False
        print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    return ok


def build_orc_patrols(is_home: bool):
    """Generate differentiated orc patrol silhouettes, banner, dust trail, torch step-bob & ground glow pools."""
    def _torch(tx, ty, halo_r, core_r, core_fill, fcls, fdur, fdel, bdur, bdel):
        return (
            f'<g transform="translate({tx:.1f},{ty:.1f})">'
            f'<g class="torch-bob" style="animation-duration:{bdur:.2f}s;animation-delay:{bdel:.2f}s">'
            f'<circle cx="0" cy="0" r="{halo_r}" fill="url(#torchHalo)" class="{fcls}" style="animation-duration:{fdur:.2f}s;animation-delay:{fdel:.2f}s;mix-blend-mode:screen"/>'
            f'<circle cx="0" cy="0" r="{core_r}" fill="{core_fill}" class="{fcls}" style="animation-duration:{fdur:.2f}s;animation-delay:{fdel:.2f}s"/>'
            f"</g></g>"
        )

    # Patrol A: 16-Uruk-hai warband column (prime 79s cycle, 7 staggered torches + backlit ground wash + banner + Home-only dust trail)
    patrol_a_members = []
    scatter = [
        (-28, -14), (16, -20), (-36, 8), (24, -6),
        (-18, 22), (30, 14), (-42, -4), (12, 26),
        (-54, -16), (-64, 10), (-72, -8), (-82, 14),
        (-48, 20), (-68, -18), (-90, 6), (-98, -10),
    ]
    for idx in range(16):
        cls = f"oa-m-{idx}"
        delay = (idx % 4) * 0.28
        patrol_a_members.append(
            f'<g class="{cls}">'
            f'<g class="orc-bob" style="animation-delay:-{delay:.2f}s">'
            f'<ellipse cx="0" cy="1.9" rx="2.2" ry="0.95" fill="#040306" opacity="0.68"/>'
            f'<ellipse cx="0" cy="0" rx="1.3" ry="2.3" fill="#09080c" opacity="0.94"/>'
            f'<circle cx="0" cy="-1.7" r="0.9" fill="#181620" opacity="0.88"/>'
            f'</g></g>'
        )

    patrol_a_banner = (
        '<g transform="translate(-14,-1.5)" opacity="0.88">'
        '<line x1="0" y1="2.5" x2="0" y2="-10.5" stroke="#181520" stroke-width="0.95"/>'
        '<path d="M 0 -10.2 L -7.2 -8.2 L -5.2 -6.0 L -7.8 -4.0 L 0 -3.5 Z" fill="#1c1418" stroke="#4a2820" stroke-width="0.3" class="banner-wave"/>'
        "</g>"
    )
    calm_cls = "" if is_home else ' class="calm-hide"'
    patrol_a_dust = (
        f'<g id="warband-dust" opacity="0.54"{calm_cls}>'
        '<ellipse cx="-78" cy="4.0" rx="30" ry="6.2" fill="url(#warbandDustGrad)" class="warband-dust-a"/>'
        '<ellipse cx="-102" cy="4.8" rx="36" ry="7.4" fill="url(#warbandDustGrad)" class="warband-dust-b"/>'
        "</g>"
    )
    patrol_a_pool = (
        '<ellipse cx="-4" cy="3.0" rx="24" ry="6.2" fill="url(#torchGroundPool)" class="torch-flicker" style="animation-duration:1.93s;animation-delay:-0.37s;mix-blend-mode:screen"/>'
        '<ellipse cx="-42" cy="3.6" rx="28" ry="6.8" fill="url(#torchGroundPool)" class="torch-flicker-2" style="animation-duration:2.57s;animation-delay:-1.41s;mix-blend-mode:screen"/>'
        '<ellipse cx="-80" cy="4.2" rx="24" ry="6.2" fill="url(#torchGroundPool)" class="torch-flicker" style="animation-duration:2.23s;animation-delay:-0.89s;mix-blend-mode:screen"/>'
    )
    patrol_a_torches = (
        patrol_a_pool
        + _torch(6, -2.2, 8.8, 1.55, "#ffd082", "torch-flicker", 1.93, -0.37, 0.71, -0.15)
        + _torch(-10, 1.2, 7.8, 1.35, "#ffbc66", "torch-flicker-2", 2.57, -1.41, 0.79, -0.44)
        + _torch(-26, -1.0, 8.2, 1.45, "#ffc674", "torch-flicker", 2.23, -0.89, 0.74, -0.27)
        + _torch(-42, 2.0, 7.6, 1.30, "#ffb45a", "torch-flicker-2", 2.71, -0.62, 0.81, -0.53)
        + _torch(-58, -0.6, 7.8, 1.35, "#ffbe68", "torch-flicker", 2.09, -1.78, 0.73, -0.19)
        + _torch(-74, 2.2, 7.2, 1.25, "#ffaa4e", "torch-flicker-2", 2.41, -1.12, 0.77, -0.38)
        + _torch(-90, 0.2, 6.8, 1.15, "#ff9e44", "torch-flicker", 2.63, -0.45, 0.83, -0.61)
    )

    patrol_a_css = []
    patrol_a_rm = []
    for idx in range(16):
        row = idx // 2
        col = idx % 2
        fx = 4 - row * 12.6 + (col * 3.0)
        fy = col * 4.4 + (row * 0.35)
        sx, sy = scatter[idx]
        patrol_a_css.append(
            f"@keyframes formA{idx}{{"
            f"0%,6%{{transform:translate({sx:.1f}px,{sy:.1f}px);opacity:.35}}"
            f"16%,88%{{transform:translate({fx:.1f}px,{fy:.1f}px);opacity:.96}}"
            f"96%,100%{{transform:translate({sx:.1f}px,{sy:.1f}px);opacity:.35}} }}"
            f".oa-m-{idx}{{animation:formA{idx} 79s ease-in-out infinite -23s}}"
        )
        patrol_a_rm.append(
            f".oa-m-{idx}{{transform:translate({fx:.1f}px,{fy:.1f}px);opacity:.94}}"
        )

    # Patrol B: 6-orc standard patrol (2 torches + ground glow pool) in distant valley
    patrol_b_members = []
    for idx in range(6):
        row = idx // 2
        col = idx % 2
        x = row * 6.5 + col * 1.9
        y = col * 2.9 - row * 0.25
        delay = (idx % 4) * 0.26
        patrol_b_members.append(
            f'<g transform="translate({x:.1f},{y:.1f})">'
            f'<g class="orc-bob" style="animation-delay:-{delay:.2f}s">'
            f'<ellipse cx="0" cy="0" rx="0.95" ry="1.55" fill="#0b0b10" opacity="0.78"/>'
            f'</g></g>'
        )
    patrol_b_pool = '<ellipse cx="0" cy="2.2" rx="11.5" ry="3.8" fill="url(#torchGroundPool)" class="torch-flicker" style="animation-duration:2.29s;animation-delay:-0.83s;mix-blend-mode:screen"/>'
    patrol_b_torches = (
        patrol_b_pool
        + _torch(0, -1, 5.5, 0.95, "#ffb866", "torch-flicker", 2.29, -0.83, 0.76, -0.22)
        + _torch(15.5, 0.5, 4.8, 0.85, "#ff9e44", "torch-flicker-2", 2.83, -1.92, 0.82, -0.53)
    )

    # Patrol C: Fast 3-orc scout pair (1 torch, staggered spacing, ground glow pool)
    scout_coords = [(0.0, 0.0), (-11.5, 4.4), (-22.0, -1.6)]
    patrol_c_members = []
    for idx, (x, y) in enumerate(scout_coords):
        delay = idx * 0.31
        patrol_c_members.append(
            f'<g transform="translate({x:.1f},{y:.1f})">'
            f'<g class="orc-bob" style="animation-delay:-{delay:.2f}s">'
            f'<ellipse cx="0" cy="2.0" rx="2.4" ry="1.0" fill="#040306" opacity="0.65"/>'
            f'<ellipse cx="0" cy="0" rx="1.4" ry="2.6" fill="#07060a" opacity="0.95"/>'
            f'<circle cx="0" cy="-2.0" r="0.95" fill="#17161e" opacity="0.88"/>'
            f'</g></g>'
        )
    patrol_c_pool = '<ellipse cx="2" cy="3.0" rx="17" ry="5.8" fill="url(#torchGroundPool)" class="torch-flicker-2" style="animation-duration:2.11s;animation-delay:-0.61s;mix-blend-mode:screen"/>'
    patrol_c_torches = patrol_c_pool + _torch(2, -2.5, 8.5, 1.4, "#ffc270", "torch-flicker-2", 2.11, -0.61, 0.68, -0.19)
    patrol_c_calm_suffix = "" if is_home else " calm-hide"
    patrol_c_xml = f"""
      <!-- Patrol C: Fast 3-orc scout pair (1 torch, staggered spacing) patrolling the lower plain -->
      <g class="patrol-c-march{patrol_c_calm_suffix}">
        {"".join(patrol_c_members)}
        {patrol_c_torches}
      </g>"""

    group_opacity = "" if is_home else ' opacity="0.65"'
    group_xml = f"""
    <g id="orc-patrols"{group_opacity}>
      <!-- Patrol B: 6-orc standard patrol (2 torches) marching west across the misty valley -->
      <g class="patrol-b-march">
        {"".join(patrol_b_members)}
        {patrol_b_torches}
      </g>
      <!-- Patrol A: Rare 12-Uruk-hai warband column (79s prime cycle, 3 torches + banner + dust trail) -->
      <g class="patrol-a-march">
        {patrol_a_dust}
        {"".join(patrol_a_members)}
        {patrol_a_banner}
        {patrol_a_torches}
      </g>{patrol_c_xml}
    </g>
    """
    return "\n".join(patrol_a_css), "\n      ".join(patrol_a_rm), group_xml


def build_embers(is_home: bool):
    # Rising Mount Doom volcanic embers (core + soft halo so they read cleanly; none on the Eye)
    embers = [
        (268, 255, 1.5, 11.3, -2.1, "e1"),
        (286, 248, 1.4, 14.9, -5.3, "e2"),
        (298, 272, 1.6, 13.1, -8.4, "e3"),
        (252, 268, 1.3, 15.7, -1.4, "e1"),
        (312, 310, 1.5, 13.7, -6.7, "e2"),
        (238, 286, 1.4, 16.3, -10.2, "e3"),
    ]
    selected = embers if is_home else embers[:4]
    out = []
    for x, y, r, dur, delay, cls in selected:
        halo_r = r * 2.8
        out.append(
            f'<g transform="translate({x},{y})">'
            f'<g class="ember-{cls}" style="animation-duration:{dur}s;animation-delay:{delay}s;mix-blend-mode:screen">'
            f'<circle cx="0" cy="0" r="{halo_r:.1f}" fill="url(#emberHalo)"/>'
            f'<circle cx="0" cy="0" r="{r:.1f}" fill="#ffaa44"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_ash_plume(is_home: bool) -> str:
    """Subtle crater-underlit volcanic ash wisps drifting up-left with Mount Doom's plume + sparse drifting ash specks."""
    puffs = [
        (274, 234, 50, 25, 23.0, -4.5, "ash-a"),
        (282, 240, 58, 28, 29.0, -13.2, "ash-b"),
        (266, 236, 46, 23, 37.0, -24.8, "ash-a"),
    ]
    selected_puffs = puffs if is_home else puffs[:2]
    puff_xml = [
        f'<g transform="translate({x},{y})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#ashPlumeGrad)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for x, y, rx, ry, dur, delay, cls in selected_puffs
    ]
    # Sparse drifting ash specks across the Mordor sky
    flakes = [
        (190, 145, 1.5, 21.0, -3.2, "flake-a"),
        (340, 118, 1.3, 25.0, -9.4, "flake-b"),
        (460, 210, 1.4, 29.0, -14.1, "flake-a"),
        (610, 162, 1.2, 23.0, -6.8, "flake-b"),
        (740, 248, 1.5, 27.0, -18.5, "flake-a"),
        (860, 185, 1.3, 31.0, -11.3, "flake-b"),
        (295, 198, 1.6, 19.0, -5.7, "flake-a"),
        (530, 295, 1.3, 26.0, -20.2, "flake-b"),
        (685, 315, 1.4, 28.0, -8.9, "flake-a"),
        (940, 265, 1.2, 24.0, -15.6, "flake-b"),
        (155, 235, 1.5, 22.0, -12.4, "flake-a"),
        (410, 155, 1.3, 30.0, -22.7, "flake-b"),
    ]
    selected_flakes = flakes if is_home else flakes[::2]
    flake_xml = [
        f'<g transform="translate({x},{y})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<circle cx="0" cy="0" r="{r * 2.5:.1f}" fill="url(#ashFlakeHalo)"/>'
        f'<circle cx="0" cy="0" r="{r:.1f}" fill="#9a9098" opacity="0.58"/>'
        f"</g></g>"
        for x, y, r, dur, delay, cls in selected_flakes
    ]
    return "\n      ".join(puff_xml + flake_xml)


def render_svg(b64_img: str, mode: str) -> str:
    is_home = mode == "home"
    y_shift = -55 if is_home else 0
    patrol_a_css, patrol_a_rm, orc_group = build_orc_patrols(is_home)
    embers_xml = build_embers(is_home)
    ash_xml = build_ash_plume(is_home)

    crack_hi = (0.48, 0.54, 0.42, 0.50, 0.46, 0.38, 0.44, 0.52, 0.46) if is_home else (0.36, 0.40, 0.32, 0.38, 0.34, 0.28, 0.32, 0.40, 0.34)
    crack_rm = 0.36 if is_home else 0.26
    beam_peaks = (0.56, 0.72, 0.66, 0.50) if is_home else (0.36, 0.48, 0.42, 0.30)
    pool_peaks = (0.60, 0.76, 0.68, 0.52) if is_home else (0.34, 0.46, 0.40, 0.28)
    beam_rm = 0.38 if is_home else 0.24
    pool_rm = 0.40 if is_home else 0.26
    ash_opacity = "0.74" if is_home else "0.50"

    surface_grad = (
        """    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0d0b0e" stop-opacity="0"/>
      <stop offset="40%" stop-color="#0d0b0e" stop-opacity="0.72"/>
      <stop offset="70%" stop-color="#0d0b0e" stop-opacity="1"/>
      <stop offset="100%" stop-color="#0d0b0e" stop-opacity="1"/>
    </linearGradient>"""
        if is_home
        else """    <radialGradient id="chatVignette" cx="50%" cy="48%" r="72%">
      <stop offset="0%" stop-color="#0d0b0e" stop-opacity="0.16"/>
      <stop offset="68%" stop-color="#0d0b0e" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#08060a" stop-opacity="0.52"/>
    </radialGradient>"""
    )

    extra_fade = (
        '<rect x="0" y="540" width="1344" height="216" fill="url(#homeBottomFade)"/>'
        if is_home
        else '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'
    )

    patrol_c_css = """    @keyframes patrolCMarch {
      0% { transform: translate(405px, 652px); opacity: 0; }
      8% { opacity: 0.90; }
      84% { transform: translate(565px, 646px); opacity: 0.90; }
      92% { transform: translate(578px, 645px); opacity: 0; }
      96%, 100% { transform: translate(405px, 652px); opacity: 0; }
    }
    @keyframes warbandDust {
      0%, 100% { transform: translateX(0px) scale(0.92); opacity: 0.42; }
      50% { transform: translateX(-10px) scale(1.12); opacity: 0.78; }
    }
    .patrol-c-march { animation: patrolCMarch 61s linear infinite -17s; }
    .warband-dust-a { transform-box: fill-box; transform-origin: center; animation: warbandDust 5.3s ease-in-out infinite -1.1s; }
    .warband-dust-b { transform-box: fill-box; transform-origin: center; animation: warbandDust 6.7s ease-in-out infinite -3.4s; }"""
    patrol_c_rm = (
        "\n      .patrol-c-march { transform: translate(470px, 649px); opacity: 0.85; }"
        "\n      .warband-dust-a, .warband-dust-b { opacity: 0.35; transform: none; }"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
    <!-- Soft cinematic Gaussian blurs -->
    <filter id="blurSoft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="16"/>
    </filter>
    <filter id="blurMed" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="8"/>
    </filter>
    <filter id="blurGlow" x="-35%" y="-35%" width="170%" height="170%">
      <feGaussianBlur stdDeviation="4.5"/>
    </filter>
    <filter id="blurTight" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="1.6"/>
    </filter>
    <!-- GPU-friendly 3-octave fractal-noise storm cloud filters (applied to static inner groups) -->
    <filter id="cloudBillowA" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.0082 0.018" numOctaves="3" seed="11" result="rawNoise"/>
      <!-- Carve dense storm cores + wispy ragged tendrils from fractal noise -->
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                3.4 0 0 0 -0.82" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="1.6"/>
    </filter>
    <filter id="cloudBillowB" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.011 0.025" numOctaves="3" seed="29" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                2.8 0 0 0 -0.88" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="1.5"/>
    </filter>
    <filter id="cloudWispLight" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.010 0.022" numOctaves="3" seed="47" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                2.4 0 0 0 -0.96" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="2.0"/>
    </filter>

    <!-- Cloud & Sky Masks (clouds drift in front of moon, behind Barad-dur and mountains) -->
    <linearGradient id="skyHorizonFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="1"/>
      <stop offset="52%" stop-color="#ffffff" stop-opacity="0.96"/>
      <stop offset="76%" stop-color="#ffffff" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    <mask id="cloudSkyMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="445">
      <rect x="0" y="0" width="1344" height="445" fill="url(#skyHorizonFade)"/>
      <!-- Cut out Barad-dur spire so storm clouds pass behind the Dark Tower -->
      <path d="M 978 445 L 994 345 L 1000 265 L 1004 195 L 1004 135 L 1008 72 L 1022 104 L 1044 132 L 1064 132 L 1086 104 L 1100 72 L 1104 135 L 1104 195 L 1108 265 L 1114 345 L 1134 445 Z"
            fill="#000000" filter="url(#blurTight)"/>
      <!-- Softly protect Mount Doom lower rock slopes -->
      <path d="M 0 445 L 0 315 L 125 278 L 215 246 L 278 242 L 348 278 L 445 365 L 540 445 Z"
            fill="#000000" opacity="0.88" filter="url(#blurGlow)"/>
    </mask>
    <!-- Soft radial mask around the moon for silver-lining cloud backlight -->
    <radialGradient id="moonSilverZone" cx="495" cy="168" r="145" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="1"/>
      <stop offset="42%" stop-color="#ffffff" stop-opacity="0.72"/>
      <stop offset="78%" stop-color="#ffffff" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <mask id="moonBacklightMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="445">
      <rect x="0" y="0" width="1344" height="445" fill="url(#moonSilverZone)"/>
    </mask>

    <!-- Storm Cloud Gradients (lifted toward painted slate night sky for natural atmospheric veils) -->
    <radialGradient id="stormCloudDark" cx="50%" cy="48%" r="50%">
      <stop offset="0%" stop-color="#1e242e" stop-opacity="0.86"/>
      <stop offset="48%" stop-color="#272e3a" stop-opacity="0.72"/>
      <stop offset="78%" stop-color="#313946" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#384150" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="stormCloudVeil" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#262d38" stop-opacity="0.68"/>
      <stop offset="54%" stop-color="#323a48" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="#3c4656" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="stormCloudSilver" cx="50%" cy="52%" r="50%">
      <stop offset="0%" stop-color="#d6e8fc" stop-opacity="0.64"/>
      <stop offset="48%" stop-color="#96b6d8" stop-opacity="0.36"/>
      <stop offset="82%" stop-color="#5e7fa6" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#3e5674" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="ashPlumeGrad" cx="50%" cy="56%" r="50%">
      <stop offset="0%" stop-color="#4d322e" stop-opacity="0.72"/>
      <stop offset="42%" stop-color="#3c2d30" stop-opacity="0.44"/>
      <stop offset="78%" stop-color="#29232a" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#161218" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="ashFlakeHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#a69ca4" stop-opacity="0.36"/>
      <stop offset="55%" stop-color="#7c727a" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#4a444c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="emberHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffaa44" stop-opacity="0.62"/>
      <stop offset="45%" stop-color="#ff5a14" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#a81a04" stop-opacity="0"/>
    </radialGradient>

    <!-- Eerie Moonlight God-Ray Gradients -->
    <linearGradient id="moonRay1" x1="0%" y1="0%" x2="22%" y2="100%">
      <stop offset="0%" stop-color="#c8e2fa" stop-opacity="0.26"/>
      <stop offset="38%" stop-color="#96bce0" stop-opacity="0.11"/>
      <stop offset="80%" stop-color="#769cc4" stop-opacity="0.03"/>
      <stop offset="100%" stop-color="#769cc4" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="moonRay2" x1="15%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#d4e8fc" stop-opacity="0.20"/>
      <stop offset="45%" stop-color="#8fb4da" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#6b8eb5" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="moonHaloGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e2f0ff" stop-opacity="0.42"/>
      <stop offset="38%" stop-color="#9ec2e6" stop-opacity="0.18"/>
      <stop offset="75%" stop-color="#6a8eb8" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="#6a8eb8" stop-opacity="0"/>
    </radialGradient>

    <!-- Mount Doom Magma and Lava Gradients -->
    <radialGradient id="calderaGlow" cx="50%" cy="60%" r="50%">
      <stop offset="0%" stop-color="#ffaa3b" stop-opacity="0.72"/>
      <stop offset="35%" stop-color="#ff4810" stop-opacity="0.42"/>
      <stop offset="72%" stop-color="#b81a06" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#6e0a02" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="calderaCoreGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ff8c2c" stop-opacity="0.65"/>
      <stop offset="45%" stop-color="#e8400c" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#7a0e02" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="lavaFlowGrad" x1="0%" y1="0%" x2="30%" y2="100%">
      <stop offset="0%" stop-color="#ff8a2a"/>
      <stop offset="35%" stop-color="#e84610"/>
      <stop offset="75%" stop-color="#a81a06"/>
      <stop offset="100%" stop-color="#540802" stop-opacity="0.15"/>
    </linearGradient>

    <!-- Eye of Sauron Fiery Gradients -->
    <radialGradient id="eyeCorona" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff0a6" stop-opacity="0.95"/>
      <stop offset="20%" stop-color="#ff9922" stop-opacity="0.88"/>
      <stop offset="48%" stop-color="#e83b08" stop-opacity="0.52"/>
      <stop offset="78%" stop-color="#8f1202" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#4a0600" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="eyeIris" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4b8"/>
      <stop offset="35%" stop-color="#ffaa22"/>
      <stop offset="72%" stop-color="#e63e06"/>
      <stop offset="100%" stop-color="#7a0d02" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="eyeBeamWide" x1="100%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ff9f2e" stop-opacity="0.48"/>
      <stop offset="28%" stop-color="#ff5e12" stop-opacity="0.24"/>
      <stop offset="65%" stop-color="#d43008" stop-opacity="0.13"/>
      <stop offset="88%" stop-color="#a82006" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#8f1404" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="eyeBeamCore" x1="100%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffe082" stop-opacity="0.62"/>
      <stop offset="32%" stop-color="#ff7a1c" stop-opacity="0.26"/>
      <stop offset="68%" stop-color="#d43008" stop-opacity="0.11"/>
      <stop offset="90%" stop-color="#a82006" stop-opacity="0.04"/>
      <stop offset="100%" stop-color="#9e1804" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="beamGroundPool" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ff7e24" stop-opacity="0.34"/>
      <stop offset="50%" stop-color="#cc330a" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#801204" stop-opacity="0"/>
    </radialGradient>

    <!-- Orc Torch Halo, Ground Pool & Warband Dust -->
    <radialGradient id="torchHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd584" stop-opacity="0.88"/>
      <stop offset="35%" stop-color="#ff7a1c" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#b82406" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="torchGroundPool" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ff983c" stop-opacity="0.40"/>
      <stop offset="55%" stop-color="#cc420c" stop-opacity="0.15"/>
      <stop offset="100%" stop-color="#5c1204" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="warbandDustGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#4e4650" stop-opacity="0.46"/>
      <stop offset="58%" stop-color="#352e38" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#1a161e" stop-opacity="0"/>
    </radialGradient>

    <!-- Valley Mist and Surface Vignette -->
    <radialGradient id="mistGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#7c96b4" stop-opacity="0.16"/>
      <stop offset="65%" stop-color="#586c84" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#2a3444" stop-opacity="0"/>
    </radialGradient>
{surface_grad}
  </defs>

  <style>
    /* Eerie Moonlight Shimmer (synced with primary 83s moon-occluding cloud bank) */
    @keyframes moonPulse {{
      0%, 14% {{ opacity: 0.91; transform: scale(1.045); }}
      34% {{ opacity: 0.42; transform: scale(0.95); }}
      48% {{ opacity: 0.28; transform: scale(0.92); }}
      64% {{ opacity: 0.78; transform: scale(1.02); }}
      82%, 100% {{ opacity: 0.91; transform: scale(1.045); }}
    }}
    @keyframes moonRaysOcclusion {{
      0%, 16% {{ opacity: 0.96; }}
      38% {{ opacity: 0.48; }}
      49% {{ opacity: 0.34; }}
      66% {{ opacity: 0.88; }}
      100% {{ opacity: 0.96; }}
    }}
    @keyframes rayDriftA {{
      0%, 100% {{ opacity: 0.42; transform: translateX(0px) skewX(0deg); }}
      45% {{ opacity: 0.85; transform: translateX(14px) skewX(1.2deg); }}
      75% {{ opacity: 0.52; transform: translateX(-8px) skewX(-0.8deg); }}
    }}
    @keyframes rayDriftB {{
      0%, 100% {{ opacity: 0.35; transform: translateX(0px); }}
      35% {{ opacity: 0.78; transform: translateX(-12px); }}
      70% {{ opacity: 0.48; transform: translateX(10px); }}
    }}
    @keyframes mistDrift {{
      0%, 100% {{ transform: translateX(-28px); opacity: 0.45; }}
      50% {{ transform: translateX(34px); opacity: 0.78; }}
    }}
    .moon-halo {{ transform-origin: 495px 168px; animation: moonPulse 83s ease-in-out infinite -19s; }}
    .moon-rays-wrap {{ animation: moonRaysOcclusion 83s ease-in-out infinite -19s; }}
    .ray-a {{ transform-origin: 495px 168px; animation: rayDriftA 19s ease-in-out infinite -4.7s; }}
    .ray-b {{ animation: rayDriftB 29s ease-in-out infinite -11.3s; }}
    .ray-c {{ transform-origin: 495px 168px; animation: rayDriftA 37s ease-in-out infinite reverse -16.1s; }}
    .mist-veil {{ animation: mistDrift 31s ease-in-out infinite -7s; }}
    .mist-veil-2 {{ animation: mistDrift 37s ease-in-out infinite -19s; }}

    /* Drifting Mordor Storm Clouds (coprime cycles covering and uncovering the moon) */
    @keyframes cloudHighDrift {{
      0% {{ transform: translateX(-460px); opacity: 0; }}
      10% {{ opacity: 0.72; }}
      88% {{ opacity: 0.72; }}
      100% {{ transform: translateX(1420px); opacity: 0; }}
    }}
    @keyframes cloudMoonCoverA {{
      0% {{ transform: translateX(-340px); opacity: 0; }}
      12% {{ opacity: 0.92; }}
      46% {{ transform: translateX(35px); opacity: 0.96; }}
      84% {{ opacity: 0.88; }}
      100% {{ transform: translateX(520px); opacity: 0; }}
    }}
    @keyframes cloudMoonCoverB {{
      0% {{ transform: translateX(-420px); opacity: 0; }}
      14% {{ opacity: 0.78; }}
      52% {{ transform: translateX(40px); opacity: 0.84; }}
      86% {{ opacity: 0.72; }}
      100% {{ transform: translateX(580px); opacity: 0; }}
    }}
    @keyframes cloudMidStrata {{
      0% {{ transform: translateX(-380px); opacity: 0; }}
      12% {{ opacity: 0.60; }}
      86% {{ opacity: 0.60; }}
      100% {{ transform: translateX(1380px); opacity: 0; }}
    }}
    .cloud-high-1 {{ animation: cloudHighDrift 149s linear infinite -23s; }}
    .cloud-high-2 {{ animation: cloudHighDrift 173s linear infinite -61s; }}
    .cloud-moon-a {{ animation: cloudMoonCoverA 83s linear infinite -19s; }}
    .cloud-moon-b {{ animation: cloudMoonCoverB 127s linear infinite -41s; }}
    .cloud-mid-1 {{ animation: cloudMidStrata 109s linear infinite -29s; }}
    .cloud-mid-2 {{ animation: cloudMidStrata 131s linear infinite -47s; }}

    /* Subtle Slow-Rising Mount Doom Volcanic Ash Plume (drifting up-left with painted smoke) and Sky Ash Flakes */
    @keyframes ashRiseA {{
      0% {{ transform: translate(0px, 0px) scale(0.72); opacity: 0; }}
      18% {{ opacity: 0.72; }}
      50% {{ transform: translate(-28px, -68px) scale(1.38); opacity: 0.56; }}
      80% {{ transform: translate(-58px, -128px) scale(1.92); opacity: 0.26; }}
      100% {{ transform: translate(-82px, -172px) scale(2.30); opacity: 0; }}
    }}
    @keyframes ashRiseB {{
      0% {{ transform: translate(0px, 0px) scale(0.68); opacity: 0; }}
      20% {{ opacity: 0.65; }}
      52% {{ transform: translate(-18px, -64px) scale(1.32); opacity: 0.48; }}
      82% {{ transform: translate(-48px, -122px) scale(1.85); opacity: 0.22; }}
      100% {{ transform: translate(-72px, -165px) scale(2.22); opacity: 0; }}
    }}
    @keyframes ashFlakeA {{
      0% {{ transform: translate(0px, 0px) scale(0.8); opacity: 0; }}
      16% {{ opacity: 0.42; }}
      52% {{ transform: translate(-36px, 54px) scale(1.0); opacity: 0.36; }}
      84% {{ opacity: 0.22; }}
      100% {{ transform: translate(-78px, 118px) scale(0.75); opacity: 0; }}
    }}
    @keyframes ashFlakeB {{
      0% {{ transform: translate(0px, 0px) scale(0.75); opacity: 0; }}
      18% {{ opacity: 0.38; }}
      50% {{ transform: translate(-24px, 46px) scale(0.95); opacity: 0.32; }}
      82% {{ opacity: 0.18; }}
      100% {{ transform: translate(-62px, 104px) scale(0.7); opacity: 0; }}
    }}
    .ash-a {{ animation: ashRiseA 23s ease-out infinite; }}
    .ash-b {{ animation: ashRiseB 29s ease-out infinite; }}
    .flake-a {{ animation: ashFlakeA 23s linear infinite; }}
    .flake-b {{ animation: ashFlakeB 29s linear infinite; }}

    /* Mount Doom Caldera, Breathing Magma Cracks and Oozing Lava */
    @keyframes calderaBreathe {{
      0%, 100% {{ opacity: 0.48; transform: scale(0.96); }}
      30% {{ opacity: 0.85; transform: scale(1.05); }}
      55% {{ opacity: 0.62; transform: scale(1.00); }}
      78% {{ opacity: 0.96; transform: scale(1.08); }}
    }}
    @keyframes crackFlicker1 {{
      0%, 16%, 100% {{ opacity: 0.14; }}
      32% {{ opacity: {crack_hi[0]:.2f}; }}
      48% {{ opacity: 0.20; }}
      68% {{ opacity: {crack_hi[1]:.2f}; }}
      84% {{ opacity: 0.14; }}
    }}
    @keyframes crackFlicker2 {{
      0%, 24%, 100% {{ opacity: 0.12; }}
      42% {{ opacity: {crack_hi[3]:.2f}; }}
      58% {{ opacity: 0.18; }}
      76% {{ opacity: {crack_hi[4]:.2f}; }}
      92% {{ opacity: 0.12; }}
    }}
    @keyframes crackFlicker3 {{
      0%, 14%, 100% {{ opacity: 0.10; }}
      30% {{ opacity: {crack_hi[6]:.2f}; }}
      46% {{ opacity: 0.16; }}
      66% {{ opacity: {crack_hi[7]:.2f}; }}
      84% {{ opacity: 0.10; }}
    }}
    @keyframes lavaOoze1 {{
      from {{ stroke-dashoffset: 180; }}
      to {{ stroke-dashoffset: 0; }}
    }}
    @keyframes lavaOoze2 {{
      from {{ stroke-dashoffset: 140; }}
      to {{ stroke-dashoffset: 0; }}
    }}
    .caldera-glow-1 {{ transform-origin: 278px 242px; animation: calderaBreathe 8.3s ease-in-out infinite -1.1s; }}
    .caldera-glow-2 {{ transform-origin: 282px 252px; animation: calderaBreathe 5.3s ease-in-out infinite -2.3s; }}
    .crack-1 {{ animation: crackFlicker1 9.7s ease-in-out infinite -1.7s; }}
    .crack-2 {{ animation: crackFlicker2 11.3s ease-in-out infinite -3.1s; }}
    .crack-3 {{ animation: crackFlicker3 13.7s ease-in-out infinite -5.9s; }}
    .crack-4 {{ animation: crackFlicker1 17.3s ease-in-out infinite -4.2s; }}
    .lava-stream-1 {{ stroke-dasharray: 12 34 8 42 10 74; animation: lavaOoze1 19s linear infinite -5.3s; }}
    .lava-stream-2 {{ stroke-dasharray: 10 32 6 38 8 46; animation: lavaOoze2 23s linear infinite -11.7s; }}
    .lava-stream-3 {{ stroke-dasharray: 8 36 6 40 8 42; animation: lavaOoze2 29s linear infinite -17.2s; }}

    /* Eye of Sauron and Wide, Ground-Locked Volumetric Searchlight Sweep (53s cycle, ~50% visible, 33deg arc across plains) */
    @keyframes eyeCoronaPulse {{
      0%, 100% {{ opacity: 0.76; transform: scale(0.95); }}
      40% {{ opacity: 1; transform: scale(1.07); }}
      70% {{ opacity: 0.84; transform: scale(1.01); }}
    }}
    @keyframes pupilBreathe {{
      0%, 100% {{ transform: scaleX(1) scaleY(1); }}
      50% {{ transform: scaleX(0.76) scaleY(1.05); }}
    }}
    @keyframes pupilGaze {{
      0%, 34% {{ transform: translateX(2.4px); }}
      42% {{ transform: translateX(1.8px); }}
      62% {{ transform: translateX(-3.2px); }}
      71% {{ transform: translateX(-1.4px); }}
      81% {{ transform: translateX(1.6px); }}
      88%, 100% {{ transform: translateX(2.4px); }}
    }}
    @keyframes eyeSweep {{
      0%, 34% {{ opacity: 0; transform: rotate(-22deg); }}
      42% {{ opacity: {beam_peaks[0]:.2f}; transform: rotate(-18deg); }}
      62% {{ opacity: {beam_peaks[1]:.2f}; transform: rotate(11deg); }}
      71% {{ opacity: {beam_peaks[2]:.2f}; transform: rotate(4deg); }}
      81% {{ opacity: {beam_peaks[3]:.2f}; transform: rotate(-15deg); }}
      88%, 100% {{ opacity: 0; transform: rotate(-22deg); }}
    }}
    @keyframes groundPoolSweep {{
      0%, 34% {{ opacity: 0; transform: translate(809px, 602px) scale(0.82); }}
      42% {{ opacity: {pool_peaks[0]:.2f}; transform: translate(765px, 604px) scale(0.92); }}
      62% {{ opacity: {pool_peaks[1]:.2f}; transform: translate(219px, 602px) scale(1.26); }}
      71% {{ opacity: {pool_peaks[2]:.2f}; transform: translate(415px, 602px) scale(1.12); }}
      81% {{ opacity: {pool_peaks[3]:.2f}; transform: translate(729px, 604px) scale(0.94); }}
      88%, 100% {{ opacity: 0; transform: translate(809px, 602px) scale(0.82); }}
    }}
    .eye-corona {{ transform-origin: 1054px 122px; animation: eyeCoronaPulse 6.7s ease-in-out infinite -1.7s; }}
    .eye-pupil-gaze {{ animation: pupilGaze 53s ease-in-out infinite -20s; }}
    .eye-pupil {{ transform-origin: 1054px 122px; animation: pupilBreathe 7.1s ease-in-out infinite -2.4s; }}
    .eye-beam {{ transform-origin: 1054px 122px; animation: eyeSweep 53s ease-in-out infinite -20s; }}
    .beam-pool {{ animation: groundPoolSweep 53s ease-in-out infinite -20s; }}

    /* Floating Embers (mid-rise S-curve wind sway) */
    @keyframes emberRise1 {{
      0% {{ transform: translate(0px, 0px) scale(0.7); opacity: 0; }}
      15% {{ opacity: 0.85; }}
      38% {{ transform: translate(-14px, -38px) scale(0.62); }}
      72% {{ transform: translate(-6px, -78px) scale(0.46); opacity: 0.48; }}
      100% {{ transform: translate(-26px, -112px) scale(0.28); opacity: 0; }}
    }}
    @keyframes emberRise2 {{
      0% {{ transform: translate(0px, 0px) scale(0.6); opacity: 0; }}
      20% {{ opacity: 0.75; }}
      42% {{ transform: translate(12px, -34px) scale(0.54); }}
      76% {{ transform: translate(4px, -70px) scale(0.38); opacity: 0.36; }}
      100% {{ transform: translate(20px, -96px) scale(0.24); opacity: 0; }}
    }}
    @keyframes emberRise3 {{
      0% {{ transform: translate(0px, 0px) scale(0.8); opacity: 0; }}
      18% {{ opacity: 0.90; }}
      44% {{ transform: translate(8px, -46px) scale(0.66); }}
      75% {{ transform: translate(-14px, -92px) scale(0.42); opacity: 0.42; }}
      100% {{ transform: translate(-8px, -126px) scale(0.20); opacity: 0; }}
    }}
    .ember-e1 {{ transform-box: fill-box; transform-origin: center; animation: emberRise1 11.3s ease-out infinite; }}
    .ember-e2 {{ transform-box: fill-box; transform-origin: center; animation: emberRise2 14.9s ease-out infinite; }}
    .ember-e3 {{ transform-box: fill-box; transform-origin: center; animation: emberRise3 13.1s ease-out infinite; }}

    /* Orc Patrol Animations */
    @keyframes orcBob {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-0.85px); }}
    }}
    @keyframes torchBob {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-1.05px); }}
    }}
    @keyframes bannerWave {{
      0%, 100% {{ transform: skewX(0deg) scaleX(1); }}
      50% {{ transform: skewX(-8deg) scaleX(0.92); }}
    }}
    @keyframes torchFlicker {{
      0%, 100% {{ opacity: 0.65; transform: scale(0.92); }}
      35% {{ opacity: 1; transform: scale(1.08); }}
      65% {{ opacity: 0.74; transform: scale(0.96); }}
    }}
    @keyframes patrolAMarch {{
      0%, 14% {{ transform: translate(240px, 578px); opacity: 0.95; }}
      82% {{ transform: translate(620px, 594px); opacity: 0.95; }}
      92% {{ transform: translate(642px, 595px); opacity: 0; }}
      95% {{ transform: translate(240px, 578px); opacity: 0; }}
      100% {{ transform: translate(240px, 578px); opacity: 0.95; }}
    }}
    @keyframes patrolBMarch {{
      0% {{ transform: translate(765px, 524px); opacity: 0; }}
      8% {{ opacity: 0.78; }}
      88% {{ opacity: 0.78; }}
      100% {{ transform: translate(430px, 512px); opacity: 0; }}
    }}
    .orc-bob {{ animation: orcBob 1.37s ease-in-out infinite; }}
    .torch-bob {{ animation: torchBob 0.73s ease-in-out infinite; }}
    .banner-wave {{ transform-box: fill-box; transform-origin: right center; animation: bannerWave 2.71s ease-in-out infinite -0.6s; }}
    .torch-flicker {{ transform-box: fill-box; transform-origin: center; animation: torchFlicker 2.11s ease-in-out infinite; }}
    .torch-flicker-2 {{ transform-box: fill-box; transform-origin: center; animation: torchFlicker 2.69s ease-in-out infinite -0.9s; }}
    .patrol-a-march {{ animation: patrolAMarch 79s linear infinite -23s; }}
    .patrol-b-march {{ animation: patrolBMarch 47s linear infinite -23s; }}
    {patrol_c_css}
    {patrol_a_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .moon-halo {{ opacity: 0.82; transform: scale(1); }}
      .moon-rays-wrap {{ opacity: 0.85; }}
      .cloud-high-1 {{ transform: translateX(220px); opacity: 0.55; }}
      .cloud-high-2 {{ transform: translateX(880px); opacity: 0.50; }}
      .cloud-moon-a {{ transform: translateX(-150px); opacity: 0.75; }}
      .cloud-moon-b {{ transform: translateX(210px); opacity: 0.60; }}
      .cloud-mid-1 {{ transform: translateX(180px); opacity: 0.45; }}
      .cloud-mid-2 {{ transform: translateX(760px); opacity: 0.42; }}
      .ash-a, .ash-b {{ opacity: 0.36; transform: translate(-24px, -55px) scale(1.25); }}
      .flake-a, .flake-b {{ opacity: 0.24; transform: none; }}
      .crack-1, .crack-2, .crack-3, .crack-4 {{ opacity: {crack_rm:.2f}; }}
      .ember-e1, .ember-e2, .ember-e3 {{ opacity: 0; }}
      .eye-beam {{ opacity: {beam_rm:.2f}; transform: rotate(-4deg); }}
      .beam-pool {{ opacity: {pool_rm:.2f}; transform: translate(571px, 602px); }}
      .patrol-a-march {{ transform: translate(420px, 614px); opacity: 0.9; }}
      {patrol_a_rm}
      .patrol-b-march {{ transform: translate(600px, 518px); opacity: 0.75; }}{patrol_c_rm}
    }}
  </style>

  <!-- Deep obsidian base fill -->
  <rect width="1344" height="756" fill="#0d0b0e"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Film Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"/>

    <!-- 2. Eerie Moonlight Halo and Streaming Volumetric God-Rays -->
    <g id="moonlight-fx" class="moon-rays-wrap" style="mix-blend-mode:screen">
      <circle cx="495" cy="168" r="145" fill="url(#moonHaloGrad)" class="moon-halo"/>
      <g filter="url(#blurSoft)">
        <polygon points="462,188 532,195 660,590 485,595" fill="url(#moonRay1)" class="ray-a"/>
        <polygon points="485,180 545,188 795,565 655,580" fill="url(#moonRay1)" class="ray-b"/>
        <polygon points="445,192 490,196 420,575 290,560" fill="url(#moonRay2)" class="ray-c"/>
        <g opacity="0.65">
          <polygon points="512,186 558,194 915,525 815,545" fill="url(#moonRay1)" class="ray-b" style="animation-duration:31s;animation-delay:-21s"/>
        </g>
      </g>
    </g>

    <!-- 2b. Drifting Storm Clouds (passing in front of the moon, behind Barad-dur; filters on static inner groups) -->
    <g id="storm-clouds-fx" mask="url(#cloudSkyMask)">
      <!-- High-altitude brooding storm stratus -->
      <g class="cloud-high-1">
        <g filter="url(#cloudBillowA)">
          <ellipse cx="140" cy="68" rx="280" ry="74" fill="url(#stormCloudVeil)"/>
          <ellipse cx="320" cy="96" rx="220" ry="58" fill="url(#stormCloudDark)" opacity="0.85"/>
          <ellipse cx="40" cy="112" rx="190" ry="48" fill="url(#stormCloudVeil)" opacity="0.78"/>
        </g>
      </g>
      <g class="cloud-high-2">
        <g filter="url(#cloudBillowB)">
          <ellipse cx="120" cy="86" rx="290" ry="68" fill="url(#stormCloudVeil)"/>
          <ellipse cx="290" cy="58" rx="215" ry="54" fill="url(#stormCloudDark)" opacity="0.82"/>
        </g>
      </g>

      <!-- Primary Moon-Occluding Storm Bank (83s cycle) -->
      <g class="cloud-moon-a">
        <g filter="url(#cloudBillowA)">
          <ellipse cx="430" cy="162" rx="155" ry="64" fill="url(#stormCloudDark)"/>
          <ellipse cx="505" cy="148" rx="125" ry="56" fill="url(#stormCloudDark)" opacity="0.96"/>
          <ellipse cx="480" cy="192" rx="145" ry="48" fill="url(#stormCloudDark)" opacity="0.94"/>
          <ellipse cx="375" cy="186" rx="115" ry="42" fill="url(#stormCloudVeil)" opacity="0.88"/>
          <ellipse cx="585" cy="176" rx="120" ry="44" fill="url(#stormCloudVeil)" opacity="0.82"/>
        </g>
      </g>

      <!-- Secondary Moon-Veiling Wisp (127s coprime cycle) -->
      <g class="cloud-moon-b">
        <g filter="url(#cloudBillowB)">
          <ellipse cx="455" cy="144" rx="150" ry="50" fill="url(#stormCloudVeil)"/>
          <ellipse cx="540" cy="178" rx="135" ry="44" fill="url(#stormCloudDark)" opacity="0.82"/>
          <ellipse cx="390" cy="170" rx="110" ry="38" fill="url(#stormCloudVeil)" opacity="0.76"/>
        </g>
      </g>

      <!-- Moonlit Silver-Lining Rim Glow (subtle backlit tendrils ONLY as clouds cross the moon) -->
      <g mask="url(#moonBacklightMask)" style="mix-blend-mode:screen">
        <g class="cloud-moon-a">
          <g filter="url(#cloudWispLight)">
            <ellipse cx="455" cy="156" rx="135" ry="48" fill="url(#stormCloudSilver)"/>
            <ellipse cx="525" cy="182" rx="115" ry="38" fill="url(#stormCloudSilver)" opacity="0.8"/>
          </g>
        </g>
        <g class="cloud-moon-b">
          <g filter="url(#cloudWispLight)">
            <ellipse cx="485" cy="162" rx="130" ry="40" fill="url(#stormCloudSilver)" opacity="0.68"/>
          </g>
        </g>
      </g>

      <!-- Mid-sky drifting ash & cloud wisps -->
      <g class="cloud-mid-1">
        <g filter="url(#cloudWispLight)">
          <ellipse cx="140" cy="276" rx="280" ry="54" fill="url(#stormCloudVeil)"/>
          <ellipse cx="310" cy="308" rx="220" ry="42" fill="url(#stormCloudVeil)" opacity="0.75"/>
        </g>
      </g>
      <g class="cloud-mid-2">
        <g filter="url(#cloudWispLight)">
          <ellipse cx="160" cy="252" rx="260" ry="48" fill="url(#stormCloudVeil)"/>
          <ellipse cx="340" cy="290" rx="210" ry="38" fill="url(#stormCloudVeil)" opacity="0.72"/>
        </g>
      </g>
    </g>

    <!-- 3. Drifting Atmospheric Valley Mist (soft radial gradient, no heavy blur) -->
    <g id="valley-mist" style="mix-blend-mode:screen">
      <ellipse cx="640" cy="495" rx="340" ry="44" fill="url(#mistGrad)" class="mist-veil"/>
      <ellipse cx="480" cy="545" rx="260" ry="32" fill="url(#mistGrad)" class="mist-veil-2"/>
    </g>

    <!-- 3b. Faint Slow-Rising Volcanic Ash Plume from Mount Doom Caldera -->
    <g id="volcanic-ash" opacity="{ash_opacity}">
      {ash_xml}
    </g>

    <!-- 4. Mount Doom: Pulsing Caldera, Breathing Magma Cracks and Natural Lava Veins -->
    <g id="mount-doom-fx" style="mix-blend-mode:screen">
      <ellipse cx="278" cy="242" rx="76" ry="54" fill="url(#calderaGlow)" class="caldera-glow-1"/>
      <ellipse cx="282" cy="252" rx="34" ry="22" fill="url(#calderaCoreGlow)" class="caldera-glow-2"/>

      <!-- Main right-flank painted lava vein (irregular jittered polyline) -->
      <path d="M 284 252 L 289 264 L 292 276 L 301 288 L 308 302 L 319 314 L 328 328 L 338 342 L 341 356 L 335 370 L 328 384"
            fill="none" stroke="#d92a06" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" opacity="0.26" filter="url(#blurGlow)"/>
      <path d="M 284 252 L 289 264 L 292 276 L 301 288 L 308 302 L 319 314 L 328 328 L 338 342 L 341 356 L 335 370 L 328 384"
            fill="none" stroke="url(#lavaFlowGrad)" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" class="lava-stream-1"/>

      <!-- Short upper-caldera trickle -->
      <path d="M 276 254 L 270 268 L 265 280 L 258 294"
            fill="none" stroke="#cc2406" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.22" filter="url(#blurGlow)"/>
      <path d="M 276 254 L 270 268 L 265 280 L 258 294"
            fill="none" stroke="url(#lavaFlowGrad)" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round" class="lava-stream-2"/>

      <!-- Far-left ridge lava seep -->
      <path d="M 212 296 L 202 310 L 194 322 L 182 336 L 174 348 L 164 362 L 154 374 L 146 388"
            fill="none" stroke="#c82206" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.22" filter="url(#blurGlow)"/>
      <path d="M 212 296 L 202 310 L 194 322 L 182 336 L 174 348 L 164 362 L 154 374 L 146 388"
            fill="none" stroke="url(#lavaFlowGrad)" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round" class="lava-stream-3"/>

      <!-- Breathing internal magma cracks through basalt rock -->
      <g class="crack-1">
        <path d="M 192 318 L 176 340 L 164 352 L 154 374" fill="none" stroke="#e83008" stroke-width="4" stroke-linecap="round" filter="url(#blurGlow)"/>
        <path d="M 192 318 L 176 340 L 164 352 L 154 374" fill="none" stroke="#ff9a36" stroke-width="1.2" stroke-linecap="round"/>
      </g>
      <g class="crack-2">
        <path d="M 314 316 L 328 334 L 340 348 L 336 368" fill="none" stroke="#e8340a" stroke-width="4.2" stroke-linecap="round" filter="url(#blurGlow)"/>
        <path d="M 314 316 L 328 334 L 340 348 L 336 368" fill="none" stroke="#ffa842" stroke-width="1.3" stroke-linecap="round"/>
      </g>
      <g class="crack-3">
        <path d="M 278 416 L 266 430 L 252 442" fill="none" stroke="#e02c08" stroke-width="3.8" stroke-linecap="round" filter="url(#blurGlow)"/>
        <path d="M 278 416 L 266 430 L 252 442" fill="none" stroke="#ff9430" stroke-width="1.15" stroke-linecap="round"/>
      </g>
      <g class="crack-4">
        <path d="M 244 334 L 236 356 L 222 374" fill="none" stroke="#d82806" stroke-width="3.5" stroke-linecap="round" filter="url(#blurGlow)"/>
        <path d="M 244 334 L 236 356 L 222 374" fill="none" stroke="#ff8c28" stroke-width="1.1" stroke-linecap="round"/>
      </g>
      <g class="crack-2" style="animation-delay:-5.5s">
        <path d="M 358 362 L 372 384 L 388 398" fill="none" stroke="#d42406" stroke-width="3.5" stroke-linecap="round" filter="url(#blurGlow)"/>
        <path d="M 358 362 L 372 384 L 388 398" fill="none" stroke="#ff8424" stroke-width="1.1" stroke-linecap="round"/>
      </g>
    </g>

    <!-- 5. Barad-dur: Sweeping Eye of Sauron Volumetric Beam and Ground Illumination -->
    <g id="eye-sweep-fx" style="mix-blend-mode:screen">
      <ellipse cx="0" cy="0" rx="145" ry="38" fill="url(#beamGroundPool)" class="beam-pool"/>
      <g class="eye-beam">
        <polygon points="1054,122 300,596 476,800" fill="url(#eyeBeamWide)" filter="url(#blurSoft)"/>
        <polygon points="1054,122 354,659 422,737" fill="url(#eyeBeamCore)" filter="url(#blurMed)"/>
      </g>
    </g>

    <!-- 6. Barad-dur: The Great Eye of Sauron between the Twin Horns (1054, 122) -->
    <g id="eye-of-sauron">
      <g class="eye-corona" style="mix-blend-mode:screen">
        <ellipse cx="1054" cy="122" rx="76" ry="52" fill="url(#eyeCorona)"/>
        <ellipse cx="1054" cy="122" rx="40" ry="26" fill="url(#eyeCorona)"/>
        <path d="M 1018 122 Q 1054 96 1090 122 Q 1054 148 1018 122 Z" fill="url(#eyeIris)" filter="url(#blurTight)"/>
        <path d="M 1026 122 Q 1054 103 1082 122 Q 1054 141 1026 122 Z" fill="#ffd970" opacity="0.55" filter="url(#blurTight)"/>
      </g>
      <g class="eye-pupil-gaze">
        <g class="eye-pupil">
          <path d="M 1054 106 Q 1058.5 122 1054 138 Q 1049.5 122 1054 106 Z" fill="#090404" opacity="0.94"/>
          <path d="M 1054 108 Q 1056.5 122 1054 136 Q 1051.5 122 1054 108 Z" fill="#000000"/>
        </g>
      </g>
    </g>

    <!-- 7. Tiny Floating Volcanic Embers -->
    <g id="embers">
      {embers_xml}
    </g>

    <!-- 8. Tiny Orc Patrols Forming Up and Marching Across the Middle-Bottom Plains -->
    {orc_group}
  </g>

  <!-- 9. Surface-specific edge glaze / Home bottom fade -->
  {extra_fade}
</svg>
"""


def main() -> int:
    if not SRC_IMG.is_file():
        print(f"ERROR: Missing source matte painting: {SRC_IMG}", file=sys.stderr)
        return 1

    if not check_wcag(THEME_DARK):
        print("ERROR: WCAG contrast check failed!", file=sys.stderr)
        return 1

    THEMES_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    theme_path = THEMES_DIR / "mordor-dark.json"
    theme_json = json.dumps(THEME_DARK, indent=2) + "\n"
    theme_path.write_text(theme_json, encoding="utf-8")
    assert len(theme_json.encode("utf-8")) <= 64 * 1024
    print(f"Wrote {theme_path.relative_to(ROOT)} ({len(theme_json.encode('utf-8')):,} bytes)")

    b64_img = base64.b64encode(SRC_IMG.read_bytes()).decode("ascii")
    for mode, fname in [("chat", "mordor-chat.svg"), ("home", "mordor-home.svg")]:
        svg = render_svg(b64_img, mode)
        out_path = ASSETS_DIR / fname
        out_path.write_text(svg, encoding="utf-8")
        sz = out_path.stat().st_size
        assert sz <= SVG_BUDGET_BYTES, f"{fname} exceeds {SVG_BUDGET_BYTES} bytes: {sz}"
        assert "<!DOCTYPE" not in svg and "<script" not in svg.lower()
        assert "prefers-reduced-motion" in svg
        root = ET.fromstring(svg)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        print(f"Wrote {out_path.relative_to(ROOT)} ({sz:,} bytes / {sz / 1024:.1f} KiB) - XML OK")

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
