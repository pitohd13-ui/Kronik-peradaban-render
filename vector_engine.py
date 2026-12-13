import os
import math
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
import cairosvg


def _build_defs() -> str:
    return """
    <defs>
      <radialGradient id="bgRoom" cx="50%" cy="35%" r="75%">
        <stop offset="0%" stop-color="#1e2631"/>
        <stop offset="60%" stop-color="#10151c"/>
        <stop offset="100%" stop-color="#07090d"/>
      </radialGradient>

      <linearGradient id="skyNight" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#060913"/>
        <stop offset="55%" stop-color="#131c2e"/>
        <stop offset="100%" stop-color="#291d1e"/>
      </linearGradient>

      <linearGradient id="skyDawn" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#0f172a"/>
        <stop offset="60%" stop-color="#334155"/>
        <stop offset="100%" stop-color="#7c2d12"/>
      </linearGradient>

      <linearGradient id="spotCone" x1="50%" y1="0%" x2="50%" y2="100%">
        <stop offset="0%" stop-color="#ffd98e" stop-opacity="0.28"/>
        <stop offset="65%" stop-color="#ffd98e" stop-opacity="0.06"/>
        <stop offset="100%" stop-color="#ffd98e" stop-opacity="0.0"/>
      </linearGradient>

      <linearGradient id="coatGrad" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#232d26"/>
        <stop offset="55%" stop-color="#344238"/>
        <stop offset="100%" stop-color="#1a221c"/>
      </linearGradient>

      <linearGradient id="blackUniform" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#111216"/>
        <stop offset="55%" stop-color="#22252c"/>
        <stop offset="100%" stop-color="#090a0d"/>
      </linearGradient>

      <linearGradient id="suitGrad" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#1e293b"/>
        <stop offset="55%" stop-color="#334155"/>
        <stop offset="100%" stop-color="#0f172a"/>
      </linearGradient>

      <linearGradient id="trouserGrad" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#181f1a"/>
        <stop offset="50%" stop-color="#27312a"/>
        <stop offset="100%" stop-color="#121714"/>
      </linearGradient>

      <linearGradient id="bootGrad" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#3f3f46"/>
        <stop offset="45%" stop-color="#18181b"/>
        <stop offset="100%" stop-color="#09090b"/>
      </linearGradient>

      <linearGradient id="skinGrad" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#c69674"/>
        <stop offset="70%" stop-color="#e0b18e"/>
        <stop offset="100%" stop-color="#a87958"/>
      </linearGradient>

      <linearGradient id="goldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#fff0a8"/>
        <stop offset="50%" stop-color="#d4a037"/>
        <stop offset="100%" stop-color="#7d5814"/>
      </linearGradient>

      <linearGradient id="holoMap" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.38"/>
        <stop offset="100%" stop-color="#0284c7" stop-opacity="0.08"/>
      </linearGradient>

      <radialGradient id="muzzleGlow" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#ffffff" stop-opacity="1.0"/>
        <stop offset="35%" stop-color="#facc15" stop-opacity="0.85"/>
        <stop offset="70%" stop-color="#ea580c" stop-opacity="0.4"/>
        <stop offset="100%" stop-color="#ea580c" stop-opacity="0.0"/>
      </radialGradient>

      <radialGradient id="floorShadow" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#000000" stop-opacity="0.8"/>
        <stop offset="100%" stop-color="#000000" stop-opacity="0.0"/>
      </radialGradient>
    </defs>
    """


