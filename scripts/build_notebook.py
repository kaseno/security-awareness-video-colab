#!/usr/bin/env python3
"""Generate colab/security_video_workflow.ipynb cleanly and deterministically."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def md_cell(source: str) -> dict[str, Any]:
    lines = source.strip("\n").splitlines(keepends=True)
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": lines,
    }


def code_cell(source: str, cell_view: str | None = None) -> dict[str, Any]:
    lines = source.strip("\n").splitlines(keepends=True)
    meta: dict[str, Any] = {}
    if cell_view:
        meta["cellView"] = cell_view
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": meta,
        "outputs": [],
        "source": lines,
    }


CELL_01_INTRO = r"""
# 資安意識訓練 AI 動態短片自動化產製 Workflow（Google Colab 200 CU 專用版）

本 Notebook 專為 **Google Colab（200 CU 額度）** 設計，將單一 `storyboard.json` 自動轉換為**英語專業旁白＋繁體中文字幕＋AI 生成動態短片＋高解析度資訊圖卡**的企業級資安意識訓練影片。

### 推薦執行策略（最省 CU、零踩雷）
1. **第 0 步｜先跑 3 鏡頭實測校準（`TEST_MAX_SHOTS = 3`）**：確認當前 Colab GPU 即時 CU 費率（可於右上角 RAM/Disk 面板檢視）與單鏡耗時。
2. **第 1 步｜低耗全片預覽（`RUN_MODE = "draft_preview"`, `TEST_MAX_SHOTS = 0`）**：
   - 使用 L4（或 T4）生成 Keyframes + 平滑運鏡（Ken Burns），搭配正式英語旁白與繁中字幕；含首次下載約 **16～25 分鐘（約 0.4～0.7 CU）** 即可驗收全片節奏、發音與字幕。
3. **第 2 步｜正式 AI 動態短片產出（`RUN_MODE = "production_i2v"` 或 `"production_t2v"`）**：
   - **高性價比方案（建議）**：**Colab L4 (24GB)** + `RESOLUTION_PRESET = "480p_upscale_720p"`（19 段 AI 鏡頭總計約 1.6～2.3 小時，依 2026 參考費率約 **2.4～3.9 CU**）。
   - **原生 720P 方案**：**Colab A100 (40GB / 80GB)** + `RESOLUTION_PRESET = "720p_native"`（約 1.4～1.9 小時，A100 40GB 約 **7.2～10.4 CU**，A100 80GB 約 **10.2～17.2 CU**）。
4. **模式隔離與斷線續傳保護**：
   - 草稿與正式版分存於獨立資料夾（`clips/<RUN_MODE>_<RESOLUTION_PRESET>/`），切換至正式模式時**絕不會誤用草稿片段**。
   - 所有輸出均採「暫存檔寫入 → `ffprobe` 驗證 → 原子更名（`os.replace`）」，即使 Google Drive 斷線也不會留下壞檔。
"""

CELL_02_INSTALL = r"""
#@title 1. 安裝系統字型（繁中 Noto Sans CJK TC）、FFmpeg 與版本受控 Python 依賴（請最先執行）
import os
import subprocess
import sys

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

# 注意：此 Cell 刻意放在 import torch / diffusers 之前，以確保版本升級乾淨生效。
# 1. 安裝繁體中文字型與 FFmpeg（kokoro-onnx >= 0.4 已內建 espeakng-loader，無須額外 apt 安裝 espeak-ng）
subprocess.run(["apt-get", "-qq", "update"], check=True)
subprocess.run(["apt-get", "-qq", "-y", "install", "fonts-noto-cjk", "ffmpeg"], check=True)
subprocess.run(["fc-cache", "-fv"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# 2. 安裝版本區間受控的專案依賴（不盲目 -U 覆蓋 Colab 預裝 torch/numpy）
PINNED_PKGS = [
    "diffusers>=0.35.0,<1.0.0",
    "transformers>=4.49.0,<6.0.0",
    "accelerate>=1.3.0,<2.0.0",
    "safetensors>=0.4.5,<1.0.0",
    "sentencepiece>=0.2.0,<0.3.0",
    "protobuf>=4.25.0",
    "ftfy>=6.2.0,<7.0.0",
    "imageio>=2.34.0,<3.0.0",
    "imageio-ffmpeg>=0.5.1,<1.0.0",
    "kokoro-onnx>=0.4.0,<1.0.0",
    "soundfile>=0.12.1,<1.0.0",
    "edge-tts>=7.0.0,<8.0.0",
    "Pillow>=10.3.0",
    "packaging>=24.0",
]

diffusers_already_loaded = "diffusers" in sys.modules
subprocess.run([sys.executable, "-m", "pip", "install", "-q", *PINNED_PKGS], check=True)

# 3. 安裝 Keyframe 人臉修復依賴（GFPGAN v1.4，不阻斷主流程）
res_gf = subprocess.run(
    [sys.executable, "-m", "pip", "install", "-q", "--no-deps", "gfpgan", "basicsr", "facexlib"],
    check=False,
)
subprocess.run(
    [sys.executable, "-m", "pip", "install", "-q", "opencv-python-headless", "filterpy", "numba", "addict", "yapf", "lmdb"],
    check=False,
)
if res_gf.returncode != 0:
    print("[WARN] GFPGAN 安裝未完成，Stage 3 將自動略過人臉修復並使用原 Keyframe。")

from packaging.version import Version
import diffusers

MIN_DIFFUSERS_VER = Version("0.35.0")
if Version(diffusers.__version__) < MIN_DIFFUSERS_VER:
    if diffusers_already_loaded:
        raise SystemExit(
            f"[ACTION REQUIRED] diffusers 已於本次行程升級，但記憶體中仍載入舊版 {diffusers.__version__}。"
            "請點選 Colab 上方選單『執行階段 → 重新啟動工作階段』後，從 Cell 2 繼續執行（Drive 檔案會保留）。"
        )
    raise RuntimeError(
        f"diffusers 版本為 {diffusers.__version__}，需 >= 0.35.0 才支援 Wan2.2（I2V-A14B 與 TI2V-5B）。"
    )

print(f"環境依賴就緒！diffusers={diffusers.__version__}（支援 Wan2.2 >= 0.35.0）")
"""

CELL_03_CONFIG = r"""
#@title 2. 參數設定、Google Drive 掛載、繁中 TTC 字型與 GPU 檢查
import os
import subprocess
from pathlib import Path
from PIL import ImageFont
import torch

# === 基本專案與單元設定 ===
GITHUB_REPO_URL = "https://github.com/kaseno/security-awareness-video-colab"  #@param {type:"string"}
GITHUB_BRANCH = "main"  #@param {type:"string"}
EPISODE_ID = "ep01_91app_supply_chain_ai_attack"  #@param {type:"string"}

# === 生成模式與畫質設定 ===
RUN_MODE = "production_i2v"  #@param ["draft_preview", "production_t2v", "production_i2v"]
RESOLUTION_PRESET = "auto"  #@param ["auto", "480p_upscale_720p", "720p_native"]
NUM_INFERENCE_STEPS = 40  #@param {type:"slider", min:20, max:50, step:5}
GUIDANCE_SCALE = 5.0  #@param {type:"number"}

# === 模型與語音設定 ===
WAN_MODEL_ID = "Wan-AI/Wan2.2-I2V-A14B-Diffusers"  #@param ["Wan-AI/Wan2.2-I2V-A14B-Diffusers", "Wan-AI/Wan2.2-TI2V-5B-Diffusers"]
# 企業供應鏈安全建議：可將 revision 鎖定為特定 Hugging Face commit SHA，避免上游權重變動
WAN_MODEL_REVISION = "main"  #@param {type:"string"}
KEYFRAME_MODEL = "realvisxl_v5"  #@param ["realvisxl_v5", "sdxl_ungated", "flux_schnell_hf_token"]
FACE_RESTORE = True  #@param {type:"boolean"}
TTS_ENGINE = "kokoro_onnx"  #@param ["kokoro_onnx", "edge_tts"]
KOKORO_VOICE = "auto (use storyboard)"  #@param ["auto (use storyboard)", "am_michael", "af_bella", "af_sarah", "am_adam", "bf_emma"]
EDGE_VOICE = "auto (use storyboard)"  #@param ["auto (use storyboard)", "en-US-AndrewNeural", "en-US-AriaNeural", "en-US-GuyNeural", "en-GB-SoniaNeural"]

# === 續傳、儲存與自動釋放設定 ===
USE_GOOGLE_DRIVE = True  #@param {type:"boolean"}
DRIVE_BASE_DIR = "/content/drive/MyDrive/security_training_videos"  #@param {type:"string"}
SKIP_EXISTING = True  #@param {type:"boolean"}
AUTO_DISCONNECT_ON_FINISH = True  #@param {type:"boolean"}
TEST_MAX_SHOTS = 0  #@param {type:"integer"}  # 0 = 全部鏡頭；建議首次設為 3 實測單鏡耗時與 CU
ONLY_SHOTS = ""  #@param {type:"string"}  # 留空 = 全部；可填逗號分隔鏡頭 ID（例如 "S02,S07,S18"）做局部重跑

# 檢查 GPU 狀態（先於 MODE_TAG 判定，支援 RESOLUTION_PRESET="auto" 自動依 GPU 選擇最佳解析度）
if torch.cuda.is_available():
    GPU_NAME = torch.cuda.get_device_name(0)
    VRAM_GB = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
    print(f"GPU 已偵測：{GPU_NAME} ({VRAM_GB:.1f} GB VRAM)")
    if RUN_MODE != "draft_preview" and VRAM_GB < 20:
        print("[WARN] 目前 GPU VRAM 小於 20GB（如 T4 16GB），執行 Wan2.2 5B 可能過慢或 OOM！建議切換至 L4 (24GB) 或 A100，或先跑 draft_preview。")
else:
    GPU_NAME = "CPU"
    VRAM_GB = 0.0
    print("[WARN] 未偵測到 GPU！請至 Colab『執行階段 → 變更執行階段類型』選擇 L4 或 A100 GPU。")

EFFECTIVE_RESOLUTION = (
    ("720p_native" if VRAM_GB >= 38 else "480p_upscale_720p")
    if RESOLUTION_PRESET == "auto"
    else RESOLUTION_PRESET
)
print(f"實際解析度模式：{EFFECTIVE_RESOLUTION}（設定值={RESOLUTION_PRESET}）")

# 掛載 Google Drive（供斷線續傳與成品留存）
if USE_GOOGLE_DRIVE:
    try:
        from google.colab import drive
        drive.mount("/content/drive")
        WORK_ROOT = Path(DRIVE_BASE_DIR) / EPISODE_ID
    except Exception as exc:
        print(f"[WARN] 無法掛載 Google Drive（可能非 Colab 環境）：{exc}，改用本機 /content/work")
        WORK_ROOT = Path("/content/work") / EPISODE_ID
else:
    WORK_ROOT = Path("/content/work") / EPISODE_ID

# 依 RUN_MODE + 模型版本 + EFFECTIVE_RESOLUTION 隔離片段目錄（徹底防止草稿或不同模型版本混用！）
IS_WAN_A14B = "A14B" in WAN_MODEL_ID.upper()
MODEL_SHORT_TAG = "a14b" if IS_WAN_A14B else "5b"
MODE_TAG = RUN_MODE if RUN_MODE == "draft_preview" else f"{RUN_MODE}_{MODEL_SHORT_TAG}_{EFFECTIVE_RESOLUTION}"

REPO_DIR = Path("/content/repo")
AUDIO_DIR = WORK_ROOT / "audio"
KEYFRAME_DIR = WORK_ROOT / "keyframes"
CARD_CLIP_DIR = WORK_ROOT / "clips" / "cards"
RAW_CLIP_DIR = WORK_ROOT / "raw_clips" / MODE_TAG
AI_CLIP_DIR = WORK_ROOT / "clips" / MODE_TAG
OUTPUT_DIR = WORK_ROOT / "output"
CACHE_DIR = WORK_ROOT / "cache"

for d in (AUDIO_DIR, KEYFRAME_DIR, CARD_CLIP_DIR, RAW_CLIP_DIR, AI_CLIP_DIR, OUTPUT_DIR, CACHE_DIR):
    d.mkdir(parents=True, exist_ok=True)

# 定位 Noto Sans CJK TTC 並精準尋找繁體中文（TC）Face Index，避免誤載 index 0（JP 日文字形）
def find_tc_font_and_index() -> tuple[str, int, str, int, str]:
    bold_candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    ]
    reg_candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    ]
    bold_path = next((p for p in bold_candidates if os.path.exists(p)), "")
    reg_path = next((p for p in reg_candidates if os.path.exists(p)), bold_path)
    if not bold_path:
        out = subprocess.check_output(["fc-list", ":lang=zh-tw", "file"], text=True)
        files = [line.split(":")[0].strip() for line in out.splitlines() if line.strip()]
        if not files:
            raise RuntimeError("找不到繁體中文字型，請確認已執行 Cell 1 安裝 fonts-noto-cjk！")
        bold_path = reg_path = files[0]

    def detect_tc_index(ttc_path: str) -> tuple[int, str]:
        if not ttc_path.lower().endswith(".ttc"):
            f = ImageFont.truetype(ttc_path, size=24)
            return 0, f.getname()[0]
        for idx in range(10):
            try:
                f = ImageFont.truetype(ttc_path, size=24, index=idx)
                fam = f.getname()[0]
                if "TC" in fam:
                    return idx, fam
            except OSError:
                break
        # NotoSansCJK TTC 標準順序：JP=0, KR=1, SC=2, TC=3, HK=4
        f = ImageFont.truetype(ttc_path, size=24, index=3)
        return 3, f.getname()[0]

    bold_idx, tc_family = detect_tc_index(bold_path)
    reg_idx, _ = detect_tc_index(reg_path)
    return bold_path, bold_idx, reg_path, reg_idx, tc_family

