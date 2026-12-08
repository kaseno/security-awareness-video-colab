# 系統架構與 Google Colab 200 CU 預算規劃

## 1. 端到端產製架構

本專案採用「**資料驅動（Data-Driven）＋ 混合式影像產製**」架構：每一支資安訓練影片只需要一個標準化的 `storyboard.json`，即可直接餵給同一支 Google Colab Notebook 產出最終成片。

```mermaid
flowchart LR
    A["題目與情境說明"] --> B["大綱 / 逐字稿 / storyboard.json"]
    B --> C["validate_storyboard.py\n(時長、字幕寬度、CLIP Token 與 CU 檢查)"]
    C --> D["Stage 1: 英語旁白 TTS\n(Kokoro-82M SHA256 / Edge-TTS)"]
    D --> E["Stage 2: 高解析度英文資訊圖卡\n(Pillow + 1280×720 動態淡入淡出)"]
    D --> F["Stage 3: 視覺 Keyframe 生成\n(RealVisXL V5.0 / SDXL / FLUX；選用 GFPGAN v1.4)"]
    F --> G["Stage 4: AI 動態短片\n(預設 Wan2.2-TI2V-5B 24fps；選用 A14B)"]
    E --> H["Stage 5: 無損主音軌串接\n+ 視訊零漂移封裝 + 繁中字幕"]
    G --> H
    H --> I["輸出：硬燒繁中字幕成片\n+ 無字幕母帶 + SRT\n+ 確認 Drive 掛載後自動釋放 GPU"]
```

### 核心工程保護機制
1. **黃金預設組合（畫質 × 時間 × 200 CU 平衡）**：
   - Stage 3 預設採 `SG161222/RealVisXL_V5.0`（Karras DPM++ 30 steps）原生高寫實首幀，保留選用 `GFPGAN v1.4`（`FACE_RESTORE=False` 預設關閉，避免亞洲人臉雙眼與上眼瞼過度放大）；
   - Stage 4 預設採 **`Wan-AI/Wan2.2-TI2V-5B-Diffusers`**（單一 5B 模型、原生 **24 fps**、原生 720P），兼顧人像穩定度、流暢度與 1.6～2.3 小時內完片；若需對少數關鍵人像做單鏡精修，可於下拉選單改選 `Wan-AI/Wan2.2-I2V-A14B-Diffusers`（需 ≥ 80GB 系統 RAM，16fps 經 FFmpeg MCI 動態補幀轉 24fps）搭配 `ONLY_SHOTS` 局部強化。
2. **模式與模型隔離 ＋ 安全局部測試**：草稿（`draft_preview`）、5B（`production_i2v_5b_*`）與 A14B（`production_i2v_a14b_*`）分存於獨立目錄 `clips/<MODE_TAG>/`；局部測試（`ONLY_SHOTS` / `TEST_MAX_SHOTS`）輸出自動加上 `_subset` 後綴且不覆蓋 `audio_manifest.json`，並**自動略過釋放 GPU** 以保留已下載模型快取。
3. **硬體防呆與 OOM 脫離重試**：Cell 2 檢查系統 RAM（A14B 低於 80GB 系統 RAM 即阻斷避免 L4 53GB OOM-kill）與 `production_t2v` 模型相容性；Stage 4 若發生 CUDA OOM，先跳出 `except` 區塊釋放 traceback tensor，再優先降解析度至 480P（若已為 480P 則先 `remove_all_hooks()` 再切換 `enable_sequential_cpu_offload()`）重試。
4. **繁體中文字形精準鎖定**：自動掃描 `NotoSansCJK-*.ttc` 鎖定 `Noto Sans CJK TC` Face Index，確保下方繁體中文 ASS 字幕道地無缺字，所有圖卡標題均支援自動換行。
5. **零累積音畫漂移與安全自動釋放**：三個對齊分支一律補 `tpad` 並由 `ffprobe -count_frames` 嚴格驗證幀數；無損 WAV 以精確 `expected_frames / FPS` 對齊後單次 AAC 封裝。Cell 9 僅在確認 `IS_SUBSET_RUN=False`、`/proc/mounts` 確實掛載 `fuse.drive` 且成品存在於 `/content/drive` 內時，才執行 `drive.flush_and_unmount()` 與 `runtime.unassign()`（絕不會在 Drive 掛載失敗時誤刪本機成品）。
6. **權重校驗與供應鏈衛生**：核心套件於 `requirements-colab.txt` 設定相容區間不降級 Colab 預裝套件；Python 3.13 相容版 `Disty0/BasicSR` 鎖定具體 commit SHA（`23c1fb6f5c559ef5ce7ad657f2fa56e41b121754`）；Kokoro v1.0、`GFPGANv1.4.pth` 與 `facexlib` 兩份底層權重（`detection_Resnet50_Final.pth`、`parsing_parsenet.pth`）全部經由 `download_verified_asset()` 通過 SHA256 完整性校驗後載入；Hugging Face 影片模型另支援透過 `WAN_MODEL_REVISION` 鎖定 commit SHA（預設 `main`，企業合規部署建議填入特定 commit）。

---

## 2. Google Colab 200 CU 預算與 GPU 選型（2026 參考基準）

