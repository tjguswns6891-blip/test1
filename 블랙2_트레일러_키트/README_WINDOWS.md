# 블랙2 3D 리메이크 공식 홍보 트레일러 — Windows PC 빌드 가이드 (무나레이션 · BGM 전용)

이 키트에는 **실제 한글 「포켓몬스터 블랙 2」 로고**, **Pretendard 폰트 4종**, **무나레이션 BGM 전용 렌더링 파이프라인(`build_trailer.py`)**, **제목·설명·XLINK 문서(`metadata_docs.md`)**가 들어 있습니다.

Windows PC에서 **녹화 클립(42개)**과 **BGM 파일(1개)**만 넣으면 롱폼·쇼츠·릴스·유튜브 썸네일·릴스 커버 5종이 자동으로 완성됩니다.

---

## 사전 준비 (최초 1회)

1. **Python 3.11+** 설치 (`python --version` 확인)
2. **Pillow** 설치:
   ```powershell
   python -m pip install pillow
   ```
3. **FFmpeg / FFprobe** 설치 (설치 후 터미널 새로 열기):
   ```powershell
   winget install Gyan.FFmpeg
   ffmpeg -version
   ```

---

## 3단계 실행 방법

### 1단계: 녹화 클립 42개를 `clips\` 폴더에 넣기
- `PC_HANDOFF_PROMPT.md`의 **39항목 / 42개 파일명 표**대로 `clips\`에 저장하세요.
- 기존 `Downloads\black2_video\ep1~ep6`에 조건(`1920×1080`, `?rec=1`, 도보 이동, 게임 BGM 끔, 자전거 금지)을 만족하는 클립이 있다면 복사해 파일명만 맞춰 재사용할 수 있습니다.
- `C:` 드라이브 여유 공간이 **3GB 이하**면 녹화를 멈추세요.

### 2단계: BGM 파일을 `assets\bgm\` 폴더에 넣기
- 지정 BGM: **Pokémon Black 2 Opening Cutscene** (`https://youtu.be/Yv5fCS3T4uY?si=fi9dPjREsyOdCUvM`, **44초**)
- 파일명: `assets\bgm\opening_cutscene.wav` (또는 `.mp3`, `.m4a`, `.flac`, `.ogg`, `.webm` — 자동 탐색됨)
- **롱폼 길이 선택 (`--long-mode`)**:
  - **`72s` (기본)**: 36컷 원본 호흡 그대로 유지. BGM이 44초보다 짧으면 `1.5s acrossfade`로 끊김 없이 연장합니다. (`02. Title Screen` 이어붙인 72초 파일을 넣으면 그대로 1곡으로 사용)
  - **`44s`**: 36컷을 비례 축소해 **44초 Opening Cutscene 원곡 1곡에 딱 맞춰** 초압축 트레일러로 만듭니다.
- 쇼츠(`24초`)와 릴스(`20초`)는 44초 원곡을 앞에서부터 끊김 없이 1곡으로 사용합니다. (시작 `0.4s` 페이드인 / 끝 `1.5s` 페이드아웃, `-16 LUFS` / `-1.5 dBTP` 이하)

### 3단계: `build_on_windows.bat` 실행
- `build_on_windows.bat`을 더블클릭하면 `72s` / `44s` 모드를 선택해 빌드합니다.
- PowerShell 직접 실행:
  ```powershell
  python build_trailer.py --clips-dir clips --out-dir out --long-mode 72s
  # 또는 44초 원곡 맞춤:
  python build_trailer.py --clips-dir clips --out-dir out --long-mode 44s
  ```
- 결과물은 `out\` 폴더에 생성됩니다:
  - `long_trailer.mp4` (`1920×1080`, 30fps, `72s` 또는 `44s`, H.264, AAC 48kHz, 무나레이션 BGM 전용, `-16 LUFS`, `-1.5 dBTP` 이하)
  - `shorts_trailer.mp4` (`1080×1920`, 30fps, `24s`, 무나레이션 BGM 전용, `-16 LUFS`, `-1.5 dBTP` 이하)
  - `reels_trailer.mp4` (`1080×1920`, 30fps, `20s`, 무나레이션 BGM 전용, `-16 LUFS`, `-1.5 dBTP` 이하)
  - `youtube_thumb.jpg` (`1280×720`)
  - `reels_cover.jpg` (`1080×1920`, 핵심 요소 모두 `y=240..1680` 안전영역 안)

---

## 레이아웃만 먼저 확인하고 싶을 때
```powershell
python build_trailer.py --verify-layout --out-dir out_preview
```

## 검수 체크리스트 (업로드 전 필수)
- **무나레이션(BGM 전용)**으로 깔끔하게 들리는가? (시작 `0.4s` 페이드인 / 끝 `1.5s` 페이드아웃, `-16 LUFS` / `≤ -1.5 dBTP`)
- 본편 중간에 자막이 **없는가**? (엔딩 댓글 `'블랙'` 안내 자막만 있어야 함)
- 쇼츠·릴스에 **`물풍경` 장면이 없는가**? (스카이애로우 브릿지로 교체 완료)
- 릴스 마지막에 **금색 테두리 CTA 상자(`760×200`)**가 로고/자막과 겹치지 않는가?
- 릴스 커버 주요 요소가 모두 **`y=240~1680`** 안에 있는가?
- 화면 흔들림·동행 포켓몬 이탈·겹침이 없는가?
- 설명란·캡션에 필수 3줄 면책 문구(`수익 없음, 게임 파일 미포함`)가 들어갔는가?
- **사용자 승인 전에는 절대 업로드하지 마세요.** (릴스 업로드 시 XLINK `'블랙'` 댓글 DM 설정은 `metadata_docs.md` 참고)