FONT_BOLD_PATH, FONT_BOLD_INDEX, FONT_REG_PATH, FONT_REG_INDEX, FONT_TC_FAMILY = find_tc_font_and_index()
print(f"繁中字型鎖定成功：{FONT_TC_FAMILY}（Bold index={FONT_BOLD_INDEX}, Regular index={FONT_REG_INDEX}）")

print(f"工作根目錄：{WORK_ROOT}")
print(f"當前模式輸出目錄：{AI_CLIP_DIR}")
print(f"完成後自動釋放 GPU：{'啟用' if AUTO_DISCONNECT_ON_FINISH else '關閉'}")
"""

CELL_04_LOAD_STORYBOARD = r"""
#@title 3. 同步 GitHub 專案、載入 storyboard.json 與建立媒體驗證／內容快取工具
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

CACHE_MANIFEST_PATH = WORK_ROOT / "cache_manifest.json"
CACHE_MANIFEST: dict[str, str] = (
    json.loads(CACHE_MANIFEST_PATH.read_text(encoding="utf-8"))
    if CACHE_MANIFEST_PATH.exists()
    else {}
)

def save_cache_manifest() -> None:
    tmp = CACHE_MANIFEST_PATH.with_name(CACHE_MANIFEST_PATH.stem + ".tmp.json")
    tmp.write_text(json.dumps(CACHE_MANIFEST, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, CACHE_MANIFEST_PATH)

def content_hash(payload: object) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]

def probe_duration(media_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return float(out)

def probe_video_frame_count(video_path: Path) -> int:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-count_frames", "-select_streams", "v:0",
            "-show_entries", "stream=nb_read_frames",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        text=True,
    ).strip()
    return int(out)

def is_valid_media(media_path: Path, min_duration: float = 0.4, expected_frames: int | None = None) -> bool:
    # 使用 ffprobe 驗證媒體完整性（含視訊精準幀數檢查），避免 Drive FUSE 斷線壞檔或跨鏡累積漂移
    if not media_path.exists() or media_path.stat().st_size < 1024:
        return False
    try:
        if probe_duration(media_path) < min_duration:
            return False
        if expected_frames is not None and probe_video_frame_count(media_path) != expected_frames:
            return False
        return True
    except Exception:
        return False

def is_cache_hit(cache_key: str, digest: str, media_path: Path, min_duration: float = 0.4, expected_frames: int | None = None) -> bool:
    if not SKIP_EXISTING:
        return False
    if CACHE_MANIFEST.get(cache_key) != digest:
        return False
    return is_valid_media(media_path, min_duration=min_duration, expected_frames=expected_frames)

def mark_cache_valid(cache_key: str, digest: str) -> None:
    CACHE_MANIFEST[cache_key] = digest
    save_cache_manifest()

def atomic_commit_media(tmp_path: Path, final_path: Path, min_duration: float = 0.4, expected_frames: int | None = None) -> None:
    if not is_valid_media(tmp_path, min_duration=min_duration, expected_frames=expected_frames):
        actual_f = None
        if expected_frames is not None and tmp_path.exists():
            try:
                actual_f = probe_video_frame_count(tmp_path)
            except Exception:
                actual_f = -1
        tmp_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"媒體驗證失敗（檔案毀損、時長或幀數不符）：{tmp_path}（expected_frames={expected_frames}, actual={actual_f}）"
        )
    os.replace(tmp_path, final_path)

STORYBOARD_PATH: Path | None = None

if GITHUB_REPO_URL.strip():
    if (REPO_DIR / ".git").exists():
        subprocess.run(["git", "-C", str(REPO_DIR), "fetch", "origin", GITHUB_BRANCH], check=True)
        subprocess.run(["git", "-C", str(REPO_DIR), "checkout", GITHUB_BRANCH], check=True)
        subprocess.run(["git", "-C", str(REPO_DIR), "pull", "--ff-only", "origin", GITHUB_BRANCH], check=True)
    else:
        subprocess.run(
            ["git", "clone", "--branch", GITHUB_BRANCH, "--depth", "1", GITHUB_REPO_URL.strip(), str(REPO_DIR)],
            check=True,
        )
    candidate = REPO_DIR / "episodes" / EPISODE_ID / "storyboard.json"
    if candidate.exists():
        STORYBOARD_PATH = candidate

