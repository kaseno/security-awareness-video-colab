# EP01 完整英中對照逐字稿與分鏡節奏表

- **旁白語言**：English（自然清晰、約 145 WPM，適合台灣企業全體員工搭配繁中字幕觀看）
- **字幕語言**：繁體中文（台灣常用資安用語，每行嚴格控制在 **≤ 20 個全形字等寬**，最多 2 行，並避開圖卡內容區）
- **鏡頭規格**：
  - `ai_video`：由 Google Colab 以 `RealVisXL V5.0`（自然平視人像；`GFPGAN` 改為選用）生成 Keyframe，再以 `Wan2.2-TI2V-5B-Diffusers`（預設，原生 24fps）或 `Wan2.2-I2V-A14B-Diffusers`（選用，16fps 經 FFmpeg MCI 動態補幀至 24fps）生成約 5 秒動態短片；英文旁白精控在 **9–12 個單字（約 3.8–5.0 秒）**，確保音畫 1:1 自然對齊。
  - `infographic_card`：由 Pillow + FFmpeg 程式化渲染高解析度 1280×720 **英文資訊圖卡**（搭配下方繁體中文字幕），確保日期、數據與專有名詞清晰零錯字。
- **預計總片長**：約 **2 分 20 秒 ～ 2 分 35 秒**（預估約 146 秒）。

---

## Chapter 1：開場與事件衝擊（Hook & Scale）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S01** | `infographic_card` | In October 2026, a single unpatched internal tool sparked a major Taiwanese e-commerce data breach. | 2026 年 10 月，一個未修補的內部工具，<br>引發台灣一起重大電商個資外洩事件。 | 開場英文主標題圖卡（深藍資安科技風格，`One Unpatched Tool, Up to 4.8M Consumers at Risk`）。 |
| **S02** | `ai_video` | Starting the very next day, brands began reporting suspicious customer scam texts. | 入侵隔天起，陸續有品牌客戶通報<br>消費者收到冒名詐騙訊息。 | 台灣咖啡廳黃昏側面 3/4 中景（50mm）：年輕女性雙眼專注直視手上手機螢幕、自然眨眼並微蹙眉閱讀詐騙訊息。 |
| **S03** | `ai_video` | The target was 91APP, a retail cloud powering over a thousand brands. | 受害者是台灣電商雲端商 91APP，<br>背後支撐著超過上千家線上品牌。 | 現代科技感雲端機房走道，原本穩定的藍光機櫃遠端閃過微弱紅光。 |
| **S04** | `infographic_card` | Maximum potential impact reached 1,329 brands and up to 4.8 million consumers—though passwords and credit cards were not in that database. | 最大可能波及 1,329 品牌、約 480 萬人；<br>該資料庫不含密碼與信用卡資料。 | 影響規模英文資訊卡：`1,329`、`Up to 4.8M (4,798,255)`、`18 Months (2025/04/04–2026/10/14)` 與風險／未受影響欄位對照。 |

---

## Chapter 2：關鍵時間軸（The Timeline）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S05** | `infographic_card` | Intrusion began on October 3, scam reports started October 4, and 91APP blocked access on October 14. | 10/3 資料庫遭入侵、10/4 起通報詐騙，<br>直到 10/14 晚間才由 91APP 完成阻斷。 | 等寬橫向英文時間軸圖卡：`10/03` → `10/04` → `10/14` → `10/22` → `10/29`。 |
| **S06** | `ai_video` | Early missteps delayed detection until outside experts arrived and 91APP blocked access. | 前期調查方向誤判延誤了偵測，<br>直到外部團隊進駐確認後由 91APP 阻斷。 | 深夜資安應變中心（SOC）過肩鏡頭：聚焦敲鍵盤雙手與藍紅抽象網路拓撲曲面螢幕。 |
| **S07** | `ai_video` | 91APP issued its 18-day report October 22, and full scope October 29. | 91APP 於 10/22 公布 18 天調查報告，<br>10/29 進一步公開最大可能影響範圍。 | 明亮現代會議室過肩鏡頭：聚焦高層檢視紙本簡報與點選平板時間軸圖表的雙手。 |
| **S08** | `ai_video` | Eleven days before containment—every delayed hour multiplies customer risk. | 從入侵到阻斷長達 11 天，<br>每多延誤一小時，客戶風險就倍增。 | 深藍攝影棚中的極簡玻璃沙漏，琥珀與赤紅光粒急速流瀉，象徵潛伏時間代價。 |

---