def _render_character_svg(
    x: float,
    y: float,
    facing: int = 1,
    t: float = 0.0,
    role: str = "general",
    shoulder_deg: float = -35.0,
    elbow_deg: float = -20.0,
    stride_phase: float = 0.0,
    scale_char: float = 1.0,
) -> str:
    is_sil = role == "hitler_silhouette"
    breath_y = math.sin(t * 2.8) * 2.2
    head_nod = math.sin(t * 4.2 + (0.0 if role in ("general", "hitler_silhouette") else 1.5)) * 3.0
    jaw_talk = abs(math.sin(t * 11.0)) * 2.5 if role in ("general", "banker") else 0.0

    if stride_phase != 0.0:
        l_thigh = math.sin(stride_phase) * 24.0
        l_knee = max(0.0, -math.cos(stride_phase) * 28.0)
        r_thigh = math.sin(stride_phase + math.pi) * 24.0
        r_knee = max(0.0, -math.cos(stride_phase + math.pi) * 28.0)
    else:
        sway = math.sin(t * 1.4) * 1.5
        l_thigh, l_knee = -5.0 + sway, 4.0
        r_thigh, r_knee = 6.0 - sway, -3.0

    back_arm_deg = 10.0 + math.sin(t * 2.0) * 3.0

    if is_sil:
        coat_fill = "#07080c"
        trouser_fill = "#07080c"
        boot_fill = "#040507"
        skin_fill = "#07080c"
        stroke_col = "#eab308"
        stroke_w = "1.2"
    else:
        coat_fill = {
            "general": "url(#coatGrad)",
            "panzer_radio": "url(#blackUniform)",
            "infantry": "url(#coatGrad)",
            "banker": "url(#suitGrad)",
        }.get(role, "url(#coatGrad)")
        trouser_fill = "url(#blackUniform)" if role in ("panzer_radio", "banker") else "url(#trouserGrad)"
        boot_fill = "url(#bootGrad)"
        skin_fill = "url(#skinGrad)"
        stroke_col = "#0d110e"
        stroke_w = "1.5"

    details_svg = ""
    prop_svg = ""
    if not is_sil:
        if role == "general":
            details_svg = """
            <polygon points="-14,-116 -24,-96 -6,-86" fill="#991b1b" stroke="#fcd34d" stroke-width="0.9"/>
            <polygon points="14,-116 24,-96 6,-86" fill="#991b1b" stroke="#fcd34d" stroke-width="0.9"/>
            <rect x="8" y="-82" width="22" height="6" rx="1" fill="#b91c1c" stroke="#fcd34d" stroke-width="0.8"/>
            <circle cx="14" cy="-64" r="4.5" fill="url(#goldGrad)"/>
            <rect x="-40" y="-121" width="22" height="8" rx="3" fill="url(#goldGrad)"/>
            <rect x="18" y="-121" width="22" height="8" rx="3" fill="url(#goldGrad)"/>
            """
            prop_svg = """
            <line x1="4" y1="62" x2="72" y2="52" stroke="#3b2314" stroke-width="4" stroke-linecap="round"/>
            <circle cx="72" cy="52" r="3.2" fill="url(#goldGrad)"/>
            """
        elif role == "panzer_radio":
            details_svg = """
            <polygon points="-14,-116 -24,-96 -6,-86" fill="#18181b" stroke="#ec4899" stroke-width="1.2"/>
            <polygon points="14,-116 24,-96 6,-86" fill="#18181b" stroke="#ec4899" stroke-width="1.2"/>
            """
        elif role == "infantry":
            details_svg = """
            <rect x="-24" y="-34" width="14" height="18" rx="2" fill="#18181b" stroke="#3f3f46" stroke-width="1"/>
            <rect x="10" y="-34" width="14" height="18" rx="2" fill="#18181b" stroke="#3f3f46" stroke-width="1"/>
            """
            prop_svg = """
            <line x1="-22" y1="60" x2="88" y2="42" stroke="#451a03" stroke-width="5" stroke-linecap="round"/>
            <line x1="55" y1="47" x2="112" y2="38" stroke="#52525b" stroke-width="3"/>
            """
        elif role == "banker":
            prop_svg = """
            <rect x="0" y="54" width="38" height="12" rx="3" fill="#f8fafc" stroke="#0284c7" stroke-width="1.5"/>
            """

    if role == "hitler_silhouette":
        headgear_svg = """
        <path d="M-19,-46 C-19,-63 19,-63 19,-46 L14,-44 L-16,-40 Z" fill="#07080c" stroke="#eab308" stroke-width="1.1"/>
        <rect x="9" y="-21" width="7" height="4" fill="#07080c" stroke="#eab308" stroke-width="0.8"/>
        """
    elif role == "panzer_radio":
        headgear_svg = """
        <ellipse cx="0" cy="-52" rx="24" ry="11" fill="#18181b" stroke="#09090b" stroke-width="1.5"/>
        <path d="M-20,-42 C-20,-64 20,-64 20,-42" fill="none" stroke="#27272a" stroke-width="4.5"/>
        <rect x="-22" y="-39" width="11" height="15" rx="4" fill="#3f3f46" stroke="#09090b" stroke-width="1.5"/>
        """
    elif role == "infantry":
        headgear_svg = """
        <path d="M-22,-42 C-22,-64 22,-64 22,-42 L25,-36 L14,-36 L10,-43 L-23,-37 Z"
              fill="#27322a" stroke="#0d110e" stroke-width="1.5"/>
        """
    elif role == "banker":
        headgear_svg = """
        <path d="M-18,-46 C-18,-62 18,-62 18,-46 L14,-44 L-16,-41 Z" fill="#1e293b"/>
        """
    else:
        headgear_svg = """
        <path d="M-26,-56 L28,-62 L23,-47 L-22,-47 Z" fill="#2c3830" stroke="#0d110e" stroke-width="1.5"/>
        <rect x="-21" y="-50" width="43" height="7" fill="#7f1d1d"/>
        <circle cx="14" cy="-54" r="4.5" fill="url(#goldGrad)"/>
        <line x1="-18" y1="-44" x2="21" y2="-44" stroke="url(#goldGrad)" stroke-width="2.5"/>
        <path d="M-4,-44 L34,-40 C30,-34 10,-35 -4,-44 Z" fill="#09090b"/>
        """

    face_features = "" if is_sil else f"""
        <path d="M4,-38 L15,-37" stroke="#271c15" stroke-width="2.5" stroke-linecap="round"/>
        <circle cx="10" cy="-33" r="2.2" fill="#18181b"/>
        <path d="M16,-35 L21,-24 L15,-22" fill="none" stroke="#7c5338" stroke-width="1.8" stroke-linecap="round"/>
        <ellipse cx="11" cy="-15" rx="4.5" ry="{1.2 + jaw_talk:.2f}" fill="#451a1a"/>
        <ellipse cx="-16" cy="-31" rx="4" ry="7" fill="#c69674" stroke="#5c3d28" stroke-width="1"/>
    """

    belt_svg = "" if role == "banker" else f"""
        <line x1="-26" y1="-112" x2="28" y2="-16" stroke="#1c110a" stroke-width="8"/>
        <rect x="-33" y="-22" width="66" height="12" rx="2" fill="#1c110a" stroke="{stroke_col}" stroke-width="1.2"/>
        <rect x="4" y="-23" width="14" height="14" rx="2" fill="url(#goldGrad)"/>
    """

    return f"""
    <g transform="translate({x:.1f}, {y:.1f}) scale({facing * scale_char:.3f}, {scale_char:.3f})">
      <ellipse cx="0" cy="222" rx="68" ry="13" fill="url(#floorShadow)"/>

      <g transform="translate(-12, 12) rotate({l_thigh:.2f})">
        <path d="M-15,0 L15,0 L13,98 L-13,98 Z" fill="{trouser_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
        <g transform="translate(0, 94) rotate({l_knee:.2f})">
          <path d="M-13,0 L13,0 L11,88 L-11,88 Z" fill="{trouser_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
          <path d="M-12,78 L12,78 L14,108 L34,112 C38,113 38,122 32,122 L-14,122 Z"
                fill="{boot_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
          <path d="M-14,118 L35,118 L35,123 L-14,123 Z" fill="#09090b"/>
        </g>
      </g>

      <g transform="translate(12, 12) rotate({r_thigh:.2f})">
        <path d="M-16,0 L16,0 L14,98 L-14,98 Z" fill="{trouser_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
        <g transform="translate(0, 94) rotate({r_knee:.2f})">
          <path d="M-13,0 L13,0 L11,88 L-11,88 Z" fill="{trouser_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
          <path d="M-12,78 L12,78 L15,108 L36,112 C40,113 40,122 33,122 L-14,122 Z"
                fill="{boot_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
          <path d="M-14,118 L36,118 L36,123 L-14,123 Z" fill="#09090b"/>
        </g>
      </g>

      <g transform="translate(0, {breath_y:.2f})">
        <g transform="translate(-26, -106) rotate({back_arm_deg:.2f})">
          <rect x="-10" y="0" width="20" height="62" rx="9" fill="{coat_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
          <rect x="-9" y="56" width="18" height="58" rx="8" fill="{coat_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
          <circle cx="0" cy="116" r="8" fill="{skin_fill}"/>
        </g>

        <path d="M-36,-116 L36,-116 L30,-20 L38,44 L-38,44 L-30,-20 Z"
              fill="{coat_fill}" stroke="{stroke_col}" stroke-width="1.8"/>
        <polygon points="-14,-116 0,-84 14,-116" fill="#090a0f" opacity="{0.2 if is_sil else 1.0}"/>
        <polygon points="-4,-114 4,-114 6,-86 0,-80 -6,-86" fill="#18181b"/>
        {details_svg}
        {belt_svg}

        <g transform="translate(0, -118) rotate({head_nod:.2f})">
          <rect x="-10" y="-18" width="20" height="22" rx="6" fill="{skin_fill}"/>
          <path d="M-18,-46 C-18,-62 18,-62 18,-46 L19,-24 C19,-12 8,-6 0,-6 C-8,-6 -18,-12 -18,-24 Z"
                fill="{skin_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
          {face_features}
          {headgear_svg}
        </g>

        <g transform="translate(24, -104) rotate({shoulder_deg:.2f})">
          <rect x="-11" y="0" width="22" height="62" rx="10" fill="{coat_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
          <g transform="translate(0, 56) rotate({elbow_deg:.2f})">
            <rect x="-9" y="0" width="18" height="56" rx="8" fill="{coat_fill}" stroke="{stroke_col}" stroke-width="{stroke_w}"/>
            <path d="M-7,54 L8,54 L10,68 L-6,68 Z" fill="{skin_fill}" stroke="{stroke_col}" stroke-width="1"/>
            {prop_svg}
          </g>
        </g>
      </g>
    </g>
    """


