# 系統架構與 Google Colab 200 CU 預算規劃

## 1. 端到端產製架構

本專案採用「**資料驅動（Data-Driven）＋ 混合式影像產製**」架構：每一支資安訓練影片只需要一個標準化的 `storyboard.json`，即可直接餵給同一支 Google Colab Notebook 產出最終成片。

```mermaid
flowchart LR
    A["題目與情境說明"] --> B["大綱 / 逐字稿 / storyboard.json"]
    B --> C["validate_storyboard.py\n(時長、字幕寬度、CU 預估檢查)"]
    C --> D["Stage 1: 英語旁白 TTS\n(Kokoro-82M SHA256 / Edge-TTS)"]
    D --> E["Stage 2: 繁中資訊圖卡\n(Pillow + Noto Sans CJK TC)"]
    D --> F["Stage 3: 視覺 Keyframe\n(SDXL / FLUX.1-schnell)"]
    F --> G["Stage 4: AI 動態短片\n(Wan2.2-TI2V-5B I2V / T2V)"]
    E --> H["Stage 5: 無損主音軌串接\n+ 視訊零漂移封裝 + 繁中字幕"]
    G --> H
    H --> I["輸出：硬燒字幕成片\n+ 無字幕母帶 + SRT"]
```

### 核心工程保護機制
1. **模式隔離（防草稿蓋過正式版）**：草稿（`draft_preview`）與正式版（`production_i2v_480p_upscale_720p` 等）分存於獨立目錄 `clips/<MODE_TAG>/`，先跑草稿再跑正式版時，Wan2.2 絕對不會被誤判跳過。
2. **繁體中文字形精準鎖定**：自動掃描 `NotoSansCJK-*.ttc` 的 TTC Face Index 鎖定 `Noto Sans CJK TC`（避開預設 index 0 的日文字形），圖卡與 ASS 字幕皆保證為道地繁體中文字形，且英數專有名詞採單字完整換行不截斷。
3. **零累積音畫漂移**：將所有鏡頭的無損 WAV 依整數幀精準對齊後串接為單一 `master_audio.wav`，再與視訊軌進行單次 AAC 編碼封裝，消除 25 段個別 AAC priming 造成的累積漂移。
4. **原子寫入與 `ffprobe` 驗證**：所有影音產物皆先寫入 `.tmp`、經 `ffprobe` 確認時長與結構完整後再 `os.replace()` 原子提交，避免 Google Drive FUSE 斷線留下壞檔。
5. **供應鏈衛生**：Python 套件於 `requirements-colab.txt` 設定明確版本區間（不盲目覆蓋 Colab 預裝 PyTorch/NumPy），Kokoro 模型檔啟用 SHA256 完整性校驗，並支援透過 `WAN_MODEL_REVISION` 鎖定 Hugging Face commit SHA。

---

## 2. Google Colab 200 CU 預算與 GPU 選型（2026 參考基準）

> **重要提醒**：Google Colab 未公開固定不變的 CU 費率表，實際費率會隨資源需求動態調整。以下採用 **2026 年社群實測費率區間**（T4 ~1.1–1.2、L4 ~1.5–1.7、A100 40GB ~5.3–5.4、A100 80GB ~7.5–8.9 CU/hr）與 Wan2.2-TI2V-5B 推論時間估算（以 EP01 共 19 段 AI 動態短片、約 2 分 24 秒成片計，含模型下載與 Keyframe 時間）。**首次正式跑片前，強烈建議先設 `TEST_MAX_SHOTS = 3` 實測單鏡耗時，並查看 Colab 右上角資源面板的即時 CU/hr 進行校正。**

| 執行方案 | Colab GPU | 2026 參考費率 (CU/hr) | 單支成片預估耗時 | 單支預估 CU | 200 CU 估計可製作支數 | 適用情境 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **草稿預覽（`draft_preview`）** | **L4 (24GB)** | ~1.5 – 1.7 | ~16 – 25 分鐘（含下載 SDXL ~7GB） | **~0.4 – 0.7 CU** | > 250 次 | 驗收英文發音、節奏、構圖與繁中字幕斷行 |
| **高性價比正式版（`480p_upscale_720p`）** | **L4 (24GB)** | ~1.5 – 1.7 | ~1.6 – 2.3 小時（40 steps） | **~2.4 – 3.9 CU** | **約 50 – 80 支** | 最省 CU；Lanczos 等比升頻 + 微銳化輸出 720P |
| **原生 720P（A100 40GB）** | **A100 (40GB)** | ~5.3 – 5.4 | ~1.4 – 1.9 小時（啟用 offload + tiling） | **~7.2 – 10.4 CU** | **約 19 – 27 支** | 原生 720P 細節與穩定記憶體餘裕 |
| **原生 720P（A100 80GB）** | **A100 (80GB)** | ~7.5 – 8.9 | ~1.4 – 1.9 小時（全 GPU 駐留加速） | **~10.2 – 17.2 CU** | **約 11 – 19 支** | 最高原生畫質與最少 CPU/GPU 搬移 |

---

## 3. 擴充新單元（EP02, EP03...）SOP

1. 在 `episodes/` 下建立新資料夾（如 `episodes/ep02_phishing_mfa_fatigue/`）。
2. 撰寫 `outline.md`、`script_bilingual.md` 與符合 Schema 的 `storyboard.json`。
3. 執行本機前置驗證（0 CU）：
   ```bash
   python3 scripts/validate_storyboard.py episodes/ep02_xxx/storyboard.json
   ```
4. 推送至 GitHub 後，於 Colab Notebook 將 `EPISODE_ID` 改為新單元 ID：
   - 先設 `TEST_MAX_SHOTS = 3` 跑小規模校正；
   - 再以 `RUN_MODE = "draft_preview"` 驗收全片；
   - 最後切換 `RUN_MODE = "production_i2v"`（或 `"production_t2v"`）產出正式版。

---

## 4. 常見問題與故障排除

- **Q1：`diffusers` 版本不足或剛升級需要重啟**  
  `Wan2.2-TI2V-5B-Diffusers` 需要 `diffusers >= 0.35.0`（支援 `expand_timesteps` 與 Wan2.2 VAE）。Cell 1 會自動安裝並驗證版本；若舊版已載入記憶體，依提示重啟執行階段後從 Cell 2 繼續即可。
- **Q2：A100 40GB 或 L4 24GB 出現 CUDA Out of Memory（OOM）**  
  Notebook 已對所有 GPU 啟用 `vae.enable_tiling()`，並僅在 VRAM ≥ 70GB 時才關閉 `enable_model_cpu_offload()`；若 L4 跑 `720p_native` 仍吃緊，請改用建議的 `480p_upscale_720p`。
- **Q3：選擇 `flux_schnell_hf_token` 時下載失敗（401/403）**  
  `black-forest-labs/FLUX.1-schnell` 為 Hugging Face Gated Repo，需先登入 HF 同意條款並於 Colab Secrets 設定 `HF_TOKEN`。若不需登入，維持預設 `sdxl_ungated` 即可。