## Chapter 3：入侵路徑與 AI 攻擊解析（Attack Chain & ARTEX）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S09** | `infographic_card` | How did attackers break in? Through a three-step chain inside the corporate network. | 駭客究竟怎麼進來的？<br>關鍵在於內網中環環相扣的三個步驟。 | 英文攻擊鏈結構圖卡：`Unpatched Appsmith` → `Pivot to GitLab` → `Order DB Access` + `ARTEX` 警示欄。 |
| **S10** | `ai_video` | Step one: an unpatched internal tool, Appsmith, opened the intranet door. | 第一步：未修補的內部工具 Appsmith，<br>成為攻擊者進入內網的初始破口。 | 昏暗辦公角落一台被遺忘的工作站螢幕，閃爍琥珀色警告標誌與擴散紅波紋。 |
| **S11** | `ai_video` | Step two: moving inside, attackers pulled database keys from GitLab. | 第二步：攻擊者在內網橫向移動，<br>從 GitLab 取得了資料庫金鑰。 | 赤紅光纖脈衝在暗色玻璃通道內疾速穿梭，匯聚向發光的程式碼儲存庫節點。 |
| **S12** | `ai_video` | Step three: those valid keys unlocked a Commerce Cloud order database. | 第三步：憑藉合法金鑰，<br>成功存取 Commerce Cloud 訂單資料庫。 | 發光金色數位金鑰旋轉解鎖巨型透明資料庫圓柱，藍琥珀光粒流向外湧出。 |
| **S13** | `ai_video` | Investigators also detected ARTEX, an autonomous AI penetration-testing tool. | 更令人警惕的是，系統內發現了<br>AI 自主滲透工具 ARTEX 的痕跡。 | 未來感銀青色 AI 神經核心自動發射赤紅雷射掃描光束，高速掃過伺服器群。 |
| **S14** | `ai_video` | AI agents probe flaws and pivot across networks at machine speed. | AI 代理不需等人工操作，<br>能以機器速度探測漏洞並橫向滲透。 | 單一資安防禦者背對鏡頭面對全景牆面，數十個紅色節點以機器速度連環亮起。 |

---

## Chapter 4：為何與全體員工有關（Why Every Employee Matters）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S15** | `ai_video` | Think patching tools and protecting keys is only IT's job? Think again. | 以為更新工具或管金鑰只是 IT 的事？<br>其實與每位員工息息相關。 | 陽光灑落的現代台北辦公室俯角過肩鏡頭：聚焦筆電、筆記本與同仁協作手勢。 |
| **S16** | `ai_video` | Unpatched internal tools and unapproved shadow IT both open quiet back doors. | 未及時更新的內部工具與影子 IT，<br>都會為攻擊者敞開隱密後門。 | 忙碌辦公桌側面特寫：聚焦雙手急促敲擊銀色筆電鍵盤，螢幕邊緣映出微弱琥珀警訊光。 |
| **S17** | `ai_video` | Paste keys into code or chats, and one breach unlocks everything. | 把金鑰貼進程式碼或聊天室，<br>單一破口就會讓核心系統全數失守。 | 雙手停頓在筆電鍵盤上方，螢幕失焦倒影浮現柔和琥珀提醒光環。 |
| **S18** | `ai_video` | When customers report strange scams, frontline staff are our earliest radar. | 當顧客回報異常詐騙時，<br>第一線同仁就是公司最早的預警雷達。 | 商務休閒客服專員側面 3/4 中景（50mm）：配戴耳麥面帶親切專業微笑，雙眼直視正前方螢幕中央並自然眨眼敲鍵盤處理通報。 |

---

## Chapter 5：全員四道資安防線（Four Golden Rules）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S19** | `ai_video` | Rule one: register and patch every tool through IT review first. | 防線一：工具必登記、必更新，<br>部署前務必通過 IT 資安審查。 | 整潔辦公桌前員工輕點滑鼠，螢幕上出現翡翠綠盾牌驗證光效。 |
| **S20** | `ai_video` | Rule two: keep secrets in approved vaults with least-privilege access. | 防線二：帳密金鑰絕不進程式碼或聊天室，<br>一律用密鑰管理服務並落實最小權限。 | 發光銀色數位金鑰安穩封存於立體加密保險庫，外圍環繞青綠驗證光環。 |
| **S21** | `ai_video` | Rule three: report suspicious logins, anomalies, or customer scams immediately. | 防線三：發現可疑登入、系統異狀<br>或顧客詐騙通報，務必零延遲回報。 | 過肩手部特寫：員工點擊平板上的青藍色盾牌通報鈕，清亮訊號光波傳過玻璃牆面。 |
| **S22** | `ai_video` | Rule four: watch for secondary scams—always verify through official channels. | 防線四：警覺外洩後的二次詐騙，<br>收到訂單異常通知務必循官方查證。 | 溫暖窗光側面 3/4 中景（50mm）：年輕男子雙眼直視手上手機螢幕、自然眨眼並帶自信微笑輕點滑掉可疑詐騙通知。 |
| **S23** | `infographic_card` | Four daily habits—managed tools, protected keys, rapid reporting, and scam vigilance—break AI attack chains early. | 落實納管更新、保護金鑰、通報與防詐，<br>就能在源頭切斷 AI 自動化攻擊鏈。 | 全員四道防線英文總結圖卡（2×2 卡片條列四大日常習慣）。 |

---

## Chapter 6：結語與行動呼籲（Closing & Call to Action）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S24** | `ai_video` | Against AI-speed attacks, a shared security culture is our strongest shield. | 面對 AI 高速攻擊時代，<br>全員共築的資安文化就是最強盾牌。 | 台北都會晨曦空拍，金色朝陽與柔和藍光絲帶掠過現代玻璃帷幕大樓。 |
| **S25** | `infographic_card` | Stay vigilant every day, and report anything unusual to our Information Security Team right away. | 在日常工作中保持警覺，<br>發現任何異狀，請立即通報資訊安全團隊！ | 結尾英文行動呼籲（CTA）圖卡：`Security Starts With Every Employee` 與 `Security Contact: Information Security Team`。 |