def _scene_01_bankrupt_weimar(t: float, progress: float) -> str:
    bills = []
    for i in range(18):
        bx = (i * 127 + int(t * 55)) % 1920
        by = (i * 83 + int(t * 140)) % 960
        rot = (i * 35 + int(t * 90)) % 360
        bills.append(
            f'<rect x="{bx}" y="{by}" width="40" height="19" rx="2" '
            f'fill="#6b7280" stroke="#374151" stroke-width="1" '
            f'transform="rotate({rot} {bx+20} {by+9})" opacity="0.65"/>'
        )
    fire_flicker = 18 + math.sin(t * 16.0) * 6
    return f"""
    <rect width="1920" height="1080" fill="#0d1015"/>
    <polygon points="100,965 100,560 340,620 340,540 560,620 560,965" fill="#181c24"/>
    <rect x="200" y="330" width="38" height="250" fill="#181c24"/>
    <rect x="430" y="300" width="42" height="280" fill="#181c24"/>
    <polyline points="680,240 910,300 1110,520 1320,760 1580,895"
              fill="none" stroke="#dc2626" stroke-width="9" stroke-linecap="round"/>
    <polygon points="1595,905 1548,898 1572,862" fill="#dc2626"/>
    <rect x="880" y="885" width="64" height="80" rx="4" fill="#1f2937" stroke="#4b5563" stroke-width="2"/>
    <ellipse cx="912" cy="882" rx="28" ry="{fire_flicker:.1f}" fill="#f97316"/>
    <ellipse cx="912" cy="884" rx="16" ry="{fire_flicker * 0.65:.1f}" fill="#fde047"/>
    <rect x="0" y="965" width="1920" height="115" fill="#07090c"/>
    {''.join(bills)}
    """