> **重要提醒**：Google Colab 未公開固定 CU 費率表，實際費率會隨區域供需動態調整。以下採用 **2026 年社群實測費率區間**（L4 ~1.5–1.7、A100 40GB ~5.3–5.4、A100 80GB ~7.5–8.9、G4 RTX PRO 6000 96GB ~6.4–11.2 CU/hr）估算 EP01（19 段 AI 動態短片，預估片長約 146 秒／2 分 26 秒）。**首次跑片強烈建議先用 `ONLY_SHOTS = "S02"` 或 `TEST_MAX_SHOTS = 3` 實測單鏡耗時，並檢視 Colab 右上角資源面板的即時 CU/hr 進行校正。**

| 執行方案 | 影片模型 | 建議 Colab GPU | 2026 參考費率 (CU/hr) | 單支預估耗時 | 單支預估 CU | 適用情境 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **草稿預覽（`draft_preview`）** | RealVisXL V5 + Ken Burns | **L4 (24GB)** | ~1.5 – 1.7 | ~16 – 25 分鐘 | **~0.4 – 0.7 CU** | 快速驗收英文旁白、人像五官、節奏與繁中字幕 |
| **高性價比正式版（預設 `5B` 480P→720P）** | `Wan2.2-TI2V-5B`（原生 24fps） | **L4 (24GB)** | ~1.5 – 1.7 | ~1.6 – 2.3 小時 | **~2.4 – 3.9 CU** | 最省 CU（200 CU 約可製作 50–80 支） |
| **原生 720P 平衡版（預設 `5B` 720P）** | `Wan2.2-TI2V-5B`（原生 24fps） | **A100 (40GB / 80GB)** | ~5.3 – 8.9 | ~1.4 – 1.9 小時 | **~7.2 – 17.2 CU** | 兼顧原生 720P 畫質、寫實人像與 2 小時內完片 |
| **選用單鏡旗艦精修（`A14B MoE`）** | `Wan2.2-I2V-A14B`（16fps MCI 補幀 24fps） | **A100 80GB（需開 High-RAM）或 G4 96GB（Colab Pro+）** | ~6.4 – 11.2 | 全片約 2.0 – 3.5 小時（建議搭配 `ONLY_SHOTS` 僅跑 2–3 關鍵人像鏡） | 全片 **~13 – 39 CU** | 需 ≥ 80GB 系統 RAM（L4 53GB 會自動阻斷）；適合重點特寫鏡頭精修 |

---

## 3. 擴充新單元（EP02, EP03...）SOP

1. 在 `episodes/` 下建立新資料夾（如 `episodes/ep02_phishing_mfa_fatigue/`）。
2. 撰寫 `outline.md`、`script_bilingual.md` 與符合 Schema 的 `storyboard.json`。
3. 執行本機前置驗證（0 CU）：
   ```bash
   python3 scripts/validate_storyboard.py episodes/ep02_xxx/storyboard.json
   ```
4. 推送至 GitHub 後，於 Colab Notebook 將 `EPISODE_ID` 改為新單元 ID：
   - 先設 `ONLY_SHOTS = "S02"` 或 `TEST_MAX_SHOTS = 3` 跑小規模校正（自動產出 `_subset` 且保留 GPU 快取）；
   - 再以 `RUN_MODE = "draft_preview"` 驗收全片；
   - 最後切換 `RUN_MODE = "production_i2v"` 產出正式版，完成後自動同步 Google Drive 並釋放 GPU。

---

## 4. 常見問題與故障排除

- **Q1：`production_t2v` 報錯不支援 `Wan2.2-I2V-A14B-Diffusers`**  
  `Wan2.2-I2V-A14B-Diffusers` 為純圖生影片（I2V）模型；若要使用純文字生影片（`production_t2v`），請使用預設的 `Wan-AI/Wan2.2-TI2V-5B-Diffusers`。
- **Q2：GPU 記憶體（VRAM）與系統記憶體管理策略為何？**  
  - 所有 GPU 與模型皆啟用 `vae.enable_tiling()` 與 `vae.enable_slicing()`。
  - `Wan2.2-TI2V-5B` 在 VRAM ≥ 70GB（如 A100 80GB / G4 96GB）採全 GPU 駐留加速，其餘 GPU 啟用 `enable_model_cpu_offload()`；`Wan2.2-I2V-A14B` 一律啟用 `enable_model_cpu_offload()` 並要求 ≥ 80GB 系統 RAM（L4 約 53GB 系統 RAM 無法載入 A14B，Cell 2 會提前阻斷提示改用 5B）。
  - 若推論過程發生 CUDA OOM，程式會先離開 `except` 區塊清理顯存，優先降解析度至 480P（若已為 480P 則移除 hooks 後切換 `enable_sequential_cpu_offload()`）重試。
- **Q3：GFPGAN 在 Python 3.13 安裝失敗或權重問題？**  
  Cell 1 會先嘗試標準安裝，若 PyPI `basicsr` 與 Python 3.13 不相容會自動改裝鎖定 SHA 的相容分支（`Disty0/BasicSR@23c1fb6f5c559ef5ce7ad657f2fa56e41b121754`），且 3 份模型權重均先經 SHA256 校驗；若仍受環境阻擋則略過人臉修復並將快取標記為未修復（`face_restored=False`），日後修好後自動補跑。
- **Q4：選擇 `flux_schnell_hf_token` 時下載失敗（401/403）**  
  `black-forest-labs/FLUX.1-schnell` 為 Hugging Face Gated Repo，需先登入 HF 同意條款並於 Colab Secrets 設定 `HF_TOKEN`。若不需登入，維持預設 `realvisxl_v5` 或 `sdxl_ungated` 即可。
