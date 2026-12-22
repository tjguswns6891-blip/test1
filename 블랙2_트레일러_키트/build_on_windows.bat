@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d "%~dp0"
echo ======================================================================
echo  포켓몬스터 블랙2 3D 리메이크 - 공식 홍보 트레일러 Windows 빌더 (무나레이션 · BGM 전용)
echo ======================================================================

:: 1. Python 확인
where python >nul 2>nul
if errorlevel 1 (
    echo [오류] Python이 설치되어 있지 않습니다.
    echo https://www.python.org/downloads/ 에서 Python 3.11+ 설치 후 다시 실행하세요.
    pause
    exit /b 1
)

:: 2. Pillow 확인 및 설치 안내
python -c "import PIL" >nul 2>nul
if errorlevel 1 (
    echo [안내] Pillow 패키지를 설치합니다...
    python -m pip install --upgrade pillow
    if errorlevel 1 (
        echo [오류] Pillow 설치 실패. 인터넷 연결을 확인하세요.
        pause
        exit /b 1
    )
)

:: 3. FFmpeg / FFprobe 확인
where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo [오류] ffmpeg를 찾을 수 없습니다.
    echo PowerShell에서 아래 명령으로 설치한 뒤 새 창을 열어 다시 실행하세요:
    echo   winget install Gyan.FFmpeg
    pause
    exit /b 1
)
where ffprobe >nul 2>nul
if errorlevel 1 (
    echo [오류] ffprobe를 찾을 수 없습니다. FFmpeg 설치 상태를 확인하세요.
    pause
    exit /b 1
)

:: 4. BGM 확인
set "BGM_FOUND="
for %%E in (wav mp3 m4a flac ogg webm) do (
    if exist "assets\bgm\opening_cutscene.%%E" set "BGM_FOUND=assets\bgm\opening_cutscene.%%E"
)
if not defined BGM_FOUND (
    echo [경고] assets\bgm\opening_cutscene.(wav/mp3/m4a 등^) 파일이 없습니다.
    echo        BGM: https://youtu.be/Yv5fCS3T4uY ^(Opening Cutscene, 44초^)
    echo        직접 내려받아 assets\bgm\opening_cutscene.mp3 또는 .wav 로 넣어주세요.
    echo.
    set /p CONT="BGM 없이 검증용 임시 패드로 계속할까요? (Y/N): "
    if /I not "!CONT!"=="Y" exit /b 1
)

:: 5. 롱폼 모드 선택 (기본 72s / 44초 원곡 1곡 딱 맞춤: 44s)
set "LONG_MODE=72s"
set /p LM_IN="롱폼 길이를 선택하세요 [72s=기본(자동 크로스페이드) / 44s=원곡 1곡 맞춤] (엔터=72s): "
if /I "!LM_IN!"=="44s" set "LONG_MODE=44s"
if /I "!LM_IN!"=="44" set "LONG_MODE=44s"

:: 6. 녹화 클립 폴더 확인
if not exist "clips" mkdir "clips"
if not exist "out" mkdir "out"

echo.
echo [실행] python build_trailer.py --clips-dir clips --out-dir out --long-mode !LONG_MODE!
python build_trailer.py --clips-dir clips --out-dir out --long-mode !LONG_MODE!
if errorlevel 1 (
    echo.
    echo [안내] 위 목록의 누락된 클립 MP4 파일을 clips\ 폴더에 넣은 뒤 다시 실행하세요.
    echo        레이아웃만 먼저 확인하려면: python build_trailer.py --verify-layout --out-dir out_preview --long-mode !LONG_MODE!
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo  빌드 완료! 결과물 폴더: %cd%\out
echo   - long_trailer.mp4    ^(1920x1080, 30fps, !LONG_MODE!, 무나레이션 BGM 전용, -16 LUFS^)
echo   - shorts_trailer.mp4  ^(1080x1920, 30fps, 24s, 무나레이션 BGM 전용, -16 LUFS^)
echo   - reels_trailer.mp4   ^(1080x1920, 30fps, 20s, 무나레이션 BGM 전용, -16 LUFS^)
echo   - youtube_thumb.jpg   ^(1280x720^)
echo   - reels_cover.jpg     ^(1080x1920, 안전영역 y=240..1680^)
echo ======================================================================
pause