def _scene_02_hitler_silhouette(t: float, progress: float) -> str:
    rise = min(1.0, progress * 2.2)
    gesture = -35.0 - rise * 38.0 + math.sin(t * 4.5) * 12.0
    sil_char = _render_character_svg(960, 700, 1, t, "hitler_silhouette", gesture, -25.0)
    crowd = []
    for i in range(24):
        cx = 60 + i * 80
        cy = 995 + (i % 3) * 14
        crowd.append(f'<circle cx="{cx}" cy="{cy}" r="28" fill="#030406"/>')
        crowd.append(f'<ellipse cx="{cx}" cy="{cy+48}" rx="46" ry="34" fill="#030406"/>')
    return f"""
    <rect width="1920" height="1080" fill="#040508"/>
    <polygon points="960,160 1620,1080 300,1080" fill="url(#spotCone)" opacity="{0.45 + rise * 0.55:.2f}"/>
    <circle cx="960" cy="560" r="{190 + rise * 140:.1f}" fill="url(#spotCone)" opacity="0.5"/>
    <g opacity="{rise:.2f}">{sil_char}</g>
    <g transform="translate(960, 685)" opacity="{rise:.2f}">
      <polygon points="-52,0 52,0 42,240 -42,240" fill="#0c0e14" stroke="#334155" stroke-width="2"/>
      <rect x="-62" y="-10" width="124" height="14" rx="3" fill="#1e293b"/>
    </g>
    <rect x="0" y="965" width="1920" height="115" fill="#030406"/>
    {''.join(crowd)}
    """


def _scene_03_versailles_limit(t: float, progress: float) -> str:
    young_off = _render_character_svg(1320, 760, -1, t, "general", -40.0 + math.sin(t * 2.5) * 8.0, -25.0)
    return f"""
    <rect width="1920" height="1080" fill="url(#bgRoom)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#0b0f14"/>
    <g transform="translate(320, 220)">
      <rect x="0" y="0" width="640" height="460" rx="8" fill="#1e293b" stroke="#475569" stroke-width="4"/>
      <line x1="60" y1="90" x2="580" y2="90" stroke="#94a3b8" stroke-width="8"/>
      <line x1="60" y1="150" x2="480" y2="150" stroke="#64748b" stroke-width="6"/>
      <rect x="60" y="210" width="240" height="64" rx="6" fill="none" stroke="#ef4444" stroke-width="5"/>
      <text x="82" y="253" fill="#ef4444" font-family="monospace" font-size="34" font-weight="bold">MAX 100.000</text>
      <rect x="360" y="225" width="150" height="38" rx="8" fill="#334155"/>
      <line x1="340" y1="210" x2="530" y2="280" stroke="#ef4444" stroke-width="7"/>
      <line x1="530" y1="210" x2="340" y2="280" stroke="#ef4444" stroke-width="7"/>
    </g>
    {young_off}
    """


def _scene_04_kazan_secret_base(t: float, progress: float) -> str:
    tank_x = 1020 + progress * 240
    obs = _render_character_svg(440, 760, 1, t, "general", -48.0, -20.0)
    return f"""
    <rect width="1920" height="1080" fill="url(#skyDawn)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#11181c"/>
    <line x1="0" y1="840" x2="1920" y2="840" stroke="#475569" stroke-width="3" stroke-dasharray="16,10"/>
    <g transform="translate({650 + progress * 480:.1f}, 270) rotate(-5)">
      <polygon points="-95,0 85,-10 115,0 85,12 -95,14" fill="#1e293b"/>
      <polygon points="-25,4 30,4 10,28 -35,28" fill="#0f172a"/>
    </g>
    <g transform="translate({tank_x:.1f}, 885)">
      <ellipse cx="0" cy="80" rx="165" ry="16" fill="url(#floorShadow)"/>
      <rect x="-135" y="34" width="270" height="42" rx="18" fill="#09090b" stroke="#3f3f46" stroke-width="3"/>
      <polygon points="-110,34 -75,0 90,0 120,34" fill="#27322a"/>
      <rect x="-50" y="-28" width="110" height="28" rx="6" fill="#344238"/>
      <rect x="60" y="-18" width="95" height="9" fill="#18181b"/>
    </g>
    {obs}
    """


