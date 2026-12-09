# EP02 雙語完整逐字稿與分鏡腳本（Bilingual Script & Shot List）

- **單元名稱**：一張餐廳訂位紀錄，為何變成精準詐騙入口？從 inline 訂位平台資安事件看全員防詐與個資防線
- **旁白語言**：English (`en-US`，Kokoro-82M `am_michael` / Edge-TTS `en-US-AndrewNeural`)
- **字幕語言**：繁體中文（台灣用語，每行 ≤ 20 全形字、最多 2 行）
- **鏡頭規格**：
  - `ai_video`：由 Google Colab 以 `RealVisXL V5.0`（自然平視／側面 3/4 人像，視線精準鎖定手機或螢幕，`GFPGAN` 預設關閉）生成 Keyframe，再以 `Wan2.2-TI2V-5B-Diffusers`（原生 24fps、允許自然正常眨眼）生成約 5 秒動態短片；英文旁白精控在 **9–12 個單字（約 3.8–5.0 秒）**，確保音畫 1:1 自然對齊。
  - `infographic_card`：由 Notebook 程式化渲染高解析度英文資訊圖卡（1280×720），確保日期、欄位邊界與四道防線 100% 清晰無誤。

---

## Chapter 1：開場與事件衝擊（Hook & Scope）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S01** | `infographic_card` | What starts as a routine restaurant booking can quickly become the hook for a convincing scam. | 一筆再平常不過的餐廳訂位紀錄，<br>可能瞬間變成精準詐騙的誘餌。 | 開場英文主標題圖卡（深藍資安科技風格，`How Old Dining Records Fuel Precision Scams`）。 |
| **S02** | `ai_video` | Imagine a text naming your restaurant and your card's last four digits. | 想像一則簡訊竟準確說出你去過的餐廳，<br>連訂位紀錄與信用卡末 4 碼都一字不差。 | 台北黃昏咖啡廳側面 3/4 中景（50mm）：年輕女性雙眼直視手中手機螢幕、自然眨眼並微蹙眉閱讀可疑簡訊。 |
| **S03** | `ai_video` | Starting November 25, Taiwan's popular booking platform inline faced external cyberattacks. | 2026 年 11 月 25 日起，台灣知名訂位平台<br>inline 陸續遭到外部惡意網路攻擊。 | 無人台北傍晚現代餐廳接待櫃檯定鏡：木質櫃檯上訂位平板散發純淨藍光，遠景微亮琥珀警示光暈。 |
| **S04** | `infographic_card` | Unauthorized access hit mostly pre-February 2026 records—names, phones, emails, bookings, and some card last-four digits—while full card numbers and CVVs stayed safe. | 姓名、電話、Email 與訂位紀錄遭存取，<br>完整卡號與安全碼未存於平台中。 | 影響範圍英文資訊卡：`Nov 25`、`Pre-Feb 2026`、`Last 4 Digits`，並完整對照外洩欄位（含持卡人姓名）與 PCI DSS（TapPay）隔離範圍。 |

---

## Chapter 2：關鍵時間軸與平台應變（Timeline & Response）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S05** | `infographic_card` | Attacks began November 25, audits detected access November 26, abnormal routes were blocked, and notices followed in early December. | 11/25 遭攻擊、11/26 盤查發現異常存取，<br>業者隨即封鎖路徑並於 12 月初公告通知。 | 等寬橫向英文時間軸圖卡：`11/25` → `11/26` → `Nov 26+` → `Early Dec`。 |
| **S06** | `ai_video` | inline's team blocked confirmed abnormal access routes and hardened defenses. | inline 已封鎖異常存取路徑，<br>並同步強化系統安全防禦。 | 深夜資安應變中心（SOC）過肩鏡頭：工程師快速敲擊鍵盤，曲面螢幕上的紅色警示轉為翡翠綠鎖定盾牌。 |
| **S07** | `ai_video` | inline began notifying affected users and opened an official inquiry form. | 業者通知受影響者，並於官網 inline.app<br>提供查詢表單（7 個工作天內回覆）。 | 明亮台北辦公桌平視定鏡：銀色筆電平正置中、鍵盤水平無手入鏡，純藍螢幕中央亮起青色勾選驗證盾牌。 |

---

## Chapter 3：「末 4 碼」為何危險？精準詐騙拆解（Precision Scam Playbook）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S08** | `infographic_card` | Last-four digits alone cannot charge your card, yet paired with real booking history they power ruthless impersonation scams. | 單憑信用卡末 4 碼並無法直接盜刷，<br>但搭配真實訂位紀錄，卻是精準詐騙的利器。 | 三步驟詐騙鏈英文資訊卡：`Stitch Leaked Facts` → `Impersonate Brand` → `Steal Full Access`。 |
| **S09** | `ai_video` | Payment gateway TapPay kept full card numbers and CVVs off inline. | 刷卡由 PCI DSS 金流 TapPay 隔離處理，<br>完整卡號與安全碼未存於平台中。 | 深藍攝影棚微距特寫：無印刷純霧面藍寶石玻璃卡懸浮於翡翠綠與金色加密光環內，展現支付隔離保護。 |
| **S10** | `ai_video` | Scammers stitch your booking details and last four digits to sound authentic. | 歹徒拼湊姓名、訂位紀錄與末 4 碼，<br>讓整通詐騙電話聽起來格外真實。 | 極簡深色數位空間：數個發光琥珀資料碎片快速匯聚成赤紅釣魚鉤意象，象徵精準社交工程。 |
| **S11** | `ai_video` | Fake restaurant, platform, or bank callers claim refunds or payment errors. | 歹徒假冒餐廳、平台或銀行來電，<br>以取消訂位、退還訂金或付款異常誘騙轉帳。 | 台北辦公走廊側面 3/4 中景（50mm）：年輕上班族接起手機微皺眉露出警覺神情、自然眨眼，背景玻璃映出微弱琥珀光。 |
| **S12** | `ai_video` | Spoofed inquiry links steal full card numbers, passwords, or OTP codes. | 也要提防偽造的「外洩查詢表單」連結，<br>專門騙取完整卡號、帳密與簡訊驗證碼。 | 過肩靜態特寫：單手拿著手機、拇指停在機身側邊遠離螢幕，深色螢幕中央單一赤紅警示三角形規律閃動。 |
| **S13** | `ai_video` | Most leaked records predated February; unneeded data kept online adds risk. | 外洩多為 2026 年 2 月前的舊紀錄，<br>不再需要的資料，留越久風險越大。 | 深色資料室意象：發光玻璃檔案櫃中堆積的舊琥珀色資料匣閃起警示光暈，象徵歷史資料留存風險。 |