if STORYBOARD_PATH is None:
    local_candidates = [
        Path.cwd() / "episodes" / EPISODE_ID / "storyboard.json",
        WORK_ROOT / "storyboard.json",
    ]
    STORYBOARD_PATH = next((p for p in local_candidates if p.exists()), None)

if STORYBOARD_PATH is None:
    print("未設定 GITHUB_REPO_URL 且工作目錄無 storyboard.json，請直接上傳 storyboard.json：")
    from google.colab import files
    uploaded = files.upload()
    uploaded_name = next(iter(uploaded.keys()))
    STORYBOARD_PATH = WORK_ROOT / "storyboard.json"
    STORYBOARD_PATH.write_bytes(uploaded[uploaded_name])

STORYBOARD = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
SHOTS = STORYBOARD["shots"]
_only_list = [s.strip() for s in ONLY_SHOTS.split(",") if s.strip()]
if _only_list:
    _wanted = set(_only_list)
    SHOTS = [s for s in SHOTS if s["id"] in _wanted]
    if not SHOTS:
        raise ValueError(f"ONLY_SHOTS={ONLY_SHOTS!r} 找不到任何對應鏡頭！")
    print(f"[INFO] 指定鏡頭模式啟用：僅處理 {[s['id'] for s in SHOTS]}（共 {len(SHOTS)} 鏡）")
elif TEST_MAX_SHOTS and TEST_MAX_SHOTS > 0:
    print(f"[INFO] 測試模式啟用：僅處理前 {TEST_MAX_SHOTS} 個鏡頭（用於實測單鏡耗時與即時 CU 費率）")
    SHOTS = SHOTS[:TEST_MAX_SHOTS]

VIDEO_SPEC = STORYBOARD["video_spec"]
OUT_W = int(VIDEO_SPEC.get("width", 1280))
OUT_H = int(VIDEO_SPEC.get("height", 720))
FPS = int(VIDEO_SPEC.get("fps", 24))
SHOT_PAD_SEC = float(VIDEO_SPEC.get("shot_pad_seconds", 0.35))
STYLE_ANCHOR = STORYBOARD.get("style_anchor", "")
NEGATIVE_PROMPT = STORYBOARD.get("negative_prompt", "")

TTS_DEFAULTS = STORYBOARD.get("tts_defaults", {})
EFFECTIVE_KOKORO_VOICE = (
    TTS_DEFAULTS.get("kokoro_voice", "am_michael")
    if KOKORO_VOICE == "auto (use storyboard)"
    else KOKORO_VOICE
)
EFFECTIVE_EDGE_VOICE = (
    TTS_DEFAULTS.get("edge_voice", "en-US-AndrewNeural")
    if EDGE_VOICE == "auto (use storyboard)"
    else EDGE_VOICE
)
KOKORO_LANG = "en-gb" if EFFECTIVE_KOKORO_VOICE.startswith(("bf_", "bm_")) else "en-us"

ai_shots = [s for s in SHOTS if s["type"] == "ai_video"]
card_shots = [s for s in SHOTS if s["type"] == "infographic_card"]
print(f"已載入單元：{STORYBOARD['title_zh']}")
print(f"鏡頭總數：{len(SHOTS)}（AI 動態短片 {len(ai_shots)} 段 ＋ 資訊圖卡 {len(card_shots)} 張）")
print(f"英語旁白聲線：Kokoro={EFFECTIVE_KOKORO_VOICE} ({KOKORO_LANG}) / Edge={EFFECTIVE_EDGE_VOICE}")

validator = REPO_DIR / "scripts" / "validate_storyboard.py"
if validator.exists():
    subprocess.run([sys.executable, str(validator), str(STORYBOARD_PATH)], check=True)
"""

CELL_05_TTS = r"""
#@title 4. Stage 1：生成英語專業旁白（Kokoro-82M SHA256 驗證 / Edge-TTS）並量測精準秒數
import hashlib
import json
import os
import subprocess
import urllib.request
from pathlib import Path
import soundfile as sf

KOKORO_ASSETS = {
    "kokoro-v1.0.onnx": (
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
        "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    ),
    "voices-v1.0.bin": (
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    ),
}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def download_verified_asset(filename: str, url: str, expected_sha256: str) -> Path:
    dest = CACHE_DIR / filename
    if dest.exists() and sha256_file(dest) == expected_sha256:
        return dest
    tmp = CACHE_DIR / f"{filename}.tmp"
    print(f"下載並驗證 {filename}...")
    urllib.request.urlretrieve(url, tmp)
    actual = sha256_file(tmp)
    if actual != expected_sha256:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{filename} SHA256 校驗失敗！預期 {expected_sha256}，實得 {actual}")
    os.replace(tmp, dest)
    return dest

active_tts_engine = TTS_ENGINE
kokoro_instance = None

if active_tts_engine == "kokoro_onnx":
    try:
        model_path = download_verified_asset("kokoro-v1.0.onnx", *KOKORO_ASSETS["kokoro-v1.0.onnx"])
        voices_path = download_verified_asset("voices-v1.0.bin", *KOKORO_ASSETS["voices-v1.0.bin"])
        from kokoro_onnx import Kokoro
        kokoro_instance = Kokoro(str(model_path), str(voices_path))
        print(f"Kokoro-82M（SHA256 驗證通過）初始化完成，聲線：{EFFECTIVE_KOKORO_VOICE} ({KOKORO_LANG})")
    except Exception as exc:
        print(f"[WARN] Kokoro-82M 初始化失敗（{exc}），自動切換至 edge-tts ({EFFECTIVE_EDGE_VOICE})。")
        active_tts_engine = "edge_tts"

def normalize_wav_broadcast(raw_audio: Path, norm_wav: Path) -> None:
    # 標準化至 48kHz stereo、-16 LUFS（企業訓練影片廣播級響度），並保留尾部自然停頓
    tmp_wav = norm_wav.with_name(norm_wav.stem + ".tmp.wav")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(raw_audio),
            "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur={SHOT_PAD_SEC}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_wav),
        ],
        check=True,
    )
    atomic_commit_media(tmp_wav, norm_wav, min_duration=0.4)

async def synth_edge_tts(text: str, out_mp3: Path) -> None:
    import edge_tts
    rate = TTS_DEFAULTS.get("edge_rate", "+0%")
    comm = edge_tts.Communicate(text=text, voice=EFFECTIVE_EDGE_VOICE, rate=rate)
    await comm.save(str(out_mp3))

AUDIO_MANIFEST: dict[str, dict] = {}
total_audio_sec = 0.0

for shot in SHOTS:
    sid = shot["id"]
    norm_wav = AUDIO_DIR / f"{sid}.wav"
    audio_cache_key = f"audio:{sid}"
    audio_digest = content_hash({
        "narration_en": shot["narration_en"].strip(),
        "engine": active_tts_engine,
        "voice": EFFECTIVE_KOKORO_VOICE if active_tts_engine == "kokoro_onnx" else EFFECTIVE_EDGE_VOICE,
        "pad": SHOT_PAD_SEC,
        "tts_defaults": TTS_DEFAULTS,
    })
    if not is_cache_hit(audio_cache_key, audio_digest, norm_wav):
        text = shot["narration_en"].strip()
        if active_tts_engine == "kokoro_onnx" and kokoro_instance is not None:
            raw_wav = AUDIO_DIR / f"{sid}_raw.wav"
            speed = float(TTS_DEFAULTS.get("kokoro_speed", 1.0))
            samples, sr = kokoro_instance.create(text, voice=EFFECTIVE_KOKORO_VOICE, speed=speed, lang=KOKORO_LANG)
            sf.write(str(raw_wav), samples, sr)
            normalize_wav_broadcast(raw_wav, norm_wav)
            raw_wav.unlink(missing_ok=True)
        else:
            raw_mp3 = AUDIO_DIR / f"{sid}_raw.mp3"
            await synth_edge_tts(text, raw_mp3)
            normalize_wav_broadcast(raw_mp3, norm_wav)
            raw_mp3.unlink(missing_ok=True)
        mark_cache_valid(audio_cache_key, audio_digest)

    dur = probe_duration(norm_wav)
    # 計算精準整數幀對應時長（避免後續視訊/音訊跨鏡頭幀對齊漂移）
    exact_frames = max(24, int(round(dur * FPS)))
    exact_video_dur = exact_frames / FPS
    total_audio_sec += dur
    AUDIO_MANIFEST[sid] = {
        "audio_path": str(norm_wav),
        "duration": round(dur, 4),
        "video_frames": exact_frames,
        "video_duration": round(exact_video_dur, 4),
        "speech_duration": round(max(0.5, dur - SHOT_PAD_SEC), 4),
    }
    flag = ""
    if shot["type"] == "ai_video" and dur > 5.04 * 1.25:
        flag = "  <-- [WARN] 超過單段 5.04s * 1.25，後製將啟用溫和尾幀延展"
    print(f"  [{sid}] ({shot['type']:16s}) {dur:5.2f}s ({exact_frames} frames){flag}")