def _scene_05_cardboard_tank_drill(t: float, progress: float) -> str:
    s1 = t * 5.0
    s2 = t * 5.0 + 0.8
    c1 = _render_character_svg(440 + progress * 140, 760, 1, t, "infantry", -22.0, -35.0, s1)
    c2 = _render_character_svg(720 + progress * 140, 760, 1, t, "infantry", -22.0, -35.0, s2)
    mock_x = 1220 + progress * 180
    return f"""
    <rect width="1920" height="1080" fill="url(#bgRoom)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#141815"/>
    <g transform="translate({mock_x:.1f}, 865)">
      <ellipse cx="0" cy="100" rx="170" ry="16" fill="url(#floorShadow)"/>
      <polygon points="-130,65 -105,5 95,5 125,65" fill="#78350f" stroke="#451a03" stroke-width="3"/>
      <rect x="-45" y="-25" width="95" height="30" fill="#92400e" stroke="#451a03" stroke-width="2"/>
      <rect x="-135" y="-14" width="90" height="8" fill="#78350f"/>
      <circle cx="-75" cy="75" r="24" fill="#09090b" stroke="#52525b" stroke-width="4"/>
      <circle cx="75" cy="75" r="24" fill="#09090b" stroke="#52525b" stroke-width="4"/>
    </g>
    {c1}{c2}
    """


def _scene_06_mefo_vault_flow(t: float, progress: float) -> str:
    dash = int(t * 80) % 40
    schacht = _render_character_svg(560, 760, 1, t, "banker", -42.0 + math.sin(t * 2.5) * 10.0, -30.0)
    return f"""
    <rect width="1920" height="1080" fill="url(#bgRoom)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#0b0f14"/>
    <circle cx="320" cy="520" r="190" fill="#1e293b" stroke="#475569" stroke-width="14"/>
    <circle cx="320" cy="520" r="130" fill="#0f172a" stroke="url(#goldGrad)" stroke-width="6"/>
    <g transform="translate(920, 320)">
      <rect x="0" y="0" width="240" height="150" rx="8" fill="#1e293b" stroke="url(#goldGrad)" stroke-width="4"/>
      <text x="36" y="68" fill="#fde047" font-family="monospace" font-size="34" font-weight="bold">MEFO BILL</text>
      <text x="36" y="112" fill="#94a3b8" font-family="monospace" font-size="22">12.000.000.000 RM</text>
      <path d="M245,75 Q410,30 560,180" fill="none" stroke="#facc15" stroke-width="7"
            stroke-dasharray="18,10" stroke-dashoffset="-{dash}"/>
      <polygon points="520,420 520,240 660,280 660,220 790,270 790,420" fill="#334155"/>
    </g>
    {schacht}
    """


def _scene_07_krupp_autobahn(t: float, progress: float) -> str:
    spark = abs(math.sin(t * 14.0))
    truck_x = 1120 + ((t * 240) % 750)
    return f"""
    <rect width="1920" height="1080" fill="#0d1117"/>
    <rect x="40" y="120" width="880" height="845" fill="#161b22" stroke="#30363d" stroke-width="4"/>
    <rect x="260" y="260" width="220" height="260" rx="12" fill="#21262d"/>
    <ellipse cx="370" cy="460" rx="75" ry="30" fill="#f97316" opacity="{0.5 + spark * 0.5:.2f}"/>
    <circle cx="{370 + math.sin(t*9)*45:.1f}" cy="{390 - spark*60:.1f}" r="6" fill="#fde047"/>
    <rect x="960" y="120" width="920" height="845" fill="#111827" stroke="#30363d" stroke-width="4"/>
    <polygon points="1040,965 1340,220 1500,220 1800,965" fill="#1f2937"/>
    <line x1="1420" y1="220" x2="1420" y2="965" stroke="#f8fafc" stroke-width="6" stroke-dasharray="32,24"/>
    <rect x="{truck_x:.1f}" y="680" width="110" height="54" rx="6" fill="#344238" stroke="#94a3b8" stroke-width="2"/>
    <rect x="0" y="965" width="1920" height="115" fill="#07090c"/>
    """