---

## Chapter 4：為何與全體員工有關（Why Every Employee Matters）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S14** | `ai_video` | Consumer breaches rarely stay personal—they quickly spill into our workplace. | 消費平台的個資外洩絕不只是私事，<br>風險很快就會外溢到我們的日常職場。 | 陽光灑落的台北玻璃會議室定鏡微推：四位同仁平靜圍坐整潔原木會議桌、雙手輕放筆記本上點頭傾聽。 |
| **S15** | `ai_video` | Booking with work email can put corporate addresses on phishing lists. | 若用公司信箱幫客戶或部門線上訂位，<br>企業 Email 可能流進駭客釣魚名單。 | 固定腳架後方過肩中景（人頭偏左）：員工雙手輕放於平直桌面鍵盤、正前方深色螢幕穩固不動並映出微弱琥珀光。 |
| **S16** | `ai_video` | Attackers then send fake expense or dining emails targeting internal staff. | 攻擊者會寄出逼真的假報帳或訂位信，<br>對公司內部發動魚叉式釣魚攻擊。 | 深藍玻璃數位廊道視覺隱喻：赤紅發光信封朝半透明藍色企業信箱防護盾逼近。 |
| **S17** | `ai_video` | Vigilant frontline and admin staff protect both customers and colleagues. | 第一線客服與行政同仁提早識破假通知，<br>就能同步守住顧客與同事的安全。 | 商務休閒客服專員側面 3/4 中景（50mm）：面帶親切微笑專注聆聽（無對嘴）、配戴耳麥平視左側螢幕中央並自然眨眼敲鍵盤。 |

---

## Chapter 5：全員四道防詐與個資防線（Four Golden Rules）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S18** | `ai_video` | Rule one: keep corporate emails and work passwords off consumer apps. | 防線一：公私帳號嚴格分離，<br>絕不在外部平台使用公司信箱或工作密碼。 | 陽光橡木桌正俯拍定鏡：左側深藍無字企業卡與右側朝下擺放的青綠手機完全靜止，中央青色光線清楚分隔兩側。 |
| **S19** | `ai_video` | Rule two: never share full card numbers, CVVs, or OTPs. | 防線二：說得出你的個資，也不代表是官方，<br>絕不提供完整卡號、安全碼或驗證碼。 | 溫暖窗光側面 3/4 中景（50mm）：年輕男子雙眼直視手中手機螢幕、自然眨眼並帶自信微笑輕點關閉可疑警示。 |
| **S20** | `ai_video` | Rule three: don't tap links—open official sites or call 165. | 防線三：不點可疑簡訊或信件連結，<br>自行開官網查證，或撥 165 反詐諮詢。 | 陽光辦公桌平視定鏡：銀色筆電水平靜止置於桌面（無人手入鏡），翡翠綠純色螢幕中央亮起清晰銀色鎖頭圖示。 |
| **S21** | `ai_video` | Rule four: clean up outdated data and report phishing messages immediately. | 防線四：落實資料最小化與定期清理，<br>發現可疑釣魚或異常立即通報。 | 科技感潔淨資料室：過期的琥珀光點在安全邊界內平順淨化消散為翡翠綠保護光環。 |
| **S22** | `infographic_card` | Four simple habits—separate accounts, verify callers, navigate directly, and minimize old data—stop data-leak scams cold. | 帳號分離、查證來電、直開官網與減量留存，<br>徹底斬斷個資外洩後的二次詐騙鏈。 | 全員四道防線英文總結圖卡（2×2 卡片條列四大日常習慣）。 |

---

## Chapter 6：結語與行動呼籲（Closing & Call to Action）

| 鏡頭 | 類型 | 英文旁白（Narration） | 繁體中文字幕（Subtitles） | 視覺畫面說明 |
| :--- | :--- | :--- | :--- | :--- |
| **S23** | `ai_video` | Every pause to verify protects your wallet, customers, and company trust. | 每一次停下來查證的警覺，<br>都在守護你的荷包、顧客與公司信任。 | 台北都會晨曦空拍，金色朝陽與柔和藍光絲帶優雅掠過現代玻璃帷幕大樓。 |
| **S24** | `infographic_card` | Stay alert against impersonation scams, and report any suspicious links or emails to our Information Security Team immediately. | 慎防假冒官方的二次詐騙，<br>發現異狀，請立即通報資訊安全團隊！ | 結尾英文行動呼籲（CTA）圖卡：`Pause, Verify, and Protect Every Account` 與 `Security Contact: Information Security Team`。 |
