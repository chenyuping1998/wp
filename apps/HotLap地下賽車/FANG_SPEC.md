# FANG FRENZY — 規格（2026-11-08 開案）

從 **Volt Monster** 複製（Volt 本身是 Mummy Mayhem 的換皮）。前端 `wp/apps/FangFrenzy吸血鬼`、數學 `math-sdk/games/FangFrenzy吸血鬼`。
`game_id` = `FangFrenzy`、套件 `fang-frenzy`、dev **3053** / storybook **6053**、launch.json 名稱 `fangfrenzy-dev`。
主題：月夜古堡＋愛面子又膽小的吸血鬼伯爵（好笑路線，沒有血）。美術需求單：[design/FANG_ART_REQUIREMENTS.md](design/FANG_ART_REQUIREMENTS.md)。

使用者 11-08 決定：名稱 Fang Frenzy、底款 Volt Monster、**下注列第四版**、**人物正面**（mascot-rig）。

## 規則（跟 Mummy Mayhem 完全相同）

| 項目 | 內容 |
|---|---|
| 盤面 | 5 輪 × 5 列，30 條固定連線 |
| 符號 | H1–H4、L1–L5、W（百搭）、S（只在主遊戲） |
| 主遊戲 | 3/4/5 個 S → 10/12/15 次 FG，不能再觸發 |
| FG 倍率輪盤（**BAT WHEEL**） | 每局有連線必轉；值 2/4/6/8/10/12/14/16/32；只升不降、套用本局所有線、保留到 FG 結束；一顆按鈕，自動轉／Turbo 自動按，5 秒不按自動轉（FG_WHEEL_MS.normal.buttonTimeout） |
| 稀有輪盤（**MOON WHEEL**） | 四級 LEVEL UP 輪盤（新月→上弦→盈凸→滿月）；主遊戲一局結束隨機出現（含自然觸發 FG 之後）；買入 FG 與 Hold & Spin 不會出（2026-11-19 自審：買入 FG 原本約 47% 會出，已改數學） |
| Hold & Spin | 50× 獨立模式 |
| 買入 | 100× 買 10 次 FG；50× Hold & Spin |
| 激活 | **BAT SPIN 5×**、**BAT SURE WIN 10×**、**MOON BOOST 1.5×**（數學模式名仍是 `scarab5`／`scarab10`／`sunboost`，只換顯示文字） |
| wincap | 10,000×（H&S 1,000×）；RTP 96% |

數學沒改：`library/publish_files`、`lookup_tables` 是同一份 books（從 Mummy → Volt → 這裡）。要重跑就 `run.py`。

## 名稱對照

| Mummy Mayhem | Fang Frenzy | 程式內部名（沒改） |
|---|---|---|
| SCARAB WHEEL | BAT WHEEL（蝙蝠輪，張開的翅膀拱） | `FgArcWheel` |
| SUN WHEEL | MOON WHEEL（月亮輪，四級月相） | `RareRoulette` |
| Scarab Spin／Sure Win | Bat Spin／Bat Sure Win | `SCARAB5`／`SCARAB10` |
| Sun Boost | Moon Boost | `SUNBOOST` |
| 木乃伊貓 | 吸血鬼伯爵（The Count） | `Mascot` |
| H1–H4 | H1 棺材 / H2 高腳酒杯 / H3 大蒜 / H4 蝙蝠 | 符號代號不變 |
| W / S | W 伯爵胸像 / S 滿月護身符 | |
| 繃帶轉場 | 披風一甩掃過畫面＋蝙蝠群飛散 | `TransitionAnimation` |

## 下注列：第四版（拆分式，Katana Kash 編排）

`src/components/ui/SplitBar.svelte`（同 `wp/tools/ui-bar-v4`），`uiTheme.ts` 以 `customLayout` 接上，barHeight 190。
- 底部一排：左下角買入方塊（上方圓形選單鈕）→ BALANCE 底板 → 置中 WIN 底板 → ▲▼ → BET 底板；右下角旋轉大圓鈕，上方弧線排 Turbo、自動播放
- 買入方塊圖示是程式畫的**棺材**佔位（不能用閃電，Turbo 已是閃電）；規則頁 `BarIcon.svelte` 同步
- 伯爵已依盤面右側空間與下注列上緣設定站位；仍待整局畫面驗收

## 三格讀取頁（2026-11-08）

- 三格教學已改為 Fang Frenzy：滿月護身符拍翅、Bat Wheel 轉格並累升倍率、Moon Wheel 轉針並升級月相。
- 月夜古堡讀取背景採乾淨底圖＋獨立窗簾網格＋六處程式燭火，保留便於動態的物件與掛點；直式保留兩側物件。
- 本次素材、提示詞、動畫與驗證方式見 [design/FANG_INTRO_DELIVERY.md](design/FANG_INTRO_DELIVERY.md)。主遊戲接入進度見下一節。

## 主遊戲與演出接入（2026-11-09）

已接入本款符號、八動作伯爵、三種動態背景、蝙蝠得分線、披風過場、銀紫大獎牌與音效。保留第四版下注列與原數學介面。實際完成範圍、驗證與待驗收項目見 [design/FANG_PRESENTATION_DELIVERY.md](design/FANG_PRESENTATION_DELIVERY.md)。目前還不能將整款標成完成。

## 獎圖與過場精修 v2（2026-11-09）

依使用者要求，得分演出改為獨立物件與接點作動：棺蓋鉸鏈、固定杯腳與配件餘晃、蒜瓣根部、蝙蝠肩關節、伯爵頸部及護身符翼根。共 19 個分件，1,850ms 完成預備、主動作、餘韻及回位；不使用整張獎圖反覆伸縮。過場採專用絨布材質與布料網格，1,400ms 完成，場景仍在全遮蓋時才切換。

已通過 241 個姿勢、靜態圖一致性、關節、時間、完整建置及演出預覽的橫式／手機畫面檢查。完成範圍、原圖、提示詞與截圖見 [design/FANG_ACTING_V2.md](design/FANG_ACTING_V2.md)。本輪未操作正式 RGS 下注與結算。

## 人物演出精修 v3（2026-11-11）

伯爵重新編排為九段演出，包括持續呼吸與微調手勢的指向等待；加入頭、胸、手腕的先後動作、表情拍點、披風慣性及地面陰影。release 維持 0.42s，起點取實際手部位置。獎圖經過姿勢改成保留動量的連續曲線。檢查與預覽見 [design/FANG_CHARACTER_V3.md](design/FANG_CHARACTER_V3.md)。

## 原複製狀態（歷史紀錄，2026-11-08）

- 只換了名稱、port、玩家看得到的機制名稱與付費表符號名、讀取頁標題 FANG／FRENZY、買入圖示
- **畫面上的美術、音效、動態全部還是 Mummy Mayhem 的**
- Volt Monster 進行中的美術（背景物件、`VoltAtmosphere`）沒有帶過來，背景元件還原成 Mummy 的版本
- `design/` 裡的 `*_mummy_*` 腳本留著當新美術的處理範本；`check_mesh_wins` 讀的切圖暫放 `design/source/inherited_mummy/symbols_cut`
- 音效授權檔在 `design/source/mummy_audio`（`check_audio` 要讀，Mummy 音效仍在出貨）
- 音效需求單還沒寫