def _scene_08_war_room_doctrine(t: float, progress: float) -> str:
    gen_sh = -42.0 + math.sin(t * 2.2) * 12.0
    gen_el = -28.0 + math.cos(t * 2.5) * 10.0
    salute = max(0.0, math.sin(min(1.0, progress * 2.2) * math.pi))
    off_sh = -15.0 - salute * 85.0
    off_el = -20.0 - salute * 95.0
    dash = int(t * 60) % 40
    c1 = _render_character_svg(470, 760, 1, t, "general", gen_sh, gen_el)
    c2 = _render_character_svg(1450, 760, -1, t, "panzer_radio", off_sh, off_el)
    return f"""
    <rect width="1920" height="1080" fill="url(#bgRoom)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#0b0f14"/>
    <rect x="180" y="160" width="1560" height="620" rx="8" fill="#121822" stroke="#1e293b" stroke-width="3"/>
    <polygon points="895,145 1025,145 1520,1080 400,1080" fill="url(#spotCone)"/>
    <g transform="translate(960, 815)">
      <ellipse cx="0" cy="175" rx="310" ry="22" fill="url(#floorShadow)"/>
      <rect x="-230" y="25" width="22" height="145" fill="#18181b"/>
      <rect x="208" y="25" width="22" height="145" fill="#18181b"/>
      <polygon points="-290,0 290,0 340,42 -340,42" fill="#27272a" stroke="#52525b" stroke-width="2"/>
      <polygon points="-250,4 250,4 285,34 -285,34" fill="url(#holoMap)" stroke="#38bdf8" stroke-width="1.5"/>
      <path d="M-160,24 Q-40,10 90,22" fill="none" stroke="#ef4444" stroke-width="4"
            stroke-dasharray="14,8" stroke-dashoffset="-{dash}"/>
      <polygon points="98,22 82,16 84,28" fill="#ef4444"/>
    </g>
    {c1}{c2}
    """


def _scene_09_radio_vs_flags(t: float, progress: float) -> str:
    wave_r = 25 + ((t * 95) % 130)
    tank_adv = progress * 160
    flag_wave = math.sin(t * 8.0) * 12.0
    return f"""
    <rect width="1920" height="1080" fill="#0b111a"/>
    <rect x="0" y="965" width="1920" height="115" fill="#07090c"/>
    <line x1="960" y1="0" x2="960" y2="1080" stroke="#334155" stroke-width="6"/>
    <g transform="translate({360 + tank_adv:.1f}, 875)">
      <circle cx="0" cy="-45" r="{wave_r:.1f}" fill="none" stroke="#38bdf8" stroke-width="3" opacity="0.7"/>
      <rect x="-120" y="25" width="240" height="38" rx="16" fill="#09090b"/>
      <polygon points="-95,25 -65,-8 75,-8 105,25" fill="#27322a"/>
      <rect x="-40" y="-34" width="90" height="26" rx="5" fill="#344238"/>
      <rect x="50" y="-24" width="95" height="8" fill="#18181b"/>
    </g>
    <g transform="translate(1420, 875)">
      <rect x="-135" y="20" width="270" height="44" rx="16" fill="#1f2937"/>
      <polygon points="-110,20 -80,-15 85,-15 115,20" fill="#374151"/>
      <rect x="-45" y="-45" width="95" height="30" rx="5" fill="#4b5563"/>
      <line x1="0" y1="-45" x2="0" y2="-115" stroke="#d4d4d8" stroke-width="4"/>
      <polygon points="0,-115 48,-102 0,-88" fill="#ef4444" transform="rotate({flag_wave:.1f} 0 -102)"/>
    </g>
    """


def _scene_10_stuka_enigma(t: float, progress: float) -> str:
    dive_x = 1080 + progress * 480
    dive_y = 180 + progress * 540
    op = _render_character_svg(440, 760, 1, t, "panzer_radio", -45.0, -55.0)
    return f"""
    <rect width="1920" height="1080" fill="url(#skyDawn)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#090c10"/>
    {op}
    <g transform="translate(740, 820)">
      <rect x="-80" y="0" width="160" height="145" fill="#18181b"/>
      <rect x="-65" y="-45" width="130" height="48" rx="6" fill="#27272a" stroke="#facc15" stroke-width="2"/>
      <circle cx="-25" cy="-22" r="7" fill="#fde047"/>
      <circle cx="15" cy="-22" r="7" fill="#fde047"/>
    </g>
    <g transform="translate({dive_x:.1f}, {dive_y:.1f}) rotate(52)">
      <polygon points="-110,0 95,-10 125,0 95,12 -110,14" fill="#1e293b" stroke="#090d16" stroke-width="2"/>
      <polygon points="-25,6 35,6 12,38 -38,38" fill="#0f172a"/>
      <ellipse cx="20" cy="22" rx="14" ry="8" fill="#ef4444"/>
    </g>
    """


def _scene_11_spain_condor_lab(t: float, progress: float) -> str:
    fire_cycle = (t * 1.8) % 1.0
    flash = max(0.0, 1.0 - fire_cycle * 8.0)
    gen = _render_character_svg(360, 760, 1, t, "general", -52.0, -20.0)
    return f"""
    <rect width="1920" height="1080" fill="url(#skyDawn)"/>
    <polygon points="0,820 450,650 980,760 1520,620 1920,740 1920,965 0,965" fill="#451a03"/>
    <rect x="0" y="965" width="1920" height="115" fill="#1c1917"/>
    <circle cx="1460" cy="790" r="155" fill="url(#muzzleGlow)" opacity="{flash:.2f}"/>
    <g transform="translate(860, 880)">
      <rect x="-120" y="25" width="240" height="38" rx="16" fill="#09090b"/>
      <polygon points="-95,25 -65,-8 75,-8 105,25" fill="#3f3f46"/>
      <rect x="-38" y="-32" width="85" height="24" rx="5" fill="#52525b"/>
      <rect x="47" y="-22" width="85" height="8" fill="#18181b"/>
    </g>
    {gen}
    """


