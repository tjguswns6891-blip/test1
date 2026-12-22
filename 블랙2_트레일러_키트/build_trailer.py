#!/usr/bin/env python3
"""포켓몬스터 블랙2 3D 리메이크 공식 홍보 트레일러 빌더.

사용 예:
  # 실제 PC 녹화 클립으로 최종본 렌더
  python3 build_trailer.py --clips-dir ./clips --bgm ./assets/bgm/opening_cutscene.wav --out-dir ./out

  # 원격/사전 검수: 실제 음성·로고·Pretendard 폰트·photo-1.jpg + 플레이스홀더 컷으로 레이아웃/음량 실물 검증
  python3 build_trailer.py --verify-layout --out-dir ./out_preview
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = Path(__file__).resolve().parent
FONT_DIR = BASE / "assets" / "fonts"
LOGO_PATH = BASE / "assets" / "logo" / "black2_logo.png"
PHOTO_REF = BASE / "assets" / "ref" / "photo-1.jpg"
VOICE_DIR = BASE / "voice"
BGM_DIR = BASE / "assets" / "bgm"
DEFAULT_BGM = BGM_DIR / "opening_cutscene.wav"

NAVY = (10, 14, 30, 255)        # #0A0E1E
WHITE = (255, 255, 255, 255)    # #FFFFFF
GOLD = (255, 206, 84, 255)      # #FFCE54
CYAN = (56, 189, 248, 255)      # #38BDF8
CYAN_DEEP = (14, 165, 233, 255) # #0EA5E9

# ------------------------------------------------------------------
# 타임라인 정의 (black2_trailer_storyboard.html과 1:1 동기화)
# ------------------------------------------------------------------
AERIAL_SETS = {
    1: [
        ("air_01_aspertia.mp4", "부채시티", (19, 78, 74), (6, 95, 70)),
        ("air_02_virbank.mp4", "모란만시티", (30, 58, 95), (15, 23, 42)),
        ("air_03_castelia.mp4", "구름시티", (12, 74, 110), (30, 41, 59)),
        ("air_04_nimbasa_night.mp4", "뇌문시티(야경)", (30, 27, 75), (9, 13, 31)),
    ],
    2: [
        ("air_05_driftveil.mp4", "물풍경시티", (14, 116, 144), (22, 78, 99)),
        ("air_06_mistralton.mp4", "궐수시티", (3, 105, 161), (6, 95, 70)),
        ("air_07_opelucid.mp4", "쌍용시티", (30, 41, 59), (59, 7, 100)),
        ("air_08_humilau_or_league.mp4", "청파시티 / 리그", (2, 132, 199), (15, 23, 42)),
    ],
    3: [
        ("air_05b_skyarrow.mp4", "스카이애로우 브릿지", (2, 132, 199), (30, 58, 138)),
        ("air_06_mistralton.mp4", "궐수시티", (3, 105, 161), (6, 95, 70)),
        ("air_07_opelucid.mp4", "쌍용시티", (30, 41, 59), (59, 7, 100)),
        ("air_08_humilau_or_league.mp4", "청파시티 / 리그", (2, 132, 199), (15, 23, 42)),
    ],
}

SKILL_GRID = [
    ("21_skill_1.mp4", "신비의 칼", (14, 116, 144), (56, 189, 248)),
    ("21_skill_2.mp4", "하이드로펌프", (30, 58, 138), (59, 130, 246)),
    ("21_skill_3.mp4", "프리즈볼트", (8, 51, 68), (125, 211, 252)),
    ("21_skill_4.mp4", "크로스썬더", (30, 27, 75), (250, 204, 21)),
]

LONG_TIMELINE = [
    {"s": 0.0, "e": 1.6, "kind": "clip", "file": "01a_bridge_gate_enter.mp4", "label": "브리지게이트 입구", "comp": "라티오스", "bgm": 0.20, "col": (71, 85, 105), "use_photo": True},
    {"s": 1.6, "e": 3.2, "kind": "clip", "file": "01b_skyarrow_bridge_walk.mp4", "label": "스카이애로우 브릿지", "comp": "라티오스", "bgm": 0.20, "col": (14, 116, 144)},
    {"s": 3.2, "e": 4.0, "kind": "clip", "file": "04_ferry_castelia_arrival.mp4", "label": "티저① 정기선 구름 도달", "comp": "", "bgm": 0.55, "col": (12, 74, 110)},
    {"s": 4.0, "e": 4.75, "kind": "clip", "file": "10_marine_tube.mp4", "label": "티저② 마린튜브", "comp": "크레세리아", "bgm": 0.55, "col": (2, 132, 199)},
    {"s": 4.75, "e": 5.5, "kind": "clip", "file": "15_opelucid_gym_dragon.mp4", "label": "티저③ 사간 용 석상", "comp": "", "bgm": 0.55, "col": (88, 28, 135)},
    {"s": 5.5, "e": 6.25, "kind": "clip", "file": "18_keldeo_awakening.mp4", "label": "티저④ 케르디오 각성", "comp": "", "bgm": 0.55, "col": (6, 182, 212)},
    {"s": 6.25, "e": 7.0, "kind": "clip", "file": "20_black_kyurem_appear.mp4", "label": "티저⑤ 블랙큐레무", "comp": "", "bgm": 0.55, "col": (23, 37, 84)},
    {"s": 7.0, "e": 7.7, "kind": "clip", "file": "ui_01_townmap.mp4", "label": "UI-1 타운맵", "comp": "", "bgm": 0.55, "col": (131, 24, 67)},
    {"s": 7.7, "e": 11.0, "kind": "aerial", "grid": 1, "label": "항공 4분할 세트1", "comp": "", "bgm": 0.55, "stagger": 0.3},
    {"s": 11.0, "e": 14.2, "kind": "aerial", "grid": 2, "label": "항공 4분할 세트2", "comp": "", "bgm": 0.55, "stagger": 0.3},
    {"s": 14.2, "e": 16.5, "kind": "clip", "file": "04_ferry_castelia_arrival.mp4", "label": "정기선 구름 도달(후반부)", "comp": "", "bgm": 0.55, "col": (12, 74, 110)},
    {"s": 16.5, "e": 18.5, "kind": "clip", "file": "05_castelia_skyline.mp4", "label": "구름시티 마천루 대로", "comp": "뮤츠", "bgm": 0.20, "col": (30, 58, 138)},
    {"s": 18.5, "e": 19.3, "kind": "clip", "file": "ui_02_party_follow.mp4", "label": "UI-2 파티·동행 메뉴", "comp": "", "bgm": 0.20, "col": (157, 23, 77)},
    {"s": 19.3, "e": 21.9, "kind": "seasons", "files": ["03_r20_spring.mp4", "03_r20_summer.mp4", "03_r20_autumn.mp4", "03_r20_winter.mp4"], "label": "20번도로 사계절 4연속", "comp": "비리디온", "bgm": 0.50},
    {"s": 21.9, "e": 23.9, "kind": "clip", "file": "07_nimbasa_night.mp4", "label": "뇌문시티 야경 & 관람차", "comp": "라이코", "bgm": 0.55, "col": (49, 46, 129)},
    {"s": 23.9, "e": 25.9, "kind": "clip", "file": "08_driftveil_bridge.mp4", "label": "물풍경 도개교 진입", "comp": "라티아스", "bgm": 0.55, "col": (154, 52, 18)},
    {"s": 25.9, "e": 27.9, "kind": "clip", "file": "09_driftveil_harbor_night.mp4", "label": "물풍경 항구 야경", "comp": "스이쿤", "bgm": 0.55, "col": (15, 23, 42)},
    {"s": 27.9, "e": 30.4, "kind": "clip", "file": "10_marine_tube.mp4", "label": "마린튜브 해저 터널", "comp": "크레세리아", "bgm": 0.55, "col": (3, 105, 161)},
    {"s": 30.4, "e": 32.4, "kind": "clip", "file": "11_mistralton_runway.mp4", "label": "궐수시티 활주로", "comp": "게노세크트", "bgm": 0.55, "col": (6, 95, 70)},
    {"s": 32.4, "e": 33.5, "kind": "clip", "file": "02_aspertia_lookout.mp4", "label": "부채시티 전망대", "comp": "엔테이", "bgm": 0.55, "col": (19, 78, 74)},
    {"s": 33.5, "e": 34.3, "kind": "clip", "file": "ui_03_livecaster_menu.mp4", "label": "UI-3 라이브캐스터·시스템", "comp": "", "bgm": 0.25, "col": (112, 26, 117)},
    {"s": 34.3, "e": 36.5, "kind": "clip", "file": "12_virbank_gym_band.mp4", "label": "보미카 라이브하우스", "comp": "", "bgm": 0.20, "col": (126, 34, 206)},
    {"s": 36.5, "e": 37.6, "kind": "clip", "file": "13a_ns_castle_enter.mp4", "label": "N의 성 진입", "comp": "", "bgm": 0.20, "col": (51, 65, 85)},
    {"s": 37.6, "e": 39.2, "kind": "clip", "file": "13b_ns_room_walk.mp4", "label": "N의 방 돌아다니기", "comp": "", "bgm": 0.20, "col": (120, 53, 15)},
    {"s": 39.2, "e": 41.0, "kind": "clip", "file": "14_pwt_arena.mp4", "label": "PWT 링 입장", "comp": "", "bgm": 0.20, "col": (153, 27, 27)},
    {"s": 41.0, "e": 43.5, "kind": "clip", "file": "15_opelucid_gym_dragon.mp4", "label": "쌍용 체육관 · 사간 용", "comp": "", "bgm": 0.55, "col": (88, 28, 135)},
    {"s": 43.5, "e": 45.5, "kind": "clip", "file": "16_plasma_hugh.mp4", "label": "플라스마단 & 휴이", "comp": "", "bgm": 0.55, "col": (30, 41, 59)},
    {"s": 45.5, "e": 47.5, "kind": "clip", "file": "17_opelucid_city.mp4", "label": "쌍용시티", "comp": "코바르온", "bgm": 0.55, "col": (59, 7, 100)},
    {"s": 47.5, "e": 50.3, "kind": "clip", "file": "18_keldeo_awakening.mp4", "label": "맹세의 숲 · 케르디오 각성", "comp": "", "bgm": 0.60, "col": (8, 145, 178)},
    {"s": 50.3, "e": 52.3, "kind": "clip", "file": "19_plasma_frigate.mp4", "label": "플라스마 프리깃", "comp": "다크라이", "bgm": 0.60, "col": (15, 23, 42)},
    {"s": 52.3, "e": 55.1, "kind": "clip", "file": "20_black_kyurem_appear.mp4", "label": "블랙큐레무 출연씬", "comp": "", "bgm": 0.60, "col": (30, 64, 175)},
    {"s": 55.1, "e": 55.9, "kind": "clip", "file": "ui_04_battle_cmd.mp4", "label": "UI-4 배틀 커맨드", "comp": "", "bgm": 0.55, "col": (190, 24, 93)},
    {"s": 55.9, "e": 59.5, "kind": "skills", "label": "3D 대형 기술 4분할", "comp": "", "bgm": 0.60, "stagger": 0.25},
    {"s": 59.5, "e": 62.5, "kind": "clip", "file": "22_champion_room_gimmick.mp4", "label": "챔피언 방 기믹", "comp": "", "bgm": 0.55, "col": (23, 37, 84)},
    {"s": 62.5, "e": 65.5, "kind": "title", "label": "타이틀 카드", "comp": "", "bgm": 0.20, "end_cta": False},
    {"s": 65.5, "e": 72.0, "kind": "title", "label": "엔딩 & 댓글 '블랙' 안내", "comp": "", "bgm": 0.20, "end_cta": True},
]

SHORT_TIMELINE = [
    {"s": 0.0, "e": 1.8, "kind": "clip", "file": "05_castelia_skyline.mp4", "label": "구름시티 마천루", "comp": "뮤츠", "bgm": 0.20, "col": (30, 58, 138)},
    {"s": 1.8, "e": 3.3, "kind": "clip", "file": "20_black_kyurem_appear.mp4", "label": "블랙큐레무 출연씬", "comp": "", "bgm": 0.20, "col": (30, 64, 175)},
    {"s": 3.3, "e": 4.9, "kind": "clip", "file": "18_keldeo_awakening.mp4", "label": "맹세의 숲 · 케르디오 각성", "comp": "", "bgm": 0.20, "col": (8, 145, 178)},
    {"s": 4.9, "e": 5.7, "kind": "clip", "file": "ui_04_battle_cmd.mp4", "label": "UI-4 배틀 커맨드", "comp": "", "bgm": 0.20, "col": (190, 24, 93)},
    {"s": 5.7, "e": 7.9, "kind": "skills", "label": "3D 대형 기술 4분할", "comp": "", "bgm": 0.20, "stagger": 0.2},
    {"s": 7.9, "e": 9.5, "kind": "clip", "file": "15_opelucid_gym_dragon.mp4", "label": "쌍용 체육관 · 사간 용 석상", "comp": "", "bgm": 0.20, "col": (88, 28, 135)},
    {"s": 9.5, "e": 12.1, "kind": "aerial", "grid": 1, "label": "항공 4분할 세트1", "comp": "", "bgm": 0.20, "stagger": 0.25},
    {"s": 12.1, "e": 13.3, "kind": "clip", "file": "01a_bridge_gate_enter.mp4", "label": "브리지게이트 입구", "comp": "라티오스", "bgm": 0.20, "col": (71, 85, 105), "use_photo": True},
    {"s": 13.3, "e": 14.5, "kind": "clip", "file": "01b_skyarrow_bridge_walk.mp4", "label": "스카이애로우 브릿지", "comp": "라티오스", "bgm": 0.20, "col": (14, 116, 144)},
    {"s": 14.5, "e": 16.5, "kind": "seasons", "files": ["03_r20_spring.mp4", "03_r20_summer.mp4", "03_r20_autumn.mp4", "03_r20_winter.mp4"], "label": "20번도로 사계절 4연속", "comp": "비리디온", "bgm": 0.20},
    {"s": 16.5, "e": 18.2, "kind": "clip", "file": "14_pwt_arena.mp4", "label": "PWT 토너먼트 링", "comp": "", "bgm": 0.20, "col": (153, 27, 27)},
    {"s": 18.2, "e": 24.0, "kind": "clip", "file": "22_champion_room_gimmick.mp4", "label": "챔피언 방 기믹", "comp": "", "bgm": 0.20, "col": (23, 37, 84), "end_sub": True},
]

REEL_TIMELINE = [
    {"s": 0.0, "e": 1.7, "kind": "clip", "file": "01b_skyarrow_bridge_walk.mp4", "label": "스카이애로우 브릿지 횡단", "comp": "라티오스", "bgm": 0.20, "col": (14, 116, 144)},
    {"s": 1.7, "e": 3.2, "kind": "clip", "file": "10_marine_tube.mp4", "label": "마린튜브 해저 터널", "comp": "크레세리아", "bgm": 0.20, "col": (3, 105, 161)},
    {"s": 3.2, "e": 4.6, "kind": "clip", "file": "18_keldeo_awakening.mp4", "label": "맹세의 숲 · 케르디오 각성", "comp": "", "bgm": 0.20, "col": (8, 145, 178)},
    {"s": 4.6, "e": 6.0, "kind": "clip", "file": "20_black_kyurem_appear.mp4", "label": "블랙큐레무 출연씬", "comp": "", "bgm": 0.20, "col": (30, 64, 175)},
    {"s": 6.0, "e": 6.7, "kind": "clip", "file": "ui_04_battle_cmd.mp4", "label": "UI-4 배틀 커맨드", "comp": "", "bgm": 0.20, "col": (190, 24, 93)},
    {"s": 6.7, "e": 8.7, "kind": "skills", "label": "3D 대형 기술 4분할", "comp": "", "bgm": 0.20, "stagger": 0.18},
    {"s": 8.7, "e": 11.0, "kind": "aerial", "grid": 3, "label": "항공 4분할 (스카이애로우)", "comp": "", "bgm": 0.20, "stagger": 0.22},
    {"s": 11.0, "e": 12.4, "kind": "clip", "file": "04_ferry_castelia_arrival.mp4", "label": "정기선 구름 도달", "comp": "", "bgm": 0.20, "col": (12, 74, 110)},
    {"s": 12.4, "e": 13.4, "kind": "clip", "file": "12_virbank_gym_band.mp4", "label": "보미카 라이브하우스", "comp": "", "bgm": 0.50, "col": (126, 34, 206)},
    {"s": 13.4, "e": 14.3, "kind": "clip", "file": "13a_ns_castle_enter.mp4", "label": "N의 성 진입", "comp": "", "bgm": 0.50, "col": (51, 65, 85)},
    {"s": 14.3, "e": 15.3, "kind": "clip", "file": "13b_ns_room_walk.mp4", "label": "N의 방 돌아다니기", "comp": "", "bgm": 0.50, "col": (120, 53, 15)},
    {"s": 15.3, "e": 20.0, "kind": "clip", "file": "22_champion_room_gimmick.mp4", "label": "챔피언 방 기믹", "comp": "", "bgm": 0.20, "col": (23, 37, 84), "end_sub": True, "reel_cta": True},
]


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONT_DIR / name
    if not p.exists():
        raise FileNotFoundError(f"폰트를 찾을 수 없습니다: {p}")
    return ImageFont.truetype(str(p), size)


def ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def run_ff(cmd: list[str]):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + cmd, check=True)


def draw_outlined_text(
    img: Image.Image,
    pos: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill=WHITE,
    stroke_fill=NAVY,
    stroke_w: int = 5,
    shadow_offset: tuple[int, int] = (0, 6),
    shadow_color=(0, 0, 0, 170),
    anchor: str = "mm",
):
    # soft shadow layer
    sx, sy = pos[0] + shadow_offset[0], pos[1] + shadow_offset[1]
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.text((sx, sy), text, font=font, fill=shadow_color, stroke_width=stroke_w, stroke_fill=shadow_color, anchor=anchor)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=6))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    d.text(pos, text, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill, anchor=anchor)


def draw_rich_line_centered(
    img: Image.Image,
    cx: float,
    cy: float,
    segments: list[tuple[str, tuple]],
    font: ImageFont.FreeTypeFont,
    stroke_w: int = 5,
    max_width: int = 1010,
):
    """한 줄 안에서 특정 구간만 금색 등으로 강조하며 외곽선+그림자 중앙 정렬."""
    d0 = ImageDraw.Draw(img)
    widths = [d0.textlength(txt, font=font) for txt, _ in segments]
    total_w = sum(widths)
    if total_w > max_width:
        raise ValueError(f"자막 폭 초과: {total_w:.1f} > {max_width} ({''.join(t for t,_ in segments)})")
    x0 = cx - total_w / 2.0

    # shadow
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    x = x0
    for (txt, _), w in zip(segments, widths):
        sd.text((x, cy + 5), txt, font=font, fill=(0, 0, 0, 180), stroke_width=stroke_w, stroke_fill=(0, 0, 0, 180), anchor="lm")
        x += w
    sh = sh.filter(ImageFilter.GaussianBlur(radius=5))
    img.alpha_composite(sh)

    d = ImageDraw.Draw(img)
    x = x0
    for (txt, col), w in zip(segments, widths):
        d.text((x, cy), txt, font=font, fill=col, stroke_width=stroke_w, stroke_fill=NAVY, anchor="lm")
        x += w


def resize_logo(target_w: int) -> Image.Image:
    logo = Image.open(LOGO_PATH).convert("RGBA")
    h = int(round(logo.height * target_w / logo.width))
    return logo.resize((target_w, h), Image.Resampling.LANCZOS)


def make_gradient_card(w: int, h: int, c1: tuple, c2: tuple, title: str, subtitle: str = "", seed: int = 0) -> Image.Image:
    """레이아웃 검증용 플레이스홀더 16:9 / 타일 그래픽."""
    img = Image.new("RGBA", (w, h), c1 + (255,))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        d.line([(0, y), (w, y)], fill=(r, g, b, 255))
    # subtle diagonal light beams
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    step = max(80, w // 7)
    for x in range(-h, w + h, step):
        od.polygon([(x + seed * 17 % 40, 0), (x + step // 3 + seed * 17 % 40, 0), (x - h // 2 + step // 3, h), (x - h // 2, h)], fill=(255, 255, 255, 16))
    # perspective grid horizon
    hy = int(h * 0.62)
    od.line([(0, hy), (w, hy)], fill=(56, 189, 248, 85), width=2)
    for i in range(-6, 7):
        od.line([(w // 2 + i * (w // 18), hy), (w // 2 + i * (w // 4), h)], fill=(255, 255, 255, 28), width=2)
    img.alpha_composite(overlay)
    if title:
        f_main = load_font("Pretendard-ExtraBold.otf", max(18, int(min(w, h) * 0.08)))
        draw_outlined_text(img, (w / 2, h * 0.44), title, f_main, fill=WHITE, stroke_fill=NAVY, stroke_w=4)
    if subtitle:
        f_sub = load_font("Pretendard-SemiBold.otf", max(14, int(min(w, h) * 0.042)))
        draw_outlined_text(img, (w / 2, h * 0.56), subtitle, f_sub, fill=(226, 232, 240, 255), stroke_fill=NAVY, stroke_w=3)
    return img


def render_photo_bg(w: int, h: int, path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    scale = max(w / im.width, h / im.height)
    nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - w) // 2
    y0 = (nh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def ensure_clip_video(dst: Path, dur: float, w: int, h: int, src_clip: Path | None, color: tuple, title: str, subtitle: str, use_photo: bool = False):
    """실제 클립이 있으면 trim/scale, 없으면 레이아웃 검증용 모션 플레이스홀더 mp4 생성."""
    if src_clip and src_clip.exists():
        run_ff([
            "-stream_loop", "-1", "-i", str(src_clip), "-t", f"{dur:.3f}",
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,format=yuv420p",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(dst),
        ])
        return
    # Verify-layout placeholder with subtle Ken Burns motion
    png_tmp = dst.with_suffix(".png")
    c2 = tuple(max(8, int(c * 0.42)) for c in color)
    if use_photo and PHOTO_REF.exists():
        base = render_photo_bg(int(w * 1.08), int(h * 1.08), PHOTO_REF)
        f_sm = load_font("Pretendard-SemiBold.otf", max(14, int(h * 0.028)))
        d = ImageDraw.Draw(base)
        d.rounded_rectangle([(int(w * 0.10), h - 62), (int(w * 0.10) + 520, h - 22)], radius=8, fill=(10, 14, 30, 200))
        d.text((int(w * 0.10) + 18, h - 42), "참고 구도 (photo-1.jpg · 실사 클립 교체 예정)", font=f_sm, fill=(255, 206, 84, 255), anchor="lm")
    else:
        base = make_gradient_card(int(w * 1.08), int(h * 1.08), color, c2, title, subtitle, seed=sum(color))
    base.convert("RGB").save(png_tmp)
    nframes = max(1, int(round(dur * 30)))
    # Smooth slight pan across the 1.08x canvas
    run_ff([
        "-loop", "1", "-framerate", "30", "-i", str(png_tmp), "-t", f"{dur:.3f}",
        "-vf", f"crop={w}:{h}:x='(iw-{w})*t/{max(dur,0.01):.3f}':y='(ih-{h})/2',fps=30,format=yuv420p",
        "-frames:v", str(nframes), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", str(dst),
    ])
    png_tmp.unlink(missing_ok=True)


def build_4split_video(dst: Path, dur: float, w: int, h: int, items: list[tuple], clips_dir: Path | None, stagger: float, verify: bool):
    """2×2 병렬 4분할(0.2~0.3s 순차 팝인 + 라벨 + 하늘색/금색 구분선)."""
    tw, th = w // 2, h // 2
    tmpdir = dst.parent / (dst.stem + "_q")
    tmpdir.mkdir(exist_ok=True)
    parts = []
    for i, (fname, label, c1, c2) in enumerate(items):
        p = tmpdir / f"q{i}.mp4"
        sc = (clips_dir / fname) if (clips_dir and not verify) else None
        sub = f"[클립 대기: {fname}]" if (verify or not (sc and sc.exists())) else ""
        ensure_clip_video(p, dur, tw, th, sc, c1, label, sub)
        # burn clean tile label on top-left of each quadrant
        ov = tmpdir / f"q{i}_ov.png"
        im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        f_lbl = load_font("Pretendard-ExtraBold.otf", max(20, int(th * 0.085)))
        lw = int(d.textlength(label, font=f_lbl))
        pad = 16
        d.rectangle([(16, 16), (16 + lw + pad * 2, 16 + int(th * 0.145))], fill=(10, 14, 30, 220), outline=CYAN, width=3)
        d.text((16 + pad, 16 + int(th * 0.072)), label, font=f_lbl, fill=WHITE, anchor="lm")
        # thin border around tile
        d.rectangle([(0, 0), (tw - 1, th - 1)], outline=(56, 189, 248, 175), width=3)
        im.save(ov)
        pl = tmpdir / f"q{i}_lbl.mp4"
        run_ff([
            "-i", str(p), "-i", str(ov),
            "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p",
            "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", str(pl),
        ])
        parts.append(pl)

    # Compose staggered pop-in over navy base
    inputs = ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", f"color=c=0x0A0E1E:s={w}x{h}:r=30"]
    for pl in parts:
        inputs += ["-i", str(pl)]
    coords = [(0, 0), (tw, 0), (0, th), (tw, th)]
    fc = []
    cur = "0:v"
    for i, (cx, cy) in enumerate(coords):
        t0 = i * stagger
        nxt = f"v{i+1}"
        fc.append(f"[{cur}][{i+1}:v]overlay={cx}:{cy}:enable='gte(t,{t0:.3f})'[{nxt}]")
        cur = nxt
    fc.append(f"[{cur}]format=yuv420p[vout]")
    run_ff(inputs + ["-filter_complex", ";".join(fc), "-map", "[vout]", "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", str(dst)])
    shutil.rmtree(tmpdir, ignore_errors=True)


def build_seasons_video(dst: Path, dur: float, w: int, h: int, files: list[str], clips_dir: Path | None, verify: bool):
    names = ["20번도로 봄", "20번도로 여름", "20번도로 가을", "20번도로 겨울"]
    cols = [(22, 163, 74), (14, 165, 233), (234, 88, 12), (100, 116, 139)]
    seg = dur / 4.0
    tmpdir = dst.parent / (dst.stem + "_s")
    tmpdir.mkdir(exist_ok=True)
    clist = []
    for i in range(4):
        p = tmpdir / f"s{i}.mp4"
        sc = (clips_dir / files[i]) if (clips_dir and not verify) else None
        ensure_clip_video(p, seg, w, h, sc, cols[i], names[i], f"[클립 대기: {files[i]}]" if verify else "")
        clist.append(p)
    txt = tmpdir / "list.txt"
    txt.write_text("\n".join(f"file '{p.resolve()}'" for p in clist), encoding="utf-8")
    run_ff(["-f", "concat", "-safe", "0", "-i", str(txt), "-c", "copy", str(dst)])
    shutil.rmtree(tmpdir, ignore_errors=True)


def build_title_card_video(dst: Path, dur: float, w: int, h: int, end_cta: bool):
    im = Image.new("RGBA", (w, h), NAVY)
    # subtle radial glow & diagonal beams
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([(w * 0.2, h * 0.05), (w * 0.8, h * 0.85)], fill=(14, 165, 233, 55))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    im.alpha_composite(glow)

    logo = resize_logo(580)
    im.alpha_composite(logo, ((w - logo.width) // 2, int(h * 0.16)))

    f_sub = load_font("Pretendard-Black.otf", 72)
    draw_outlined_text(im, (w / 2, h * 0.56), "3D 리메이크", f_sub, fill=GOLD, stroke_fill=NAVY, stroke_w=6)

    f_meta = load_font("Pretendard-ExtraBold.otf", 34)
    draw_outlined_text(im, (w / 2, h * 0.67), "PC · iPad 브라우저 바로 플레이 (비영리 팬 프로젝트)", f_meta, fill=(226, 232, 240, 255), stroke_fill=NAVY, stroke_w=4)

    if end_cta:
        # 롱폼 엔딩: 아래 가운데 반투명 남색 둥근 상자 + 한 줄 자막 ('블랙' 금색)
        d = ImageDraw.Draw(im)
        box_w, box_h = 1560, 118
        bx0, by0 = (w - box_w) // 2, h - 185
        d.rounded_rectangle([(bx0, by0), (bx0 + box_w, by0 + box_h)], radius=24, fill=(10, 14, 30, 220), outline=GOLD, width=4)
        f_cta = load_font("Pretendard-Black.otf", 48)
        segs = [
            ("게임을 플레이하고 싶으시면 댓글에 ", WHITE),
            ("'블랙'", GOLD),
            ("을 남겨주세요! 링크를 보내드립니다", WHITE),
        ]
        draw_rich_line_centered(im, w / 2, by0 + box_h / 2, segs, f_cta, stroke_w=4, max_width=box_w - 60)

    png_tmp = dst.with_suffix(".png")
    im.convert("RGB").save(png_tmp)
    nframes = max(1, int(round(dur * 30)))
    run_ff([
        "-loop", "1", "-framerate", "30", "-i", str(png_tmp), "-t", f"{dur:.3f}",
        "-frames:v", str(nframes), "-vf", "format=yuv420p", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(dst),
    ])
    png_tmp.unlink(missing_ok=True)


def make_long_overlay(path: Path, comp: str):
    """롱폼 오버레이 (우상단 실제 로고 폭 250px, 좌상단 동행 알약 라벨만 — 본편 무자막)."""
    w, h = 1920, 1080
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    logo = resize_logo(250)
    im.alpha_composite(logo, (w - logo.width - 36, 28))
    if comp:
        d = ImageDraw.Draw(im)
        txt = f"동행 {comp}"
        f = load_font("Pretendard-ExtraBold.otf", 34)
        tw = int(d.textlength(txt, font=f))
        px, py = 36, 36
        pw, ph = tw + 56, 66
        d.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=33, fill=(10, 14, 30, 220), outline=GOLD, width=3)
        d.text((px + pw / 2, py + ph / 2), txt, font=f, fill=WHITE, anchor="mm")
    im.save(path)


def make_vertical_overlay(path: Path, label: str, comp: str, is_short: bool, end_sub: bool = False, reel_cta: bool = False, above_frame: bool = False):
    """쇼츠/릴스 1080×1920 정밀 오버레이 (Pretendard + 실제 로고 폭 190px)."""
    w, h = 1080, 1920
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # 0~300: 남색 상단 헤더 + 가운데 2줄 제목
    d.rectangle([(0, 0), (w, 300)], fill=NAVY)
    f_t1 = load_font("Pretendard-Black.otf", 88)
    f_t2 = load_font("Pretendard-Black.otf", 76)
    draw_outlined_text(im, (w / 2, 108), "포켓몬 블랙2 팬들 주목!", f_t1, fill=WHITE, stroke_fill=NAVY, stroke_w=6)
    draw_outlined_text(im, (w / 2, 218), "직접 만든 블랙2 3D 리메이크", f_t2, fill=GOLD, stroke_fill=NAVY, stroke_w=5)

    # 1300~1920 하단 남색 배경
    d.rectangle([(0, 1300), (w, 1920)], fill=NAVY)

    # 영상 프레임 영역: y=496..1104 (1080x608)
    # 좌상단 장면 이름 라벨 (42px ExtraBold, 어두운 사각형)
    # 4분할(aerial/skills)일 때는 좌상단 타일 라벨과 겹치지 않도록 프레임 위 블러 영역(y=404)에 배치
    f_lbl = load_font("Pretendard-ExtraBold.otf", 42)
    lbl_text = label
    lw = int(d.textlength(lbl_text, font=f_lbl))
    lx, ly = 24, (404 if above_frame else 516)
    lpad = 18
    lh = 68
    d.rectangle([(lx, ly), (lx + lw + lpad * 2, ly + lh)], fill=(10, 14, 30, 224), outline=(56, 189, 248, 120) if above_frame else (255, 255, 255, 45), width=2)
    d.text((lx + lpad, ly + lh / 2), lbl_text, font=f_lbl, fill=WHITE, anchor="lm")

    # 우상단 동행 알약 라벨 (금색 테두리)
    if comp:
        f_cp = load_font("Pretendard-ExtraBold.otf", 34)
        ct = f"동행 {comp}"
        cw = int(d.textlength(ct, font=f_cp))
        pw, ph = cw + 48, 64
        px, py = w - pw - 24, 518
        d.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=32, fill=(10, 14, 30, 228), outline=GOLD, width=3)
        d.text((px + pw / 2, py + ph / 2), ct, font=f_cp, fill=WHITE, anchor="mm")

    # 300~1300 영역 왼쪽 아래: 실제 블랙2 로고(폭 190) + "3D 리메이크"(44px)
    logo = resize_logo(190)
    logo_x, logo_y = 32, 1300 - logo.height - 26
    im.alpha_composite(logo, (logo_x, logo_y))
    f_rm = load_font("Pretendard-ExtraBold.otf", 44)
    draw_outlined_text(im, (logo_x + logo.width + 20, logo_y + logo.height / 2 + 2), "3D 리메이크", f_rm, fill=WHITE, stroke_fill=NAVY, stroke_w=4, anchor="lm")

    # 릴스 CTA 금색 상자 (760×200) — 영상/로고 영역 아래 y=1326..1526
    if reel_cta:
        bx0, by0, bw, bh = (w - 760) // 2, 1326, 760, 200
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([(bx0, by0 + 8), (bx0 + bw, by0 + bh + 8)], radius=24, fill=(255, 206, 84, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
        im.alpha_composite(sh)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([(bx0, by0), (bx0 + bw, by0 + bh)], radius=22, fill=(10, 14, 30, 240), outline=GOLD, width=5)
        f_cta1 = load_font("Pretendard-Black.otf", 48)
        f_cta2 = load_font("Pretendard-Black.otf", 62)
        draw_outlined_text(im, (w / 2, by0 + 66), "직접 플레이하려면", f_cta1, fill=WHITE, stroke_fill=NAVY, stroke_w=4)
        draw_rich_line_centered(im, w / 2, by0 + 138, [("댓글에 ", WHITE), ("'블랙'", GOLD), ("!", WHITE)], f_cta2, stroke_w=5, max_width=700)

    # 마지막 엔딩 자막만 표시 (본편은 완전 무자막)
    if end_sub:
        if is_short:
            f_sub = load_font("Pretendard-Black.otf", 74)
            draw_rich_line_centered(im, w / 2, 1455, [("게임을 플레이하고 싶으시면", WHITE)], f_sub, stroke_w=6, max_width=1020)
            draw_rich_line_centered(im, w / 2, 1560, [("댓글에 ", WHITE), ("'블랙'", GOLD), ("을 남겨주세요!", WHITE)], f_sub, stroke_w=6, max_width=1020)
        else:
            # 릴스는 위 금색 CTA 상자(1326..1526) 아래에 균형 있는 2줄 자막 배치
            f_sub = load_font("Pretendard-Black.otf", 62)
            draw_rich_line_centered(im, w / 2, 1610, [("게임을 플레이하려면 팔로우 후", WHITE)], f_sub, stroke_w=5, max_width=1020)
            draw_rich_line_centered(im, w / 2, 1700, [("댓글에 ", WHITE), ("'블랙'", GOLD), (" 남겨주세요!", WHITE)], f_sub, stroke_w=5, max_width=1020)

    im.save(path)


def make_audio_mix(
    out_m4a: Path,
    bgm_wav: Path | None,
    total_dur: float,
):
    """무나레이션 BGM 1곡(페이드인 0.4s / 페이드아웃 1.5s) + 2-pass loudnorm (-16 LUFS, TP -1.8 dBTP)."""
    tmpdir = out_m4a.parent / (out_m4a.stem + "_aud")
    tmpdir.mkdir(exist_ok=True)
    raw_bgm = tmpdir / "bgm_fit.wav"
    if bgm_wav and bgm_wav.exists():
        bdur = ffprobe_dur(bgm_wav)
        if bdur >= total_dur:
            run_ff(["-i", str(bgm_wav), "-t", f"{total_dur:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(raw_bgm)])
        else:
            # If Opening Cutscene (44s) < long duration (72s), smoothly loop with 1.5s crossfade
            print(f"  [참고] BGM 길이({bdur:.1f}s) < 목표({total_dur:.1f}s) → 1.5s acrossfade로 끊김 없이 연장", flush=True)
            run_ff([
                "-i", str(bgm_wav), "-i", str(bgm_wav),
                "-filter_complex", "[0:a][1:a]acrossfade=d=1.5:c1=tri:c2=tri",
                "-t", f"{total_dur:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(raw_bgm),
            ])
    else:
        # Layout-verify fallback: clean subtle ambient synth chord pad (NOT the real YouTube BGM)
        print("  [참고] 실제 BGM 파일 없음 → 검증용 임시 앰비언트 패드 합성(최종본은 Opening Cutscene으로 교체)", flush=True)
        run_ff([
            "-f", "lavfi", "-t", f"{total_dur:.3f}",
            "-i", "aevalsrc='0.18*sin(2*PI*146.83*t)+0.14*sin(2*PI*220*t)+0.10*sin(2*PI*261.63*t)+0.08*sin(2*PI*329.63*t)*(0.5+0.5*sin(2*PI*0.35*t))':s=48000:c=stereo",
            "-af", "lowpass=f=1200", "-c:a", "pcm_s16le", str(raw_bgm),
        ])

    fade_out_st = max(0.0, total_dur - 1.5)
    pre_mix = tmpdir / "premix.wav"
    run_ff([
        "-i", str(raw_bgm),
        "-af", f"aresample=48000,aformat=channel_layouts=stereo,volume=1.0,afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_st:.3f}:d=1.5,atrim=0:{total_dur:.3f}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(pre_mix),
    ])

    # 2-pass loudnorm (-16 LUFS, TP -1.8 dBTP so lossy AAC stays <= -1.5 dBTP)
    p1 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(pre_mix), "-af", "loudnorm=I=-16:TP=-1.8:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError(f"loudnorm pass 1 파싱 실패: {p1.stderr[-500:]}")
    st = json.loads(m.group(0))
    ln_af = (
        f"loudnorm=I=-16:TP=-1.8:LRA=11:"
        f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
        f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']}:linear=true"
    )
    run_ff([
        "-i", str(pre_mix), "-af", f"{ln_af},aresample=48000",
        "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-t", f"{total_dur:.3f}", str(out_m4a),
    ])
    shutil.rmtree(tmpdir, ignore_errors=True)


def build_long(out_dir: Path, clips_dir: Path | None, bgm_wav: Path | None, verify: bool, timeline: list[dict], total_dur: float):
    print(f"\n=== [1/5] 가로 트레일러 빌드 (1920×1080, {total_dur:.1f}s, 무나레이션 BGM 전용) ===", flush=True)
    tmpdir = out_dir / "_tmp_long"
    if tmpdir.exists():
        shutil.rmtree(tmpdir)
    tmpdir.mkdir(parents=True)
    segs = []
    for i, it in enumerate(timeline):
        dur = it["e"] - it["s"]
        seg_mp4 = tmpdir / f"seg_{i:02d}.mp4"
        if it["kind"] == "aerial":
            build_4split_video(seg_mp4, dur, 1920, 1080, AERIAL_SETS[it["grid"]], clips_dir, it["stagger"], verify)
        elif it["kind"] == "skills":
            build_4split_video(seg_mp4, dur, 1920, 1080, SKILL_GRID, clips_dir, it["stagger"], verify)
        elif it["kind"] == "seasons":
            build_seasons_video(seg_mp4, dur, 1920, 1080, it["files"], clips_dir, verify)
        elif it["kind"] == "title":
            build_title_card_video(seg_mp4, dur, 1920, 1080, end_cta=it["end_cta"])
        else:
            sc = (clips_dir / it["file"]) if (clips_dir and not verify) else None
            sub = f"[클립 대기: {it['file']}]" if verify else ""
            ensure_clip_video(seg_mp4, dur, 1920, 1080, sc, it["col"], it["label"], sub, use_photo=it.get("use_photo", False))

        if it["kind"] != "title":
            ov = tmpdir / f"ov_{i:02d}.png"
            make_long_overlay(ov, it["comp"])
            seg_ov = tmpdir / f"sego_{i:02d}.mp4"
            run_ff([
                "-i", str(seg_mp4), "-i", str(ov),
                "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p",
                "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(seg_ov),
            ])
            segs.append(seg_ov)
        else:
            segs.append(seg_mp4)

    lst = tmpdir / "list.txt"
    lst.write_text("\n".join(f"file '{p.resolve()}'" for p in segs), encoding="utf-8")
    video_only = tmpdir / "video.mp4"
    run_ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video_only)])

    audio_m4a = tmpdir / "audio.m4a"
    make_audio_mix(audio_m4a, bgm_wav, total_dur)
    out_mp4 = out_dir / "long_trailer.mp4"
    run_ff(["-i", str(video_only), "-i", str(audio_m4a), "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", "-shortest", str(out_mp4)])
    shutil.rmtree(tmpdir)
    print(f"  완료: {out_mp4} ({ffprobe_dur(out_mp4):.2f}s)", flush=True)
    return out_mp4


def build_vertical(name: str, timeline: list[dict], total_dur: float, is_short: bool, out_dir: Path, clips_dir: Path | None, bgm_wav: Path | None, verify: bool):
    print(f"\n=== [{'2/5 쇼츠' if is_short else '3/5 릴스'}] {name} 빌드 (1080×1920, {total_dur:.1f}s, 무나레이션 BGM 전용) ===", flush=True)
    tmpdir = out_dir / f"_tmp_{name}"
    if tmpdir.exists():
        shutil.rmtree(tmpdir)
    tmpdir.mkdir(parents=True)
    segs = []
    for i, it in enumerate(timeline):
        dur = it["e"] - it["s"]
        base16 = tmpdir / f"b16_{i:02d}.mp4"
        if it["kind"] == "aerial":
            build_4split_video(base16, dur, 1080, 608, AERIAL_SETS[it["grid"]], clips_dir, it["stagger"], verify)
        elif it["kind"] == "skills":
            build_4split_video(base16, dur, 1080, 608, SKILL_GRID, clips_dir, it["stagger"], verify)
        elif it["kind"] == "seasons":
            build_seasons_video(base16, dur, 1080, 608, it["files"], clips_dir, verify)
        else:
            sc = (clips_dir / it["file"]) if (clips_dir and not verify) else None
            sub = f"[클립 대기: {it['file']}]" if verify else ""
            ensure_clip_video(base16, dur, 1080, 608, sc, it["col"], it["label"], sub, use_photo=it.get("use_photo", False))

        ov = tmpdir / f"ov_{i:02d}.png"
        make_vertical_overlay(ov, it["label"], it["comp"], is_short=is_short, end_sub=it.get("end_sub", False), reel_cta=it.get("reel_cta", False), above_frame=(it["kind"] in ("aerial", "skills")))
        seg_mp4 = tmpdir / f"seg_{i:02d}.mp4"
        # 300..1300 영역에 흐리게 확대한 배경 + 세로 가운데 1080x608(y=496) 선명 영상 + 오버레이 합성
        run_ff([
            "-i", str(base16), "-i", str(ov),
            "-filter_complex",
            "color=c=0x0A0E1E:s=1080x1920:r=30[bg];"
            "[0:v]split=2[vblur][vmain];"
            "[vblur]scale=1778:1000,crop=1080:1000,boxblur=26:4[bf];"
            "[bg][bf]overlay=0:300[s1];"
            "[s1][vmain]overlay=0:496[s2];"
            "[s2][1:v]overlay=0:0,format=yuv420p[vout]",
            "-map", "[vout]", "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(seg_mp4),
        ])
        segs.append(seg_mp4)

    lst = tmpdir / "list.txt"
    lst.write_text("\n".join(f"file '{p.resolve()}'" for p in segs), encoding="utf-8")
    video_only = tmpdir / "video.mp4"
    run_ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video_only)])

    audio_m4a = tmpdir / "audio.m4a"
    make_audio_mix(audio_m4a, bgm_wav, total_dur)
    out_mp4 = out_dir / f"{name}.mp4"
    run_ff(["-i", str(video_only), "-i", str(audio_m4a), "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", "-shortest", str(out_mp4)])
    shutil.rmtree(tmpdir)
    print(f"  완료: {out_mp4} ({ffprobe_dur(out_mp4):.2f}s)", flush=True)
    return out_mp4


def extract_clip_frame(clip_path: Path, ratio: float, w: int, h: int) -> Image.Image | None:
    if not clip_path or not clip_path.exists():
        return None
    dur = ffprobe_dur(clip_path)
    ts = max(0.0, min(dur - 0.1, dur * ratio))
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp = Path(tf.name)
    try:
        run_ff([
            "-ss", f"{ts:.3f}", "-i", str(clip_path), "-frames:v", "1",
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", str(tmp),
        ])
        return Image.open(tmp).convert("RGBA")
    finally:
        tmp.unlink(missing_ok=True)


def build_youtube_thumb(out_jpg: Path, clips_dir: Path | None, verify: bool):
    print("\n=== [4/5] 유튜브 썸네일 생성 (1280×720) ===", flush=True)
    w, h = 1280, 720
    real_main = None if verify or not clips_dir else extract_clip_frame(clips_dir / "01b_skyarrow_bridge_walk.mp4", 0.55, w, h)
    if real_main is not None:
        bg = real_main
    elif PHOTO_REF.exists():
        bg = render_photo_bg(w, h, PHOTO_REF)
    else:
        bg = make_gradient_card(w, h, (14, 116, 144), (10, 14, 30), "스카이애로우 브릿지")
    # dark bottom-left scrim for readability
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for y in range(h):
        a = int(200 * max(0.0, (y - h * 0.35) / (h * 0.65)))
        sd.line([(0, y), (w, y)], fill=(10, 14, 30, a))
    bg.alpha_composite(scrim)

    # Top-left real logo
    logo = resize_logo(290)
    bg.alpha_composite(logo, (36, 26))

    # Top-right 2 tilted mini scene cards
    minis = [
        ("18_keldeo_awakening.mp4", "케르디오 각성", (8, 145, 178), (6, 78, 59), -6, (860, 42)),
        ("22_champion_room_gimmick.mp4", "챔피언 방 기믹", (30, 58, 138), (15, 23, 42), 5, (925, 225)),
    ]
    for fname, title, c1, c2, ang, pos in minis:
        real_card = None if verify or not clips_dir else extract_clip_frame(clips_dir / fname, 0.55, 300, 168)
        card = real_card if real_card is not None else make_gradient_card(300, 168, c1, c2, title, "", seed=ang + 10)
        framed = Image.new("RGBA", (312, 180), (0, 0, 0, 0))
        fd = ImageDraw.Draw(framed)
        fd.rounded_rectangle([(0, 0), (311, 179)], radius=12, fill=WHITE, outline=CYAN, width=4)
        framed.alpha_composite(card, (6, 6))
        rot = framed.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True)
        bg.alpha_composite(rot, pos)

    # Bottom-left TRAILER badge + 2-line title
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle([(44, 412), (250, 466)], radius=10, fill=CYAN_DEEP, outline=(186, 230, 253, 255), width=3)
    f_b = load_font("Pretendard-Black.otf", 30)
    d.text((147, 439), "TRAILER", font=f_b, fill=WHITE, anchor="mm")

    f_t1 = load_font("Pretendard-Black.otf", 86)
    f_t2 = load_font("Pretendard-Black.otf", 64)
    draw_outlined_text(bg, (44, 534), "블랙2 3D 리메이크", f_t1, fill=WHITE, stroke_fill=NAVY, stroke_w=7, anchor="lm")
    draw_outlined_text(bg, (44, 628), "직접 만든 5세대 공식 트레일러", f_t2, fill=GOLD, stroke_fill=NAVY, stroke_w=6, anchor="lm")

    bg.convert("RGB").save(out_jpg, quality=94)
    print(f"  완료: {out_jpg} ({bg.size[0]}×{bg.size[1]})", flush=True)


def build_reels_cover(out_jpg: Path, qa_check_png: Path, clips_dir: Path | None = None, verify: bool = True):
    print("\n=== [5/5] 릴스 커버 생성 (1080×1920, 안전영역 y=240..1680) ===", flush=True)
    w, h = 1080, 1920
    im = Image.new("RGBA", (w, h), NAVY)
    # radial glow
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([(60, 260), (640, 840)], fill=(56, 189, 248, 65))
    gd.ellipse([(480, 1080), (1040, 1640)], fill=(14, 165, 233, 60))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    im.alpha_composite(glow)

    # Diagonal light beams
    beams = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beams)
    for x in range(-1200, 1800, 190):
        bd.polygon([(x, 0), (x + 64, 0), (x - 720 + 64, h), (x - 720, h)], fill=(56, 189, 248, 24))
    im.alpha_composite(beams)

    # Ice shards (decorative, positioned clear of main title text)
    sd = ImageDraw.Draw(im)
    shards = [
        [(915, 390), (1000, 445), (955, 535), (875, 495)],
        [(32, 1110), (96, 1152), (72, 1228), (18, 1185)],
        [(965, 1140), (1026, 1182), (1000, 1254), (942, 1214)],
    ]
    for poly in shards:
        sd.polygon(poly, fill=(125, 211, 252, 175), outline=(224, 242, 254, 220))

    # --- CRITICAL ELEMENTS ALL STRICTLY INSIDE y=240..1680 ---
    safe_bounds = []

    # 1) Top-left logo (y=265)
    logo = resize_logo(300)
    lx, ly = 64, 265
    im.alpha_composite(logo, (lx, ly))
    safe_bounds.append(("logo", ly, ly + logo.height))

    # 2) Top-right cyan TRAILER badge (y=290..372)
    bx0, by0, bx1, by1 = 758, 290, 1012, 372
    sd.rounded_rectangle([(bx0, by0), (bx1, by1)], radius=14, fill=CYAN_DEEP, outline=(186, 230, 253, 255), width=4)
    f_b = load_font("Pretendard-Black.otf", 44)
    sd.text(((bx0 + bx1) / 2, (by0 + by1) / 2), "TRAILER", font=f_b, fill=WHITE, anchor="mm")
    safe_bounds.append(("badge", by0, by1))

    # 3) Center tilted main scene with cyan neon border + place label
    cw, ch = 820, 615
    real_cover = None if verify or not clips_dir else extract_clip_frame(clips_dir / "20_black_kyurem_appear.mp4", 0.55, cw, ch)
    if real_cover is not None:
        scene_raw = real_cover
    elif PHOTO_REF.exists():
        scene_raw = Image.blend(render_photo_bg(cw, ch, PHOTO_REF), make_gradient_card(cw, ch, (23, 37, 84), (6, 182, 212), "", "", seed=3), 0.55)
        f_p = load_font("Pretendard-Black.otf", 54)
        f_s = load_font("Pretendard-SemiBold.otf", 26)
        draw_outlined_text(scene_raw, (cw / 2, ch * 0.48), "블랙큐레무 · 스카이애로우", f_p, fill=WHITE, stroke_fill=NAVY, stroke_w=5)
        draw_outlined_text(scene_raw, (cw / 2, ch * 0.59), "(실사 클립 최정점 프레임 교체)", f_s, fill=(226, 232, 240, 255), stroke_fill=NAVY, stroke_w=3)
    else:
        scene_raw = make_gradient_card(cw, ch, (23, 37, 84), (6, 182, 212), "블랙큐레무 출연씬", "(실사 클립 최정점 프레임 교체)", seed=3)
    # Place label on top-left inside scene
    f_pl = load_font("Pretendard-ExtraBold.otf", 34)
    pl_txt = "자이언트홀 · 블랙큐레무"
    pl_d = ImageDraw.Draw(scene_raw)
    plw = int(pl_d.textlength(pl_txt, font=f_pl))
    pl_d.rectangle([(24, 24), (24 + plw + 36, 84)], fill=(10, 14, 30, 230), outline=CYAN, width=3)
    pl_d.text((42, 54), pl_txt, font=f_pl, fill=WHITE, anchor="lm")

    framed = Image.new("RGBA", (cw + 24, ch + 24), (0, 0, 0, 0))
    fd = ImageDraw.Draw(framed)
    fd.rounded_rectangle([(0, 0), (cw + 23, ch + 23)], radius=22, fill=CYAN, outline=(224, 242, 254, 255), width=4)
    framed.alpha_composite(scene_raw, (12, 12))
    # glow behind frame
    rot = framed.rotate(2.6, resample=Image.Resampling.BICUBIC, expand=True)
    glow_f = Image.new("RGBA", im.size, (0, 0, 0, 0))
    rx, ry = (w - rot.width) // 2, 470
    glow_f.paste((56, 189, 248, 130), (rx, ry), rot.split()[3])
    glow_f = glow_f.filter(ImageFilter.GaussianBlur(radius=22))
    im.alpha_composite(glow_f)
    im.alpha_composite(rot, (rx, ry))
    safe_bounds.append(("center_frame", ry, ry + rot.height))

    # 4) Bottom tilted big white title (cyan shadow) + gold subtitle
    t_layer = Image.new("RGBA", (980, 270), (0, 0, 0, 0))
    f_big = load_font("Pretendard-Black.otf", 104)
    f_gold = load_font("Pretendard-Black.otf", 64)
    # cyan hard shadow behind white title
    td = ImageDraw.Draw(t_layer)
    td.text((490 + 7, 92 + 9), "블랙2 3D 리메이크", font=f_big, fill=CYAN_DEEP, stroke_width=6, stroke_fill=CYAN_DEEP, anchor="mm")
    draw_outlined_text(t_layer, (490, 92), "블랙2 3D 리메이크", f_big, fill=WHITE, stroke_fill=NAVY, stroke_w=7)
    draw_outlined_text(t_layer, (490, 200), "공식 홍보 트레일러", f_gold, fill=GOLD, stroke_fill=NAVY, stroke_w=6)
    t_rot = t_layer.rotate(2.0, resample=Image.Resampling.BICUBIC, expand=True)
    tx, ty = (w - t_rot.width) // 2, 1205
    im.alpha_composite(t_rot, (tx, ty))
    safe_bounds.append(("title_block", ty, ty + t_rot.height))

    # 5) Bottom capsule (y=1568..1646, strictly <= 1680)
    cx0, cy0, cx1, cy1 = 150, 1568, 930, 1646
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([(cx0, cy0), (cx1, cy1)], radius=39, fill=(10, 14, 30, 232), outline=(56, 189, 248, 160), width=3)
    f_cap = load_font("Pretendard-Bold.otf", 34)
    d.text((w / 2, (cy0 + cy1) / 2), "포켓몬스터 블랙2 3D 리메이크 · 트레일러", font=f_cap, fill=(226, 232, 240, 255), anchor="mm")
    safe_bounds.append(("footer_capsule", cy0, cy1))

    # Code assertion for safe zone y=240..1680
    for nm, y0, y1 in safe_bounds:
        assert y0 >= 240 and y1 <= 1680, f"안전영역(240..1680) 이탈: {nm} ({y0}..{y1})"
    print("  안전영역 y=240..1680 좌표 검증:", safe_bounds, flush=True)

    im.convert("RGB").save(out_jpg, quality=94)

    # Save visual guide copy for QA
    chk = im.copy()
    cd = ImageDraw.Draw(chk)
    for y in (240, 1680):
        for x in range(0, w, 24):
            cd.line([(x, y), (x + 14, y)], fill=(239, 68, 68, 255), width=4)
    chk.convert("RGB").save(qa_check_png)
    print(f"  완료: {out_jpg} & 가이드본 {qa_check_png}", flush=True)


def check_required_clips(clips_dir: Path) -> list[str]:
    needed = set()
    for tl in (LONG_TIMELINE, SHORT_TIMELINE, REEL_TIMELINE):
        for it in tl:
            if it["kind"] == "clip":
                needed.add(it["file"])
            elif it["kind"] == "seasons":
                needed.update(it["files"])
            elif it["kind"] == "aerial":
                for fname, *_ in AERIAL_SETS[it["grid"]]:
                    needed.add(fname)
            elif it["kind"] == "skills":
                for fname, *_ in SKILL_GRID:
                    needed.add(fname)
    return sorted(f for f in needed if not (clips_dir / f).exists())


def check_ffmpeg():
    missing = [tool for tool in ("ffmpeg", "ffprobe") if shutil.which(tool) is None]
    if missing:
        print(f"[오류] 다음 도구를 찾을 수 없습니다: {', '.join(missing)}", file=sys.stderr)
        print("Windows 설치 명령: winget install Gyan.FFmpeg (설치 후 새 터미널 열기)", file=sys.stderr)
        print("Linux 설치 명령:   sudo apt-get install -y ffmpeg", file=sys.stderr)
        sys.exit(1)


def find_bgm(explicit: str | None) -> Path | None:
    if explicit:
        p = Path(explicit)
        if p.exists():
            return p
    if BGM_DIR.exists():
        for ext in ("wav", "mp3", "m4a", "flac", "ogg", "webm"):
            cand = BGM_DIR / f"opening_cutscene.{ext}"
            if cand.exists():
                return cand
    return None


def scale_timeline(base_tl: list[dict], target_total: float) -> tuple[list[dict], float]:
    """타임라인 컷 길이를 target_total(초)에 맞춰 비례 조정한다."""
    tl = [dict(it) for it in base_tl]
    orig_total = tl[-1]["e"]
    if abs(target_total - orig_total) < 1e-6:
        return tl, orig_total
    ratio = target_total / orig_total
    cur = 0.0
    for i, it in enumerate(tl):
        d = (it["e"] - it["s"]) * ratio
        it["s"] = round(cur, 3)
        cur = target_total if i == len(tl) - 1 else cur + d
        it["e"] = round(cur, 3)
        if "stagger" in it:
            it["stagger"] = round(it["stagger"] * ratio, 3)
    return tl, target_total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips-dir", default=str(BASE / "clips"))
    ap.add_argument("--bgm", default="")
    ap.add_argument("--out-dir", default=str(BASE / "out"))
    ap.add_argument("--long-mode", choices=["72s", "44s"], default="72s", help="롱폼 길이 (72s=기본 / 44s=Opening Cutscene 원곡 1곡 맞춤)")
    ap.add_argument("--verify-layout", action="store_true")
    args = ap.parse_args()

    check_ffmpeg()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    clips_dir = Path(args.clips_dir)
    bgm_wav = find_bgm(args.bgm or None)
    if bgm_wav:
        print(f"[BGM] 사용 파일: {bgm_wav}", flush=True)
    else:
        print("[BGM] assets/bgm/opening_cutscene.* 없음 (검증용 임시 패드 또는 수동 배치 필요)", flush=True)

    if not args.verify_layout:
        missing = check_required_clips(clips_dir)
        if missing:
            print(f"[안내] 누락된 녹화 클립 {len(missing)}개 ({clips_dir}):")
            for m in missing:
                print("  -", m)
            sys.exit(2)

    long_target = 44.0 if args.long_mode == "44s" else 72.0
    long_tl, long_dur = scale_timeline(LONG_TIMELINE, long_target)
    short_tl, short_dur = scale_timeline(SHORT_TIMELINE, 24.0)
    reel_tl, reel_dur = scale_timeline(REEL_TIMELINE, 20.0)
    print(f"[구성] 무나레이션 BGM 전용 | 롱폼 {long_dur:.1f}s ({args.long_mode}) | 쇼츠 {short_dur:.1f}s (엔딩 {short_tl[-1]['s']:.1f}s) | 릴스 {reel_dur:.1f}s (CTA {reel_tl[-1]['s']:.1f}s)", flush=True)

    build_long(out_dir, clips_dir, bgm_wav, args.verify_layout, long_tl, long_dur)
    build_vertical("shorts_trailer", short_tl, short_dur, True, out_dir, clips_dir, bgm_wav, args.verify_layout)
    build_vertical("reels_trailer", reel_tl, reel_dur, False, out_dir, clips_dir, bgm_wav, args.verify_layout)
    build_youtube_thumb(out_dir / "youtube_thumb.jpg", clips_dir, args.verify_layout)
    qa_dir = BASE / "qa_frames"
    qa_dir.mkdir(parents=True, exist_ok=True)
    build_reels_cover(out_dir / "reels_cover.jpg", qa_dir / "reels_cover_safezone_check.png", clips_dir, args.verify_layout)
    print("\n모든 빌드 완료:", out_dir, flush=True)


if __name__ == "__main__":
    main()
