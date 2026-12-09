# 資安意識訓練 AI 動態短片產製 Workflow（Google Colab 200 CU）

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/kaseno/security-awareness-video-colab/blob/main/colab/security_video_workflow.ipynb)

本專案提供一套**可重複使用、資料驅動（Data-Driven）**的企業資安意識訓練影片產製工作流，專為 **Google Colab（200 CU）** 設計，整合開源高寫實關鍵幀（`RealVisXL V5.0`，另提供選用 `GFPGAN v1.4` 五官修復並全權重 SHA256 校驗）、原生 24fps 動態影片生成（預設 `Wan2.2-TI2V-5B-Diffusers`，並保留 `Wan2.2-I2V-A14B-Diffusers` 單鏡精修選項）、英語專業旁白（`Kokoro-82M` SHA256 驗證 / `Edge-TTS`）、程式化英文資訊圖卡、零漂移 FFmpeg 繁體中文字幕合成，以及**確認 Drive 掛載完成後自動釋放 GPU（`runtime.unassign()`）**。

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
│   ├── ep01_91app_supply_chain_ai_attack/
│   │   ├── outline.md                     # EP01 影片大綱與事實查核摘要
│   │   ├── script_bilingual.md            # EP01 完整英中對照逐字稿與分鏡節奏表
│   │   └── storyboard.json                # EP01 機器可讀分鏡表（驅動 Colab Notebook）
│   └── ep02_inline_booking_data_breach/
│       ├── outline.md                     # EP02 影片大綱與事實查核摘要
│       ├── script_bilingual.md            # EP02 完整英中對照逐字稿與分鏡節奏表
│       └── storyboard.json                # EP02 機器可讀分鏡表（驅動 Colab Notebook）
└── scripts/
    ├── validate_storyboard.py             # 上雲前本機驗證工具（時長、字幕寬度、CLIP Token、CU 預估）
    └── build_notebook.py                  # 產生／同步更新 Colab Notebook 的建置腳本
```

---

## 已收錄單元

| 單元 | 標題 | 對象 | 預計片長 | 旁白／圖卡／字幕 | 狀態 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EP01** | [一個未更新的內部工具，最多 480 萬人可能受影響：從 91APP AI 滲透事件看全員資安防線](episodes/ep01_91app_supply_chain_ai_attack/outline.md) | 全體員工 | 約 2 分 20 秒 ～ 2 分 35 秒（預估約 146 秒） | 英語旁白＋英文圖卡＋繁中字幕 | Ready |
| **EP02** | [一張餐廳訂位紀錄，為何變成精準詐騙入口？從 inline 訂位平台資安事件看全員防詐與個資防線](episodes/ep02_inline_booking_data_breach/outline.md) | 全體員工 | 約 2 分 20 秒 ～ 2 分 35 秒（預估約 145 秒） | 英語旁白＋英文圖卡＋繁中字幕 | Ready |

---

## 快速開始

### 1. 本機驗證分鏡表（0 CU）
```bash
python3 scripts/validate_storyboard.py episodes/ep01_91app_supply_chain_ai_attack/storyboard.json
```

### 2. 在 Google Colab 執行
1. 點擊上方 **Open in Colab** 徽章開啟 `colab/security_video_workflow.ipynb`。
2. **先跑單鏡或草稿校準**：
   - 可先設 `ONLY_SHOTS = "S02"` 或 `TEST_MAX_SHOTS = 3` 實測單鏡耗時與即時 CU 費率（局部測試會自動加上 `_subset` 後綴，不覆蓋完整成片且**不會自動釋放 GPU**，保留已下載模型快取）。
   - 或設 `RUN_MODE = "draft_preview"`（約 16～25 分鐘、約 **0.4～0.7 CU**）驗收全片發音、人臉品質、節奏與繁中字幕。
3. **正式生成 AI 動態短片**：設定 `RUN_MODE = "production_i2v"`（預設 `WAN_MODEL_ID = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"`、`RESOLUTION_PRESET = "auto"`）：
   - **L4 (24GB)**：自動跑 `480p_upscale_720p`，約 1.6～2.3 小時、預估 **2.4～3.9 CU**（200 CU 約可製作 50～80 支）。
   - **A100 (40GB / 80GB)**：自動跑原生 `720p_native`，約 1.4～1.9 小時、預估 **7.2～17.2 CU**。
   - **選用單鏡旗艦精修（`Wan2.2-I2V-A14B-Diffusers`）**：需 **A100 80GB（開 High-RAM）** 或 **G4 96GB（Colab Pro+）** 且系統 RAM ≥ 80GB；全片約 2.0～3.5 小時（**~13～39 CU**），建議僅針對 2–3 個重點特寫鏡頭搭配 `ONLY_SHOTS` 精修。
4. 預設開啟 Google Drive 掛載、內容雜湊快取（`cache_manifest.json`）、原子寫入與 **`AUTO_DISCONNECT_ON_FINISH = True`**（僅於非局部測試且確認 `fuse.drive` 真實掛載並寫入成品後，才自動 `runtime.unassign()` 釋放 GPU 停止扣 CU）。

---

## 文件索引
- 系統架構與 200 CU 預算規劃：[docs/workflow_architecture.md](docs/workflow_architecture.md)
- EP01 影片大綱與事實查核：[episodes/ep01_91app_supply_chain_ai_attack/outline.md](episodes/ep01_91app_supply_chain_ai_attack/outline.md)
- EP01 英中逐字稿：[episodes/ep01_91app_supply_chain_ai_attack/script_bilingual.md](episodes/ep01_91app_supply_chain_ai_attack/script_bilingual.md)
- EP02 影片大綱與事實查核：[episodes/ep02_inline_booking_data_breach/outline.md](episodes/ep02_inline_booking_data_breach/outline.md)
- EP02 英中逐字稿：[episodes/ep02_inline_booking_data_breach/script_bilingual.md](episodes/ep02_inline_booking_data_breach/script_bilingual.md)
