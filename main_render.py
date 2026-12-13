import asyncio
import glob
import os
import re
import subprocess
import edge_tts
from visual_router import parse_sentence_and_scene, build_segment_clip

RENDER_MODE = os.getenv("RENDER_MODE", "ALL").upper()      # ALL | PREVIEW | BATCH
BATCH_NUMBER = int(os.getenv("BATCH_NUMBER", "1"))
SENTENCES_PER_BATCH = 110

DEMO_NASKAH = """
[SCENE: 01_bankrupt_weimar] Pada tahun 1923, Jerman berada di titik nol sebagai negara bangkrut dengan pabrik-pabrik mati dan uang kertas yang dibakar demi menghangatkan ruangan.
[SCENE: 02_hitler_silhouette] Namun dari balik kegelapan krisis tersebut, muncul siluet Adolf Hitler di atas podium yang menjanjikan kebangkitan mesin perang baru.
[SCENE: 03_versailles_limit] Perjanjian Versailles memang membatasi militer Jerman hanya seratus ribu tentara, tetapi aturan ini justru menyingkirkan jenderal tua yang kaku.
[SCENE: 04_kazan_secret_base] Di pangkalan rahasia Kazan dan Lipetsk di wilayah Rusia, perwira Jerman diam-diam menguji prototipe tank dan pesawat tempur modern.
[SCENE: 05_cardboard_tank_drill] Di dalam negeri, pasukan berlatih mengepung lawan memakai mobil sipil yang dipasangi rangka kayu tiruan berbentuk tank.
[SCENE: 06_mefo_vault_flow] Bankir Hjalmar Schacht menciptakan surat utang rahasia MEFO untuk mengalirkan miliaran dana tanpa memicu inflasi baru.
[SCENE: 07_krupp_autobahn] Pabrik baja Krupp memproduksi rangka Panzer siang dan malam sementara jaringan jalan tol Autobahn mempercepat mobilisasi pasukan.
[SCENE: 08_war_room_doctrine] Di ruang komando, doktrin Auftragstaktik memberi komandan lapangan kebebasan penuh mengambil keputusan instan tanpa menunggu birokrasi.
[SCENE: 09_radio_vs_flags] Setiap tank Panzer dilengkapi radio dua arah real-time, jauh mengungguli tank Sekutu yang masih mengandalkan bendera sinyal manual.
[SCENE: 10_stuka_enigma] Pesan sandi dari mesin Enigma mengarahkan pesawat pembom tukik Stuka menghantam titik pertahanan musuh tepat sebelum tank tiba.
[SCENE: 11_spain_condor_lab] Perang Saudara Spanyol menjadi laboratorium tempur hidup bagi Legiun Condor untuk menyempurnakan taktik serangan udara dan darat.
[SCENE: 12_skoda_annexation] Pencaplokan Cekoslowakia memberi Jerman kendali penuh atas pabrik senjata Skoda beserta ribuan tank dan artileri tanpa tembakan.
[SCENE: 13_kesselschlacht_naval] Taktik pengepungan kuali melumpuhkan Polandia dalam lima minggu sementara armada laut mengunci jalur bijih besi di Narvik.
[SCENE: 14_ardennes_fuel_limit] Divisi Panzer menembus hutan Ardennes untuk menjatuhkan Prancis dalam enam minggu, meski cadangan bahan bakar mereka terus menipis ke zona merah.
[SCENE: 15_outro_kronik] Terima kasih telah menyimak sejarah kebangkitan Jerman; jangan lupa tekan Subscribe, Like, dan tulis pendapatmu di kolom komentar channel Kronik Peradaban.
"""

VOICE = "id-ID-ArdiNeural"


def load_script() -> str:
    bab_files = sorted(glob.glob("naskah/bab_*.txt"))
    if bab_files:
        print(f"Memuat {len(bab_files)} file bab dari folder naskah/...")
        return "\n".join(open(f, encoding="utf-8").read() for f in bab_files)
    print("Folder naskah/ belum ada, menggunakan naskah demo 15 adegan lengkap...")
    return DEMO_NASKAH


async def generate_tts(text: str, out_mp3: str):
    communicate = edge_tts.Communicate(text, VOICE, rate="-5%")
    await communicate.save(out_mp3)


def get_duration(file_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", file_path
    ]
    res = subprocess.check_output(cmd).decode().strip()
    return max(2.0, float(res))


def main():
    raw_text = load_script()
    kalimat_list = [k.strip() for k in re.split(r"(?<=[.!?])\s+", raw_text.strip()) if k.strip()]

    if RENDER_MODE == "PREVIEW":
        target_list = kalimat_list[:4]
        out_name = "output/preview_video.mp4"
    elif RENDER_MODE == "BATCH":
        start = (BATCH_NUMBER - 1) * SENTENCES_PER_BATCH
        end = start + SENTENCES_PER_BATCH
        target_list = kalimat_list[start:end]
        out_name = f"output/kloter_{BATCH_NUMBER:02d}.mp4"
    else:
        target_list = kalimat_list
        out_name = "output/final_video.mp4"

    if not target_list:
        raise ValueError("Tidak ada kalimat pada rentang batch yang dipilih.")

    os.makedirs("build", exist_ok=True)
    os.makedirs("output", exist_ok=True)
    concat_list_path = os.path.join("build", "concat.txt")

    with open(concat_list_path, "w", encoding="utf-8") as cf:
        for idx, raw_kalimat in enumerate(target_list):
            clean_kalimat, scene_name = parse_sentence_and_scene(raw_kalimat, idx)
            print(f"[{idx+1}/{len(target_list)}] [{scene_name}] {clean_kalimat[:65]}...")

            mp3_path = os.path.join("build", f"voice_{idx:04d}.mp3")
            asyncio.run(generate_tts(clean_kalimat, mp3_path))
            durasi = get_duration(mp3_path)

            raw_vid = build_segment_clip(idx, scene_name, durasi, "build")
            final_seg = os.path.join("build", f"av_{idx:04d}.mp4")

            subprocess.run([
                "ffmpeg", "-y",
                "-i", raw_vid,
                "-i", mp3_path,
                "-f", "lavfi", "-t", f"{durasi:.2f}", "-i", "anoisesrc=color=brown:amplitude=0.015",
                "-filter_complex", "[2:a]lowpass=f=140[amb];[1:a][amb]amix=inputs=2:duration=first:weights=1 0.35[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", final_seg
            ], check=True)

            os.remove(raw_vid)
            os.remove(mp3_path)
            cf.write(f"file 'av_{idx:04d}.mp4'\n")

    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", concat_list_path, "-c", "copy", out_name
    ], check=True)
    print(f"SELESAI TOTAL! Video tersimpan di {out_name}")


if __name__ == "__main__":
    main()