def _scene_12_skoda_annexation(t: float, progress: float) -> str:
    s1 = t * 5.2
    c1 = _render_character_svg(480 + progress * 150, 760, 1, t, "infantry", -18.0, -30.0, s1)
    c2 = _render_character_svg(760 + progress * 150, 760, 1, t, "infantry", -18.0, -30.0, s1 + 0.9)
    return f"""
    <rect width="1920" height="1080" fill="url(#bgRoom)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#0b0f14"/>
    <polygon points="1040,965 1040,380 1320,440 1320,350 1620,430 1620,965" fill="#1e293b" stroke="#475569" stroke-width="3"/>
    <text x="1130" y="540" fill="#38bdf8" font-family="monospace" font-size="44" font-weight="bold">SKODA WORKS</text>
    <text x="1130" y="595" fill="#94a3b8" font-family="monospace" font-size="26">+1.500 TANK &amp; ARTILERI</text>
    {c1}{c2}
    """


def _scene_13_kesselschlacht_naval(t: float, progress: float) -> str:
    dash = int(t * 75) % 48
    bob = math.sin(t * 2.4) * 6.0
    return f"""
    <rect width="1920" height="1080" fill="#0b111a"/>
    <path d="M260,300 Q540,220 790,460" fill="none" stroke="#3b82f6" stroke-width="11"
          stroke-dasharray="26,14" stroke-dashoffset="-{dash}"/>
    <path d="M260,720 Q540,800 790,540" fill="none" stroke="#3b82f6" stroke-width="11"
          stroke-dasharray="26,14" stroke-dashoffset="-{dash}"/>
    <circle cx="780" cy="500" r="68" fill="#7f1d1d" stroke="#ef4444" stroke-width="4" stroke-dasharray="10,8"/>
    <g transform="translate(1420, {660 + bob:.1f}) scale(0.75)">
      <polygon points="-140,0 -90,-110 80,-110 130,0" fill="#1e293b"/>
      <polygon points="-380,0 410,0 340,75 -330,75" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>
    </g>
    <path d="M980,715 Q1450,685 1920,715 L1920,1080 L980,1080 Z" fill="#091322"/>
    """


def _scene_14_ardennes_fuel_limit(t: float, progress: float) -> str:
    fuel_pct = max(0.12, 0.85 - progress * 0.72)
    bar_w = int(340 * fuel_pct)
    bar_col = "#22c55e" if fuel_pct > 0.45 else ("#f59e0b" if fuel_pct > 0.25 else "#ef4444")
    tank_x = 420 + progress * 360
    return f"""
    <rect width="1920" height="1080" fill="url(#skyNight)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#07090c"/>
    <polygon points="220,965 290,420 360,965" fill="#0f1f18"/>
    <polygon points="640,965 720,380 800,965" fill="#0b1712"/>
    <polygon points="1080,965 1160,410 1240,965" fill="#0f1f18"/>
    <g transform="translate({tank_x:.1f}, 880)">
      <rect x="-125" y="25" width="250" height="38" rx="16" fill="#09090b"/>
      <polygon points="-98,25 -68,-8 78,-8 108,25" fill="#27322a"/>
      <rect x="-42" y="-34" width="92" height="26" rx="5" fill="#344238"/>
      <rect x="50" y="-24" width="95" height="8" fill="#18181b"/>
    </g>
    <g transform="translate(1360, 220)">
      <rect x="0" y="0" width="420" height="140" rx="10" fill="#111827" stroke="#475569" stroke-width="3"/>
      <text x="36" y="48" fill="#f8fafc" font-family="monospace" font-size="26" font-weight="bold">CADANGAN BBM &amp; LOGISTIK</text>
      <rect x="36" y="72" width="348" height="34" rx="6" fill="#1f2937"/>
      <rect x="40" y="76" width="{bar_w}" height="26" rx="4" fill="{bar_col}"/>
    </g>
    """


