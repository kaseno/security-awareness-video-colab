# 資安意識訓練 AI 動態短片產製 Workflow（Google Colab 200 CU）

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/kaseno/security-awareness-video-colab/blob/main/colab/security_video_workflow.ipynb)

本專案提供一套**可重複使用、資料驅動（Data-Driven）**的企業資安意識訓練影片產製工作流，專為 **Google Colab（200 CU）** 設計，整合開源動態影片生成（`Wan2.2-TI2V-5B-Diffusers`）、英語專業旁白（`Kokoro-82M` SHA256 驗證 / `Edge-TTS`）、程式化繁體中文資訊圖卡（`Pillow + Noto Sans CJK TC`）與零漂移 FFmpeg 字幕合成。

---

## 專案目錄結構

```text
.
├── requirements-colab.txt                 # 版本區間受控的 Colab Python 依賴清單
├── colab/
│   └── security_video_workflow.ipynb      # 可直接於 Google Colab 執行的端到端產製 Notebook
├── docs/
│   └── workflow_architecture.md           # 系統架構、GPU 選型、2026 CU 預算表與排錯指南
├── episodes/
│   └── ep01_91app_supply_chain_ai_attack/
│       ├── outline.md                     # EP01 影片大綱、事實查核摘要與 3 題課後測驗
│       ├── script_bilingual.md            # EP01 完整英中對照逐字稿與分鏡節奏表
│       └── storyboard.json                # EP01 機器可讀分鏡表（驅動 Colab Notebook）
└── scripts/
    ├── validate_storyboard.py             # 上雲前本機驗證工具（時長、字幕寬度、CU 預估）
    └── build_notebook.py                  # 產生／同步更新 Colab Notebook 的建置腳本
```

---

## 已收錄單元

| 單元 | 標題 | 對象 | 預計片長 | 旁白／字幕 | 狀態 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EP01** | [一個未更新的內部工具，最多 480 萬人可能受影響：從 91APP AI 滲透事件看全員資安防線](episodes/ep01_91app_supply_chain_ai_attack/outline.md) | 全體員工 | 約 2 分 20 秒 ～ 2 分 35 秒 | 英語旁白＋繁中字幕 | Ready |

---

## 快速開始

### 1. 本機驗證分鏡表（0 CU）
```bash
python3 scripts/validate_storyboard.py episodes/ep01_91app_supply_chain_ai_attack/storyboard.json
```

### 2. 在 Google Colab 執行
1. 於 Google Colab 選擇 **GitHub 分頁** 載入本儲存庫的 `colab/security_video_workflow.ipynb`。
2. **先跑小規模校準與低耗草稿**：執行階段選 **L4 (24GB)**，於 Cell 2 填入本儲存庫的 `GITHUB_REPO_URL`；可先設 `TEST_MAX_SHOTS = 3` 確認耗時與即時費率，再以 `RUN_MODE = "draft_preview"`（全片約 16～25 分鐘、約 **0.4～0.7 CU**）驗收發音、節奏與繁中字幕。
3. **正式生成 AI 動態短片**：確認無誤後切換 `RUN_MODE = "production_i2v"`（或 `"production_t2v"`）：
   - **L4 (24GB) + `480p_upscale_720p`**：約 1.6～2.3 小時，預估 **2.4～3.9 CU**（最省額度，200 CU 可製作約 50～80 支）。
   - **A100 (40GB / 80GB) + `720p_native`**：約 1.4～1.9 小時，A100 40GB 約 **7.2～10.4 CU**，A100 80GB 約 **10.2～17.2 CU**。
4. 草稿與正式版分存獨立資料夾，預設掛載 Google Drive 並採原子寫入與 `ffprobe` 驗證續傳，斷線重跑絕不浪費 CU。

---

## 文件索引
- 系統架構與 200 CU 預算規劃：[docs/workflow_architecture.md](docs/workflow_architecture.md)
- EP01 影片大綱與隨堂測驗：[episodes/ep01_91app_supply_chain_ai_attack/outline.md](episodes/ep01_91app_supply_chain_ai_attack/outline.md)
- EP01 英中逐字稿：[episodes/ep01_91app_supply_chain_ai_attack/script_bilingual.md](episodes/ep01_91app_supply_chain_ai_attack/script_bilingual.md)
