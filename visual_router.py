import os
import re
from vector_engine import SCENE_BUILDERS, render_vector_clip

LAST_SCENE = ""

KEYWORD_SCENES = [
    (["bangkrut", "inflasi", "uang kertas", "roti", "krisis", "pabrik mati"], "01_bankrupt_weimar"),
    (["siluet", "hitler", "podium", "pidato", "mengumumkan", "janji"], "02_hitler_silhouette"),
    (["versailles", "100.000", "dilarang", "jenderal tua", "perjanjian"], "03_versailles_limit"),
    (["kazan", "lipetsk", "soviet", "rusia", "rapallo", "rahasia"], "04_kazan_secret_base"),
    (["kayu", "mobil", "kamuflase", "simulasi", "tiruan"], "05_cardboard_tank_drill"),
    (["mefo", "schacht", "surat utang", "bankir", "brankas", "obligasi"], "06_mefo_vault_flow"),
    (["krupp", "autobahn", "jalan tol", "baja", "pabrik senjata", "bensin sintetis"], "07_krupp_autobahn"),
    (["auftragstaktik", "guderian", "komando", "doktrin", "strategi", "rencana"], "08_war_room_doctrine"),
    (["radio", "bendera", "sinyal", "komunikasi", "dua arah"], "09_radio_vs_flags"),
    (["stuka", "enigma", "sandi", "menukik", "pesawat tukik"], "10_stuka_enigma"),
    (["spanyol", "condor", "uji tempur", "laboratorium"], "11_spain_condor_lab"),
    (["skoda", "cekoslowakia", "sudetenland", "tanpa peluru"], "12_skoda_annexation"),
    (["polandia", "kesselschlacht", "pengepungan", "narvik", "norwegia", "kapal", "laut"], "13_kesselschlacht_naval"),
    (["ardennes", "prancis", "dunkirk", "minyak", "bahan bakar", "cadangan"], "14_ardennes_fuel_limit"),
    (["subscribe", "like", "komentar", "kronik peradaban"], "15_outro_kronik"),
]

SCENE_CYCLE = list(SCENE_BUILDERS.keys())


def parse_sentence_and_scene(raw_sentence: str, index: int) -> tuple[str, str]:
    global LAST_SCENE

    tag_match = re.search(r"\[SCENE:\s*([a-z0-9_]+)\]", raw_sentence, re.IGNORECASE)
    clean_text = re.sub(r"\[SCENE:\s*[a-z0-9_]+\]", "", raw_sentence, flags=re.IGNORECASE).strip()

    if tag_match and tag_match.group(1) in SCENE_BUILDERS:
        chosen = tag_match.group(1)
        LAST_SCENE = chosen
        return clean_text, chosen

    low = clean_text.lower()
    for keywords, scene in KEYWORD_SCENES:
        if any(w in low for w in keywords) and scene != LAST_SCENE:
            LAST_SCENE = scene
            return clean_text, scene

    chosen = SCENE_CYCLE[index % len(SCENE_CYCLE)]
    if chosen == LAST_SCENE:
        chosen = SCENE_CYCLE[(index + 1) % len(SCENE_CYCLE)]
    LAST_SCENE = chosen
    return clean_text, chosen


def build_segment_clip(index: int, scene_name: str, duration: float, work_dir: str) -> str:
    os.makedirs(work_dir, exist_ok=True)
    out_mp4 = os.path.join(work_dir, f"seg_{index:04d}.mp4")
    render_vector_clip(out_mp4, duration=duration, scene_type=scene_name)
    return out_mp4