(WORK_ROOT / "audio_manifest.json").write_text(
    json.dumps(AUDIO_MANIFEST, ensure_ascii=False, indent=2), encoding="utf-8"
)
mm, ss = divmod(int(round(total_audio_sec)), 60)
print(f"\nStage 1 完成！精準全片總長：{total_audio_sec:.1f} 秒（約 {mm:02d}:{ss:02d}）")
"""

CELL_06_CARDS = r"""
#@title 5. Stage 2：程式化渲染高解析度繁體中文資訊圖卡（1280×720，Noto Sans CJK TC）
import re
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD_PATH if bold else FONT_REG_PATH
    idx = FONT_BOLD_INDEX if bold else FONT_REG_INDEX
    return ImageFont.truetype(path, size=size, index=idx)

def tokenize_mixed_text(text: str) -> list[str]:
    # 將連續 ASCII 英數單字、千分位數字（4,798,255）、日期與 Email 視為完整單位，防止中途斷裂
    return re.findall(r"[A-Za-z0-9,._:@/#+-]+|\s+|.", text)

def wrap_text_px(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    tokens = tokenize_mixed_text(text)
    lines: list[str] = []
    current = ""
    for tok in tokens:
        if not current and tok.isspace():
            continue
        candidate = current + tok
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = candidate
        elif not current:
            # 單一超長 token 才退回逐字切分
            for ch in tok:
                c2 = current + ch
                b2 = draw.textbbox((0, 0), c2, font=font)
                if b2[2] - b2[0] <= max_width or not current:
                    current = c2
                else:
                    lines.append(current.rstrip())
                    current = ch
        else:
            lines.append(current.rstrip())
            current = "" if tok.isspace() else tok
    if current.strip():
        lines.append(current.rstrip())
    return lines

def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

def create_bg_canvas(w: int, h: int, accent_hex: str) -> Image.Image:
    # 建立深海藍資安紀實背景與細緻網格光暈
    img = Image.new("RGB", (w, h), (10, 17, 32))
    draw = ImageDraw.Draw(img, "RGBA")
    ar, ag, ab = hex_to_rgb(accent_hex)

    draw.ellipse((-180, -180, 520, 420), fill=(ar, ag, ab, 28))
    draw.ellipse((w - 420, h - 320, w + 180, h + 180), fill=(56, 189, 248, 22))

    for gx in range(0, w, 64):
        draw.line([(gx, 0), (gx, h)], fill=(255, 255, 255, 8), width=1)
    for gy in range(0, h, 64):
        draw.line([(0, gy), (w, gy)], fill=(255, 255, 255, 8), width=1)

    draw.rectangle([(0, 0), (w, 6)], fill=(ar, ag, ab, 255))
    return img

def draw_badge(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, accent_hex: str) -> None:
    font = load_font(21, bold=True)
    ar, ag, ab = hex_to_rgb(accent_hex)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 18, 8
    draw.rounded_rectangle(
        [(x, y), (x + tw + pad_x * 2, y + th + pad_y * 2)],
        radius=8,
        fill=(ar, ag, ab, 40),
        outline=(ar, ag, ab, 200),
        width=2,
    )
    draw.text((x + pad_x, y + pad_y - 2), text, font=font, fill=(240, 248, 255))

def render_card_png(shot: dict, out_png: Path) -> None:
    card = shot["card"]
    layout = card["layout"]
    accent = card.get("accent_color", "#38BDF8")
    ar, ag, ab = hex_to_rgb(accent)

    img = create_bg_canvas(OUT_W, OUT_H, accent)
    draw = ImageDraw.Draw(img, "RGBA")

    # 底部保留 >= 145px 安全區給繁體中文字幕（y <= 575），確保零重疊
    if layout in ("title", "closing"):
        draw_badge(draw, 84, 86, card.get("badge", ""), accent)
        f_title = load_font(50, bold=True)
        f_sub = load_font(28, bold=False)
        f_contact = load_font(22, bold=True)
        f_foot = load_font(20, bold=False)

        y = 166
        for line in wrap_text_px(draw, card["headline"], f_title, OUT_W - 168):
            draw.text((84, y), line, font=f_title, fill=(248, 250, 252))
            y += 68

        if card.get("subheadline"):
            y += 12
            for line in wrap_text_px(draw, card["subheadline"], f_sub, OUT_W - 168):
                draw.text((84, y), line, font=f_sub, fill=(186, 230, 253))
                y += 42

        if card.get("contact"):
            cy = max(y + 22, 412)
            draw.rounded_rectangle(
                [(84, cy), (OUT_W - 84, cy + 72)],
                radius=12,
                fill=(ar, ag, ab, 35),
                outline=(ar, ag, ab, 210),
                width=2,
            )
            clines = wrap_text_px(draw, f"● {card['contact']}", f_contact, OUT_W - 210)
            ty = cy + (18 if len(clines) == 1 else 10)
            for line in clines[:2]:
                draw.text((106, ty), line, font=f_contact, fill=(240, 249, 255))
                ty += 28

        if card.get("footer"):
            draw.line([(84, 520), (OUT_W - 84, 520)], fill=(255, 255, 255, 45), width=2)
            draw.text((84, 534), card["footer"], font=f_foot, fill=(148, 163, 184))

    elif layout == "metrics":
        draw_badge(draw, 68, 42, card.get("badge", ""), accent)
        f_head = load_font(36, bold=True)
        draw.text((68, 102), card["headline"], font=f_head, fill=(248, 250, 252))

        metrics = card.get("metrics", [])
        n = max(1, len(metrics))
        gap = 22
        box_w = (OUT_W - 136 - gap * (n - 1)) // n
        f_val = load_font(46, bold=True)
        f_lbl = load_font(21, bold=False)

        for i, m in enumerate(metrics):
            bx = 68 + i * (box_w + gap)
            by, bh = 172, 198
            draw.rounded_rectangle(
                [(bx, by), (bx + box_w, by + bh)],
                radius=16,
                fill=(15, 23, 42, 225),
                outline=(ar, ag, ab, 175),
                width=2,
            )
            draw.text((bx + 24, by + 26), m["value"], font=f_val, fill=(ar, ag, ab))
            ly = by + 106
            for line in wrap_text_px(draw, m["label"], f_lbl, box_w - 48):
                draw.text((bx + 24, ly), line, font=f_lbl, fill=(226, 232, 240))
                ly += 30

        f_note = load_font(20, bold=True)
        if card.get("note_risk"):
            draw.rounded_rectangle([(68, 396), (OUT_W - 68, 460)], radius=10, fill=(239, 68, 68, 35), outline=(239, 68, 68, 170), width=2)
            rlines = wrap_text_px(draw, f"▲ {card['note_risk']}", f_note, OUT_W - 176)
            ry = 415 if len(rlines) == 1 else 404
            for line in rlines[:2]:
                draw.text((88, ry), line, font=f_note, fill=(254, 202, 202))
                ry += 25
        if card.get("note_ok"):
            draw.rounded_rectangle([(68, 474), (OUT_W - 68, 538)], radius=10, fill=(16, 185, 129, 35), outline=(16, 185, 129, 175), width=2)
            olines = wrap_text_px(draw, f"● {card['note_ok']}", f_note, OUT_W - 176)
            oy = 493 if len(olines) == 1 else 482
            for line in olines[:2]:
                draw.text((88, oy), line, font=f_note, fill=(167, 243, 208))
                oy += 25

    elif layout == "timeline":
        draw_badge(draw, 56, 42, card.get("badge", ""), accent)
        f_head = load_font(34, bold=True)
        draw.text((56, 100), card["headline"], font=f_head, fill=(248, 250, 252))

        events = card.get("events", [])
        n = max(1, len(events))
        margin = 56
        gap = 14
        col_w = (OUT_W - 2 * margin - gap * (n - 1)) // n
        line_y = 242

        centers = [margin + i * (col_w + gap) + col_w // 2 for i in range(n)]
        if n > 1:
            draw.line([(centers[0], line_y), (centers[-1], line_y)], fill=(ar, ag, ab, 210), width=5)

        f_date = load_font(28, bold=True)
        f_et = load_font(21, bold=True)
        f_ed = load_font(18, bold=False)

        for i, ev in enumerate(events):
            bx = margin + i * (col_w + gap)
            cx = centers[i]
            draw.ellipse([(cx - 13, line_y - 13), (cx + 13, line_y + 13)], fill=(ar, ag, ab, 255), outline=(248, 250, 252, 255), width=3)

            db = draw.textbbox((0, 0), ev["date"], font=f_date)
            draw.text((cx - (db[2] - db[0]) // 2, line_y - 58), ev["date"], font=f_date, fill=(253, 224, 71))

            draw.rounded_rectangle(
                [(bx, line_y + 32), (bx + col_w, 548)],
                radius=12,
                fill=(15, 23, 42, 225),
                outline=(148, 163, 184, 95),
                width=1,
            )
            ty = line_y + 48
            for line in wrap_text_px(draw, ev["title"], f_et, col_w - 24):
                draw.text((bx + 12, ty), line, font=f_et, fill=(248, 250, 252))
                ty += 28
            ty += 8
            for line in wrap_text_px(draw, ev["desc"], f_ed, col_w - 24):
                draw.text((bx + 12, ty), line, font=f_ed, fill=(203, 213, 225))
                ty += 25

    elif layout == "attack_chain":
        draw_badge(draw, 68, 42, card.get("badge", ""), accent)
        f_head = load_font(34, bold=True)
        draw.text((68, 100), card["headline"], font=f_head, fill=(248, 250, 252))

        steps = card.get("steps", [])
        n = max(1, len(steps))
        gap = 44
        box_w = (OUT_W - 136 - gap * (n - 1)) // n
        f_st = load_font(19, bold=True)
        f_ti = load_font(25, bold=True)
        f_de = load_font(20, bold=False)

        for i, st in enumerate(steps):
            bx = 68 + i * (box_w + gap)
            by, bh = 180, 254
            draw.rounded_rectangle(
                [(bx, by), (bx + box_w, by + bh)],
                radius=16,
                fill=(15, 23, 42, 228),
                outline=(ar, ag, ab, 190),
                width=2,
            )
            draw.text((bx + 22, by + 20), st["step"], font=f_st, fill=(ar, ag, ab))
            ty = by + 58
            for line in wrap_text_px(draw, st["title"], f_ti, box_w - 44):
                draw.text((bx + 22, ty), line, font=f_ti, fill=(248, 250, 252))
                ty += 34
            ty += 10
            for line in wrap_text_px(draw, st["desc"], f_de, box_w - 44):
                draw.text((bx + 22, ty), line, font=f_de, fill=(203, 213, 225))
                ty += 28

            if i < n - 1:
                ax1 = bx + box_w + 8
                ax2 = bx + box_w + gap - 10
                ay = by + bh // 2
                draw.line([(ax1, ay), (ax2, ay)], fill=(248, 113, 113, 255), width=4)
                draw.polygon([(ax2, ay), (ax2 - 12, ay - 8), (ax2 - 12, ay + 8)], fill=(248, 113, 113, 255))

        if card.get("callout"):
            f_cal = load_font(21, bold=True)
            draw.rounded_rectangle(
                [(68, 464), (OUT_W - 68, 536)],
                radius=12,
                fill=(239, 68, 68, 45),
                outline=(248, 113, 113, 210),
                width=2,
            )
            clines = wrap_text_px(draw, f"▲ {card['callout']}", f_cal, OUT_W - 180)
            cy = 486 if len(clines) == 1 else 473
            for line in clines[:2]:
                draw.text((90, cy), line, font=f_cal, fill=(254, 226, 226))
                cy += 27

    elif layout == "checklist":
        draw_badge(draw, 68, 38, card.get("badge", ""), accent)
        f_head = load_font(33, bold=True)
        draw.text((68, 92), card["headline"], font=f_head, fill=(248, 250, 252))

        items = card.get("items", [])
        f_num = load_font(26, bold=True)
        f_it = load_font(23, bold=True)
        f_id = load_font(19, bold=False)

        col_w = (OUT_W - 136 - 22) // 2
        row_h = 182
        for idx, it in enumerate(items[:4]):
            col = idx % 2
            row = idx // 2
            bx = 68 + col * (col_w + 22)
            by = 158 + row * (row_h + 18)
            draw.rounded_rectangle(
                [(bx, by), (bx + col_w, by + row_h)],
                radius=14,
                fill=(15, 23, 42, 225),
                outline=(ar, ag, ab, 175),
                width=2,
            )
            draw.text((bx + 20, by + 18), it["num"], font=f_num, fill=(ar, ag, ab))
            draw.text((bx + 70, by + 20), it["title"], font=f_it, fill=(248, 250, 252))
            ty = by + 68
            for line in wrap_text_px(draw, it["desc"], f_id, col_w - 40):
                draw.text((bx + 20, ty), line, font=f_id, fill=(203, 213, 225))
                ty += 28

    tmp_png = out_png.with_name(out_png.stem + ".tmp.png")
    img.save(str(tmp_png), format="PNG")
    os.replace(tmp_png, out_png)

def animate_png_to_clip(png_path: Path, out_mp4: Path, target_frames: int, ken_burns: bool = False) -> None:
    # 將靜態圖卡或草稿 Keyframe 轉為精準整數幀的 1280×720 24fps 視訊片段（無音軌）
    duration = target_frames / FPS
    tmp_mp4 = out_mp4.with_name(out_mp4.stem + ".tmp.mp4")
    if ken_burns:
        vf = (
            f"scale=1920:1080:flags=lanczos,"
            f"zoompan=z='min(zoom+0.00045,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={target_frames}:s={OUT_W}x{OUT_H}:fps={FPS},"
            f"fade=t=in:st=0:d=0.25,fade=t=out:st={max(0.2, duration - 0.25):.3f}:d=0.25,format=yuv420p"
        )
    else:
        vf = (
            f"scale={OUT_W}:{OUT_H}:flags=lanczos,"
            f"fade=t=in:st=0:d=0.25,fade=t=out:st={max(0.2, duration - 0.25):.3f}:d=0.25,format=yuv420p"
        )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", str(png_path),
            "-frames:v", str(target_frames),
            "-vf", vf,
            "-r", str(FPS),
            "-video_track_timescale", "24000",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an",
            str(tmp_mp4),
        ],
        check=True,
    )
    atomic_commit_media(tmp_mp4, out_mp4, min_duration=max(0.4, duration * 0.8), expected_frames=target_frames)

for shot in SHOTS:
    if shot["type"] != "infographic_card":
        continue
    sid = shot["id"]
    out_mp4 = CARD_CLIP_DIR / f"{sid}.mp4"
    card_png = KEYFRAME_DIR / f"{sid}_card.png"
    target_frames = AUDIO_MANIFEST[sid]["video_frames"]
    dur = AUDIO_MANIFEST[sid]["video_duration"]
    card_cache_key = f"card:{sid}"
    card_digest = content_hash({"card": shot["card"], "frames": target_frames, "w": OUT_W, "h": OUT_H, "fps": FPS})

    if is_cache_hit(card_cache_key, card_digest, out_mp4, min_duration=dur * 0.85, expected_frames=target_frames):
        print(f"  [{sid}] 資訊圖卡已存在且內容雜湊與幀數驗證通過，略過")
        continue

    render_card_png(shot, card_png)
    animate_png_to_clip(card_png, out_mp4, target_frames, ken_burns=False)
    mark_cache_valid(card_cache_key, card_digest)
    print(f"  [{sid}] 資訊圖卡渲染完成 ({dur:.2f}s / {target_frames}f) -> {out_mp4.name}")

print("Stage 2 資訊圖卡渲染完成！")
"""

CELL_07_KEYFRAMES = r"""
#@title 6. Stage 3：生成視覺 Keyframes（RealVisXL V5.0 / SDXL / FLUX ＋ GFPGAN v1.4 五官精修）
import gc
import os
import sys
import urllib.request
import torch
from PIL import Image, ImageOps

GFPGAN_MODEL_URL = "https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth"

if RUN_MODE in ("draft_preview", "production_i2v"):
    def kf_digest_for(shot: dict) -> str:
        return content_hash({
            "image_prompt": shot["image_prompt"],
            "style_anchor": STYLE_ANCHOR,
            "negative_prompt": NEGATIVE_PROMPT,
            "seed": int(shot.get("seed", 42)),
            "model": KEYFRAME_MODEL,
            "face_restore": bool(FACE_RESTORE),
            "w": OUT_W,
            "h": OUT_H,
        })

    pending_kf = [
        s for s in SHOTS
        if s["type"] == "ai_video"
        and not (
            SKIP_EXISTING
            and CACHE_MANIFEST.get(f"kf:{s['id']}") == kf_digest_for(s)
            and (KEYFRAME_DIR / f"{s['id']}.png").exists()
            and (KEYFRAME_DIR / f"{s['id']}.png").stat().st_size > 10_000
        )
    ]

    if pending_kf:
        print(f"準備生成 {len(pending_kf)} 張 Keyframe（模型：{KEYFRAME_MODEL}｜GFPGAN={FACE_RESTORE}）...")
        if KEYFRAME_MODEL == "flux_schnell_hf_token":
            try:
                from google.colab import userdata
                hf_token = userdata.get("HF_TOKEN")
            except Exception:
                hf_token = os.environ.get("HF_TOKEN")
            if not hf_token:
                raise RuntimeError("選擇 flux_schnell_hf_token 需於 Colab Secrets 設定 HF_TOKEN（並於 Hugging Face 同意 FLUX.1-schnell 條款），或改用 realvisxl_v5。")
            from diffusers import FluxPipeline
            kf_pipe = FluxPipeline.from_pretrained(
                "black-forest-labs/FLUX.1-schnell",
                torch_dtype=torch.bfloat16,
                token=hf_token,
            )
            kf_pipe.enable_model_cpu_offload()
            is_flux = True
            kf_steps, kf_guidance = 4, 0.0
        elif KEYFRAME_MODEL == "realvisxl_v5":
            from diffusers import DPMSolverMultistepScheduler, StableDiffusionXLPipeline
            kf_pipe = StableDiffusionXLPipeline.from_pretrained(
                "SG161222/RealVisXL_V5.0",
                torch_dtype=torch.float16,
                variant="fp16",
                use_safetensors=True,
            )
            kf_pipe.scheduler = DPMSolverMultistepScheduler.from_config(
                kf_pipe.scheduler.config,
                use_karras_sigmas=True,
            )
            if VRAM_GB >= 20:
                kf_pipe.to("cuda")
            else:
                kf_pipe.enable_model_cpu_offload()
            is_flux = False
            kf_steps, kf_guidance = 30, 5.0
        else:
            from diffusers import StableDiffusionXLPipeline
            kf_pipe = StableDiffusionXLPipeline.from_pretrained(
                "stabilityai/stable-diffusion-xl-base-1.0",
                torch_dtype=torch.float16,
                variant="fp16",
                use_safetensors=True,
            )
            if VRAM_GB >= 20:
                kf_pipe.to("cuda")
            else:
                kf_pipe.enable_model_cpu_offload()
            is_flux = False
            kf_steps, kf_guidance = 28, 6.5

        face_restorer = None
        if FACE_RESTORE:
            try:
                import torchvision.transforms.functional as _tvf
                sys.modules.setdefault("torchvision.transforms.functional_tensor", _tvf)
                import cv2
                import numpy as np
                from gfpgan import GFPGANer

                gfpgan_weights = CACHE_DIR / "GFPGANv1.4.pth"
                if not gfpgan_weights.exists() or gfpgan_weights.stat().st_size < 10_000_000:
                    tmp_w = CACHE_DIR / "GFPGANv1.4.pth.tmp"
                    print("下載 GFPGANv1.4.pth 人臉修復權重...")
                    urllib.request.urlretrieve(GFPGAN_MODEL_URL, tmp_w)
                    os.replace(tmp_w, gfpgan_weights)
                face_restorer = GFPGANer(
                    model_path=str(gfpgan_weights),
                    upscale=1,
                    arch="clean",
                    channel_multiplier=2,
                    bg_upsampler=None,
                )
                print("GFPGAN v1.4 人臉精修器初始化完成！")
            except Exception as exc:
                print(f"[WARN] GFPGAN 初始化失敗（{exc}），將保留原 Keyframe 繼續執行。")
                face_restorer = None

        for shot in pending_kf:
            sid = shot["id"]
            out_png = KEYFRAME_DIR / f"{sid}.png"
            tmp_png = out_png.with_name(out_png.stem + ".tmp.png")
            full_prompt = f"{shot['image_prompt']}. {STYLE_ANCHOR}"
            seed = int(shot.get("seed", 42))
            gen = torch.Generator(device="cpu").manual_seed(seed)

            if is_flux:
                img = kf_pipe(
                    prompt=full_prompt,
                    width=1280,
                    height=720,
                    guidance_scale=0.0,
                    num_inference_steps=4,
                    max_sequence_length=256,
                    generator=gen,
                ).images[0]
            else:
                raw_img = kf_pipe(
                    prompt=full_prompt,
                    negative_prompt=NEGATIVE_PROMPT,
                    width=1344,
                    height=768,
                    num_inference_steps=kf_steps,
                    guidance_scale=kf_guidance,
                    generator=gen,
                ).images[0]
                # 等比例置中裁切至 1280×720（避免非等比拉伸變形）
                img = ImageOps.fit(raw_img, (OUT_W, OUT_H), method=Image.Resampling.LANCZOS)

            if face_restorer is not None:
                try:
                    img_bgr = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
                    _, restored_faces, restored_bgr = face_restorer.enhance(
                        img_bgr,
                        has_aligned=False,
                        only_center_face=False,
                        paste_back=True,
                        weight=0.55,
                    )
                    if restored_bgr is not None and restored_faces:
                        img = Image.fromarray(cv2.cvtColor(restored_bgr, cv2.COLOR_BGR2RGB))
                        print(f"  [{sid}] GFPGAN 已修復 {len(restored_faces)} 張人臉五官！")
                except Exception as exc:
                    print(f"  [WARN] [{sid}] GFPGAN 修復略過：{exc}")

            img.save(str(tmp_png), format="PNG")
            os.replace(tmp_png, out_png)
            mark_cache_valid(f"kf:{sid}", kf_digest_for(shot))
            print(f"  [{sid}] Keyframe 完成 -> {out_png.name}")

        if face_restorer is not None:
            del face_restorer
        del kf_pipe
        gc.collect()
        torch.cuda.empty_cache()
    else:
        print("所有 Keyframe 皆已存在，略過生成。")

    if RUN_MODE == "draft_preview":
        print(f"draft_preview 模式：使用 Keyframe Ken Burns 運鏡產出預覽片段（輸出至 {AI_CLIP_DIR}）...")
        for shot in SHOTS:
            if shot["type"] != "ai_video":
                continue
            sid = shot["id"]
            out_mp4 = AI_CLIP_DIR / f"{sid}.mp4"
            target_frames = AUDIO_MANIFEST[sid]["video_frames"]
            dur = AUDIO_MANIFEST[sid]["video_duration"]
            draft_key = f"clip:{MODE_TAG}:{sid}"
            draft_digest = content_hash({"kf": kf_digest_for(shot), "frames": target_frames})
            if is_cache_hit(draft_key, draft_digest, out_mp4, min_duration=dur * 0.85, expected_frames=target_frames):
                continue
            animate_png_to_clip(KEYFRAME_DIR / f"{sid}.png", out_mp4, target_frames, ken_burns=True)
            mark_cache_valid(draft_key, draft_digest)
            print(f"  [{sid}] Draft 預覽片段完成 ({dur:.2f}s / {target_frames}f)")
else:
    print(f"目前為 {RUN_MODE} 模式，略過 Keyframe 生成，直接進入文字生影片（T2V）。")
"""

CELL_08_AI_VIDEO = r"""
#@title 7. Stage 4：AI 動態短片生成（Wan2.2-I2V-A14B / Wan2.2-TI2V-5B）
import gc
import inspect
import math
import os
import subprocess
import time
import torch
from PIL import Image, ImageOps
from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanPipeline
from diffusers.utils import export_to_video

def snap_num_frames_wan(target_seconds: float, fps: int = 24, min_frames: int = 49, max_frames: int = 121) -> int:
    # Wan VAE 時間壓縮倍率為 4，num_frames 必須符合 4k + 1（如 49, 73, 81, 97, 121）
    raw = int(math.ceil(target_seconds * fps))
    snapped = ((max(1, raw - 1) + 3) // 4) * 4 + 1
    return max(min_frames, min(max_frames, snapped))

def sync_and_upscale_clip(raw_mp4: Path, out_mp4: Path, target_frames: int) -> None:
    # 將 Wan 原始片段等比升頻裁切至 1280×720@24fps，並精準對齊目標整數幀數
    target_dur = target_frames / FPS
    src_dur = probe_duration(raw_mp4)
    ratio = target_dur / max(0.1, src_dur)
    tmp_mp4 = out_mp4.with_name(out_mp4.stem + ".tmp.mp4")

    scale_filter = (
        f"scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={OUT_W}:{OUT_H},unsharp=3:3:0.35:3:3:0.0"
    )
    fade_filter = f"fade=t=in:st=0:d=0.2,fade=t=out:st={max(0.2, target_dur - 0.2):.3f}:d=0.2,format=yuv420p"

    if ratio <= 1.0:
        # 加上 tpad=stop_duration=1 再由 -frames:v 精確截斷，保證任何情況都絕不少幀
        vf = f"tpad=stop_mode=clone:stop_duration=1.0,{scale_filter},{fade_filter}"
    elif ratio <= 1.25:
        vf = f"setpts={ratio:.4f}*PTS,tpad=stop_mode=clone:stop_duration=1.0,{scale_filter},{fade_filter}"
    else:
        # 旁白顯著長於 5.04s 時：使用 1.15x 溫和減速 + 尾幀淡出延展（避免人物倒放穿幫）
        slow_dur = src_dur * 1.15
        pad_sec = max(1.0, target_dur - slow_dur + 0.5)
        print(f"    [INFO] 音訊 {target_dur:.2f}s > 片段 {src_dur:.2f}s * 1.25，啟用 1.15x 減速 + 尾幀淡出延展")
        vf = f"setpts=1.15*PTS,tpad=stop_mode=clone:stop_duration={pad_sec:.3f},{scale_filter},{fade_filter}"

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(raw_mp4),
            "-vf", vf,
            "-r", str(FPS),
            "-video_track_timescale", "24000",
            "-frames:v", str(target_frames),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an",
            str(tmp_mp4),
        ],
        check=True,
    )
    atomic_commit_media(tmp_mp4, out_mp4, min_duration=max(0.4, target_dur * 0.85), expected_frames=target_frames)

if RUN_MODE in ("production_t2v", "production_i2v"):
    def ai_clip_digest_for(shot: dict) -> str:
        sid = shot["id"]
        return content_hash({
            "mode": MODE_TAG,
            "model": WAN_MODEL_ID,
            "rev": WAN_MODEL_REVISION,
            "steps": int(NUM_INFERENCE_STEPS),
            "guidance": float(GUIDANCE_SCALE),
            "video_prompt": shot["video_prompt"],
            "style_anchor": STYLE_ANCHOR,
            "negative_prompt": NEGATIVE_PROMPT,
            "seed": int(shot.get("seed", 42)),
            "frames": AUDIO_MANIFEST[sid]["video_frames"],
            "kf": CACHE_MANIFEST.get(f"kf:{sid}", "") if RUN_MODE == "production_i2v" else "",
        })

    pending_ai = [
        s for s in SHOTS
        if s["type"] == "ai_video"
        and not is_cache_hit(
            f"clip:{MODE_TAG}:{s['id']}",
            ai_clip_digest_for(s),
            AI_CLIP_DIR / f"{s['id']}.mp4",
            min_duration=AUDIO_MANIFEST[s["id"]]["video_duration"] * 0.85,
            expected_frames=AUDIO_MANIFEST[s["id"]]["video_frames"],
        )
    ]

    if pending_ai:
        t0_all = time.time()
        print(f"載入 {WAN_MODEL_ID} (rev={WAN_MODEL_REVISION})｜模式={RUN_MODE}｜待生成={len(pending_ai)} 段...")
        vae = AutoencoderKLWan.from_pretrained(
            WAN_MODEL_ID, subfolder="vae", revision=WAN_MODEL_REVISION, torch_dtype=torch.float32
        )

        if RUN_MODE == "production_i2v":
            wan_pipe = WanImageToVideoPipeline.from_pretrained(
                WAN_MODEL_ID, vae=vae, revision=WAN_MODEL_REVISION, torch_dtype=torch.bfloat16
            )
        else:
            wan_pipe = WanPipeline.from_pretrained(
                WAN_MODEL_ID, vae=vae, revision=WAN_MODEL_REVISION, torch_dtype=torch.bfloat16
            )

        if hasattr(wan_pipe.vae, "enable_tiling"):
            wan_pipe.vae.enable_tiling()
        if hasattr(wan_pipe.vae, "enable_slicing"):
            wan_pipe.vae.enable_slicing()
        if (not IS_WAN_A14B) and VRAM_GB >= 70:
            wan_pipe.to("cuda")
            print("偵測到 >=70GB VRAM（如 A100 80GB），已啟用全 GPU 駐留加速 + VAE Tiling。")
        else:
            wan_pipe.enable_model_cpu_offload()
            print(f"GPU VRAM={VRAM_GB:.1f}GB｜模型={'A14B MoE' if IS_WAN_A14B else '5B'}，已啟用 enable_model_cpu_offload() + VAE Tiling。")

        wan_native_fps = 16 if IS_WAN_A14B else FPS
        wan_max_frames = 81 if IS_WAN_A14B else 121
        pipe_call_params = set(inspect.signature(wan_pipe.__call__).parameters.keys())
        effective_guidance = 3.5 if (IS_WAN_A14B and abs(float(GUIDANCE_SCALE) - 5.0) < 1e-6) else float(GUIDANCE_SCALE)
        print(f"Wan 原生幀率：{wan_native_fps} fps（max_frames={wan_max_frames}）｜guidance_scale={effective_guidance}")

        mod_value = wan_pipe.vae_scale_factor_spatial * wan_pipe.transformer.config.patch_size[1]
        if EFFECTIVE_RESOLUTION == "720p_native":
            gen_w = (1280 // mod_value) * mod_value
            gen_h = (720 // mod_value) * mod_value if IS_WAN_A14B else (704 // mod_value) * mod_value
        else:
            gen_w = (832 // mod_value) * mod_value
            gen_h = (480 // mod_value) * mod_value
        print(f"生成解析度：{gen_w}×{gen_h}（mod_value={mod_value}），後製輸出：{OUT_W}×{OUT_H}@{FPS}fps")

        for idx, shot in enumerate(pending_ai, start=1):
            sid = shot["id"]
            raw_mp4 = RAW_CLIP_DIR / f"{sid}_raw.mp4"
            out_mp4 = AI_CLIP_DIR / f"{sid}.mp4"
            target_frames = AUDIO_MANIFEST[sid]["video_frames"]
            target_dur = AUDIO_MANIFEST[sid]["video_duration"]
            n_frames = snap_num_frames_wan(target_dur, fps=wan_native_fps, min_frames=49, max_frames=wan_max_frames)

            t_shot = time.time()
            print(f"[{idx}/{len(pending_ai)}] 生成 {sid}（target={target_dur:.2f}s / {target_frames}f, wan={n_frames}f@{wan_native_fps}fps）...")

            raw_key = f"raw:{MODE_TAG}:{sid}"
            raw_digest = content_hash({
                "model": WAN_MODEL_ID,
                "rev": WAN_MODEL_REVISION,
                "video_prompt": shot["video_prompt"],
                "style_anchor": STYLE_ANCHOR,
                "negative_prompt": NEGATIVE_PROMPT,
                "seed": int(shot.get("seed", 42)),
                "n_frames": n_frames,
                "wan_fps": wan_native_fps,
                "gen_w": gen_w,
                "gen_h": gen_h,
                "steps": int(NUM_INFERENCE_STEPS),
                "guidance": effective_guidance,
                "kf": CACHE_MANIFEST.get(f"kf:{sid}", "") if RUN_MODE == "production_i2v" else "",
            })
            if not is_cache_hit(raw_key, raw_digest, raw_mp4, min_duration=1.0):
                full_prompt = f"{shot['video_prompt']}. {STYLE_ANCHOR}"
                gen = torch.Generator(device="cuda").manual_seed(int(shot.get("seed", 42)))

                kwargs = dict(
                    prompt=full_prompt,
                    negative_prompt=NEGATIVE_PROMPT,
                    height=gen_h,
                    width=gen_w,
                    num_frames=n_frames,
                    guidance_scale=effective_guidance,
                    num_inference_steps=int(NUM_INFERENCE_STEPS),
                    generator=gen,
                )
                if IS_WAN_A14B and "guidance_scale_2" in pipe_call_params:
                    kwargs["guidance_scale_2"] = effective_guidance
                if RUN_MODE == "production_i2v":
                    kf_path = KEYFRAME_DIR / f"{sid}.png"
                    if not kf_path.exists():
                        raise FileNotFoundError(f"找不到 {sid} 的 Keyframe：{kf_path}，請先執行 Stage 3。")
                    # 等比例置中裁切至 gen_w×gen_h，不拉伸變形
                    kwargs["image"] = ImageOps.fit(Image.open(kf_path).convert("RGB"), (gen_w, gen_h), method=Image.Resampling.LANCZOS)

                try:
                    frames = wan_pipe(**kwargs).frames[0]
                except torch.cuda.OutOfMemoryError:
                    print("    [WARN] 偵測到 CUDA OOM，自動切換 sequential_cpu_offload 並重試本鏡頭...")
                    gc.collect()
                    torch.cuda.empty_cache()
                    wan_pipe.enable_sequential_cpu_offload()
                    kwargs["generator"] = torch.Generator(device="cuda").manual_seed(int(shot.get("seed", 42)))
                    frames = wan_pipe(**kwargs).frames[0]

                tmp_raw = raw_mp4.with_name(raw_mp4.stem + ".tmp.mp4")
                export_to_video(frames, str(tmp_raw), fps=wan_native_fps)
                atomic_commit_media(tmp_raw, raw_mp4, min_duration=1.0)
                mark_cache_valid(raw_key, raw_digest)
                torch.cuda.empty_cache()

            sync_and_upscale_clip(raw_mp4, out_mp4, target_frames)
            mark_cache_valid(f"clip:{MODE_TAG}:{sid}", ai_clip_digest_for(shot))
            elapsed = time.time() - t_shot
            print(f"  ✓ {sid} 完成（{target_frames}f，耗時 {elapsed:.1f}s）-> {out_mp4}")

        del wan_pipe, vae
        gc.collect()
        torch.cuda.empty_cache()
        print(f"\nStage 4 完成！總耗時 {(time.time() - t0_all) / 60:.1f} 分鐘。")
    else:
        print(f"模式 {MODE_TAG} 下所有 AI 動態短片皆已存在且驗證通過，略過生成。")
else:
    print("draft_preview 模式：略過 Wan2.2 動態影片生成，直接進入最終字幕與影片合成。")
"""

CELL_09_ASSEMBLE = r"""
#@title 8. Stage 5：零漂移音畫串接、繁體中文 SRT / ASS 字幕與最終成片合成（FFmpeg）
import os
import subprocess
from pathlib import Path

def fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def fmt_ass_time(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    h, rem = divmod(cs, 3600_00)
    m, rem = divmod(rem, 60_00)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

# 1. 收集所有鏡頭視訊與無損 WAV 音訊（分別串接再單次 AAC 封裝，徹底消除 25 段 AAC priming 漂移）
video_concat_entries: list[str] = []
audio_concat_entries: list[str] = []
srt_blocks: list[str] = []
ass_events: list[str] = []

cursor = 0.0
for idx, shot in enumerate(SHOTS, start=1):
    sid = shot["id"]
    clip_mp4 = (CARD_CLIP_DIR if shot["type"] == "infographic_card" else AI_CLIP_DIR) / f"{sid}.mp4"
    audio_wav = Path(AUDIO_MANIFEST[sid]["audio_path"])

    expected_frames = AUDIO_MANIFEST[sid]["video_frames"]
    if not is_valid_media(clip_mp4, expected_frames=expected_frames):
        raise FileNotFoundError(f"缺少、毀損或幀數不符的鏡頭檔案：{clip_mp4}（預期 {expected_frames} 幀）")
    if not is_valid_media(audio_wav):
        raise FileNotFoundError(f"缺少或毀損音訊檔案：{audio_wav}")

    # 將每段 WAV 精準對齊至該鏡頭整數幀長度（直接以 expected_frames / FPS 計算，消除任何四捨五入樣本誤差）
    target_dur = expected_frames / FPS
    speech_dur = AUDIO_MANIFEST[sid]["speech_duration"]
    aligned_wav = AUDIO_DIR / f"{sid}_aligned.wav"
    tmp_awav = aligned_wav.with_name(aligned_wav.stem + ".tmp.wav")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(audio_wav),
            "-af", f"apad,atrim=0:{target_dur:.6f},afade=t=in:st=0:d=0.015,afade=t=out:st={max(0.05, target_dur - 0.02):.6f}:d=0.02",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
            str(tmp_awav),
        ],
        check=True,
    )
    atomic_commit_media(tmp_awav, aligned_wav, min_duration=target_dur * 0.85)

    video_concat_entries.append(f"file '{clip_mp4.resolve()}'")
    audio_concat_entries.append(f"file '{aligned_wav.resolve()}'")

    sub_start = cursor + 0.05
    sub_end = cursor + min(target_dur - 0.08, speech_dur + 0.15)
    lines = shot["subtitles_zh"]

    srt_blocks.append(f"{idx}\n{fmt_srt_time(sub_start)} --> {fmt_srt_time(sub_end)}\n" + "\n".join(lines) + "\n")
    ass_text = r"\N".join(lines)
    ass_events.append(f"Dialogue: 0,{fmt_ass_time(sub_start)},{fmt_ass_time(sub_end)},Default,,0,0,0,,{ass_text}")

    cursor += target_dur

# 2. 寫出外掛 SRT 與半透明底框 ASS 字幕檔
srt_path = OUTPUT_DIR / f"{EPISODE_ID}_{MODE_TAG}_zh-TW.srt"
ass_path = WORK_ROOT / f"{EPISODE_ID}_{MODE_TAG}_zh-TW.ass"
srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")

# 注意：ASS 顏色格式為 &HAABBGGRR（AA=00 不透明、AA=66 約 60% 不透明）；BorderStyle=3 時 OutlineColour 即底框色
# &H6620110A = 約 60% 不透明深海藍 RGB(10, 17, 32)，與資訊圖卡底色一致
# 字型直接使用 Cell 2 驗證過的 FONT_TC_FAMILY（Noto Sans CJK TC），絕不因 TTC 串接家族名稱而 fallback
ass_header = f'''[Script Info]
Title: {STORYBOARD['title_zh']}
ScriptType: v4.00+
PlayResX: {OUT_W}
PlayResY: {OUT_H}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{FONT_TC_FAMILY},34,&H00FFFFFF,&H000000FF,&H6620110A,&H00000000,-1,0,0,0,100,100,1,0,3,8,0,2,48,48,34,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")

# 3. 串接完整無損主音軌與視訊軌，單次封裝為乾淨母帶（零 AAC priming 累積漂移）
video_list_path = WORK_ROOT / f"concat_video_{MODE_TAG}.txt"
audio_list_path = WORK_ROOT / f"concat_audio_{MODE_TAG}.txt"
video_list_path.write_text("\n".join(video_concat_entries) + "\n", encoding="utf-8")
audio_list_path.write_text("\n".join(audio_concat_entries) + "\n", encoding="utf-8")

master_wav = WORK_ROOT / f"master_audio_{MODE_TAG}.wav"
tmp_mwav = master_wav.with_name(master_wav.stem + ".tmp.wav")
subprocess.run(
    [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0",
        "-i", str(audio_list_path),
        "-c:a", "pcm_s16le",
        str(tmp_mwav),
    ],
    check=True,
)
atomic_commit_media(tmp_mwav, master_wav, min_duration=cursor * 0.85)

clean_mp4 = OUTPUT_DIR / f"{EPISODE_ID}_{MODE_TAG}_clean_nosub.mp4"
final_mp4 = OUTPUT_DIR / f"{EPISODE_ID}_{MODE_TAG}_final_subbed.mp4"

tmp_clean = clean_mp4.with_name(clean_mp4.stem + ".tmp.mp4")
subprocess.run(
    [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0",
        "-i", str(video_list_path),
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(tmp_clean),
    ],
    check=True,
)
atomic_commit_media(tmp_clean, clean_mp4, min_duration=cursor * 0.85)

# 4. 硬燒繁體中文 ASS 字幕，產出最終可發佈版本
escaped_ass = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:")
tmp_final = final_mp4.with_name(final_mp4.stem + ".tmp.mp4")
subprocess.run(
    [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(clean_mp4),
        "-vf", f"ass='{escaped_ass}'",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(tmp_final),
    ],
    check=True,
)
atomic_commit_media(tmp_final, final_mp4, min_duration=cursor * 0.85)

final_dur = probe_duration(final_mp4)
size_mb = final_mp4.stat().st_size / (1024 * 1024)
print("=== 最終影片合成完成 ===")
print(f"執行模式標籤          ：{MODE_TAG}")
print(f"最終成片（硬燒繁中字幕）：{final_mp4} ({final_dur:.1f}s, {size_mb:.1f} MB)")
print(f"無字幕母帶（供 LMS）   ：{clean_mp4}")
print(f"外掛繁中字幕檔（SRT）  ：{srt_path}")
"""

CELL_10_PREVIEW = r"""
#@title 9. 成品預覽與自動釋放 Colab 執行階段（停止扣 CU）
import os
import time
from IPython.display import HTML, display
from base64 import b64encode

print(f"成片位置：{final_mp4}")
print("若已掛載 Google Drive，成品與 SRT 字幕皆已同步儲存至你的雲端硬碟！")

# 僅在檔案 <= 15MB 且不立即斷線時內嵌預覽
if not AUTO_DISCONNECT_ON_FINISH and final_mp4.exists() and final_mp4.stat().st_size <= 15 * 1024 * 1024:
    b64 = b64encode(final_mp4.read_bytes()).decode("ascii")
    display(HTML(f'<video width="800" controls><source src="data:video/mp4;base64,{b64}" type="video/mp4"></video>'))
else:
    print("成品請直接從 Google Drive 開啟播放與下載。")

if AUTO_DISCONNECT_ON_FINISH:
    if not USE_GOOGLE_DRIVE:
        print("[WARN] 未掛載 Google Drive，為避免成品遺失，已略過自動釋放執行階段！請先手動下載檔案後再關閉執行階段。")
    elif not is_valid_media(final_mp4):
        print("[WARN] 找不到有效成品檔案，已略過自動釋放執行階段以便你檢查日誌。")
    else:
        print("正在將檔案完整寫入 Google Drive（等待 15 秒同步緩衝）...")
        os.sync()
        time.sleep(15)
        try:
            from google.colab import drive, runtime
            drive.flush_and_unmount()
            print("Google Drive 已安全同步卸載，立即呼叫 runtime.unassign() 釋放 GPU 停止扣 CU！")
            runtime.unassign()
        except Exception as exc:
            print(f"[WARN] 自動釋放失敗（可能非 Colab 環境）：{exc}，請手動於選單中斷並刪除執行階段。")
"""


def build_notebook() -> dict[str, Any]:
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "colab": {
                "provenance": [],
                "gpuType": "L4",
            },
            "kernelspec": {
                "display_name": "Python 3",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.13",
            },
            "accelerator": "GPU",
        },
        "cells": [
            md_cell(CELL_01_INTRO),
            code_cell(CELL_02_INSTALL, cell_view="form"),
            code_cell(CELL_03_CONFIG, cell_view="form"),
            code_cell(CELL_04_LOAD_STORYBOARD, cell_view="form"),
            code_cell(CELL_05_TTS, cell_view="form"),
            code_cell(CELL_06_CARDS, cell_view="form"),
            code_cell(CELL_07_KEYFRAMES, cell_view="form"),
            code_cell(CELL_08_AI_VIDEO, cell_view="form"),
            code_cell(CELL_09_ASSEMBLE, cell_view="form"),
            code_cell(CELL_10_PREVIEW, cell_view="form"),
        ],
    }


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_path = repo_root / "colab" / "security_video_workflow.ipynb"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    nb = build_notebook()
    out_path.write_text(json.dumps(nb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated notebook: {out_path} ({len(nb['cells'])} cells)")


if __name__ == "__main__":
    main()