def _scene_15_outro_kronik(t: float, progress: float) -> str:
    pulse = 1.0 + math.sin(t * 6.0) * 0.04
    cursor_x = 840 - min(1.0, progress * 2.0) * 140
    cursor_y = 660 - min(1.0, progress * 2.0) * 95
    sub_bg = "#dc2626" if progress < 0.55 else "#334155"
    sub_txt = "SUBSCRIBE" if progress < 0.55 else "SUBSCRIBED"
    host = _render_character_svg(430, 760, 1, t, "general", -48.0 + math.sin(t * 3.0) * 8.0, -25.0)

    return f"""
    <rect width="1920" height="1080" fill="url(#bgRoom)"/>
    <rect x="0" y="965" width="1920" height="115" fill="#0b0f14"/>
    <polygon points="960,0 1680,1080 240,1080" fill="url(#spotCone)"/>
    {host}

    <g transform="translate(720, 250)">
      <rect x="0" y="0" width="960" height="520" rx="18" fill="#0f172a" stroke="#eab308" stroke-width="4"/>
      <text x="480" y="105" text-anchor="middle" fill="#f8fafc" font-family="sans-serif" font-size="54" font-weight="bold" letter-spacing="4">KRONIK PERADABAN</text>
      <text x="480" y="155" text-anchor="middle" fill="#94a3b8" font-family="sans-serif" font-size="26">ARSIP SEJARAH MILITER &amp; STRATEGI PERANG DUNIA</text>
      <line x1="120" y1="190" x2="840" y2="190" stroke="#334155" stroke-width="2"/>

      <g transform="translate(260, 300) scale({pulse:.3f})">
        <rect x="-150" y="-42" width="300" height="84" rx="12" fill="{sub_bg}" stroke="#fef2f2" stroke-width="2"/>
        <text x="0" y="12" text-anchor="middle" fill="#ffffff" font-family="sans-serif" font-size="32" font-weight="bold">{sub_txt}</text>
      </g>

      <g transform="translate(660, 300)">
        <rect x="-150" y="-42" width="300" height="84" rx="12" fill="#1e293b" stroke="#38bdf8" stroke-width="3"/>
        <text x="0" y="12" text-anchor="middle" fill="#38bdf8" font-family="sans-serif" font-size="32" font-weight="bold">LIKE VIDEO INI</text>
      </g>

      <rect x="110" y="390" width="740" height="76" rx="10" fill="#1e293b" stroke="#475569" stroke-width="2"/>
      <text x="480" y="438" text-anchor="middle" fill="#fde047" font-family="sans-serif" font-size="26" font-weight="bold">TULIS PENDAPAT &amp; REQUEST TOPIK DI KOLOM KOMENTAR</text>
    </g>

    <polygon points="{cursor_x:.1f},{cursor_y:.1f} {cursor_x+28:.1f},{cursor_y+14:.1f} {cursor_x+12:.1f},{cursor_y+30:.1f}"
             fill="#ffffff" stroke="#09090b" stroke-width="2"/>
    """


SCENE_BUILDERS = {
    "01_bankrupt_weimar": _scene_01_bankrupt_weimar,
    "02_hitler_silhouette": _scene_02_hitler_silhouette,
    "03_versailles_limit": _scene_03_versailles_limit,
    "04_kazan_secret_base": _scene_04_kazan_secret_base,
    "05_cardboard_tank_drill": _scene_05_cardboard_tank_drill,
    "06_mefo_vault_flow": _scene_06_mefo_vault_flow,
    "07_krupp_autobahn": _scene_07_krupp_autobahn,
    "08_war_room_doctrine": _scene_08_war_room_doctrine,
    "09_radio_vs_flags": _scene_09_radio_vs_flags,
    "10_stuka_enigma": _scene_10_stuka_enigma,
    "11_spain_condor_lab": _scene_11_spain_condor_lab,
    "12_skoda_annexation": _scene_12_skoda_annexation,
    "13_kesselschlacht_naval": _scene_13_kesselschlacht_naval,
    "14_ardennes_fuel_limit": _scene_14_ardennes_fuel_limit,
    "15_outro_kronik": _scene_15_outro_kronik,
}


def _render_frame(args):
    frame_idx, total_frames, scene_type, out_dir = args
    t = frame_idx / 24.0
    progress = frame_idx / max(1, total_frames - 1)

    cam_scale = 1.0 + progress * 0.05
    cam_tx = -960 * (cam_scale - 1.0)
    cam_ty = -540 * (cam_scale - 1.0)

    builder = SCENE_BUILDERS.get(scene_type, _scene_08_war_room_doctrine)
    scene_body = builder(t, progress)

    svg_doc = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
      {_build_defs()}
      <g transform="translate({cam_tx:.2f}, {cam_ty:.2f}) scale({cam_scale:.4f})">
        {scene_body}
      </g>
    </svg>"""

    frame_path = os.path.join(out_dir, f"frame_{frame_idx:05d}.png")
    cairosvg.svg2png(bytestring=svg_doc.encode("utf-8"), write_to=frame_path)
    return frame_path


def render_vector_clip(output_mp4: str, duration: float = 5.0, scene_type: str = "08_war_room_doctrine"):
    fps = 24
    total_frames = max(24, int(duration * fps))
    tmp_dir = f"/tmp/vec_{os.path.basename(output_mp4).replace('.', '_')}"
    os.makedirs(tmp_dir, exist_ok=True)

    try:
        tasks = [(i, total_frames, scene_type, tmp_dir) for i in range(total_frames)]
        with ProcessPoolExecutor() as pool:
            list(pool.map(_render_frame, tasks))

        subprocess.run([
            "ffmpeg", "-y", "-framerate", str(fps),
            "-i", os.path.join(tmp_dir, "frame_%05d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            output_mp4
        ], check=True)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
