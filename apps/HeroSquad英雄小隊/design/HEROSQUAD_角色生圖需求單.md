# Hero Squad 英雄小隊｜角色生圖需求單

2026-12-10。完整的美術、動畫、音效需求單見 `proposals/HeroSquad英雄小隊/HEROSQUAD_*需求單.md`（12-11）。依 [規格草案 §6](../../../../proposals/HeroSquad英雄小隊/SPEC.md#6-美術與動畫工作量) 和 [前端交接](../HANDOFF.md) 整理。

## 第一批站姿稿

- [法師](source/hero-squad/mage-idle-concept-v1.png) 使用紫袍、藍灰肩披與琥珀杖。
- [弓手](source/hero-squad/archer-idle-concept-v1.png) 使用苔綠兜帽、短弓與箭袋。
- 兩張皆以[騎士原畫](source/loot-knight/style-sample-01/A/knight-full-body.png)為參考，採朝畫面左側的四分之三視角、約三頭身、左上光和硬邊像素輪廓。透明 PNG 為角色定裝方向稿。
- [騎士新裝](source/hero-squad/knight-outfit-concept-v1.png) 沿用原有臉型、站姿和短劍，換成銀鋼板甲、藍綠披風和四角星尖盾。已縮到 145 點高與法師、弓手並排檢查。

## 後續素材

| 項目 | 要畫的內容 |
| --- | --- |
| 盤邊人物 | 12-11 騎士換新裝，三位都要全畫（不沿用奪寶騎士）：待機、備戰、小反應、大獎、失望。張數照美術需求單 §2-2（每個動作補滿中間格）。 |
| 特色出招 | 騎士新畫劈出劍氣（不再沿用衝刺）。法師舉杖詠唱、施放火球、收勢。弓手拉弓、放箭、收勢。投射物、命中與鋪 WILD 由遊戲事件控制。 |
| HERO 頭像 | 騎士、法師、弓手各做一版，共用同一個 HERO symbol ID。每版交靜止、落地和中獎用素材。 |
| 免費遊戲技能橫幅 | 三位胸像各畫喊招 3–4 張、待機眨眼 1–2 張。招式名、色帶、明暗和光效由程式處理。 |
| 選角卡 | 三位各一張，取相同裁切高度、頭部比例與光向。 |

正式畫格沿用遊戲的 32 色主色票與約 145 點站姿高度。各動作以待機第 0 張為起訖，腳底對位，保留兩手、肩肘與道具最大幅度的空間。接圖後用固定盤面檢查桌機、直式與快轉，核對角色出手、投射物命中、WILD 生效與橫幅收起的順序。

## 首批提示詞

以內建 ImageGen 分別生成，各張都附上同一張騎士原畫。

### 騎士新裝

```text
Use case: precise-object-edit. Redesign only the outfit and shield of the attached original Hero Squad knight as a fresh, clearly distinguishable costume variant. Keep the same adult face with brown moustache, raised eyebrows and grin, head angle, left-facing three-quarter view, stout proportions, exact body pose, both planted boots, existing straight sword angled down to screen left, and composition. Preserve the opaque sprite on genuinely transparent alpha with clean outer edges. Outfit design: light cool steel-silver plate armor with chunky chamfered shoulders and a deep slate shadow ramp, small restrained brass rivets, a strong teal half-cape clasped to one shoulder with a round brass clasp, an open-face silver helm with cheek guards and a shorter swept teal plume, a wide dark leather belt, navy cloth beneath the armor. Change the round shield to a compact angular heater shield in the same position and footprint, with a bright brass rim and one bold ivory four-point star on a field of deep teal. The silver armor reads first, the teal cloth second; keep the silhouette stout and simple. Match the original's chunky 16-bit pixel-art rendering, hard stepped ink edges, simplified color clusters, warm upper-left light and extreme readability at 145 px tall. No scenery, no floor shadow, no glow, no text, no frame, no logo. Full outfit and all props inside the canvas.
```

### 法師

```text
Use case: stylized-concept. Create a single original full-body idle sprite concept for an adult companion from an original 16-bit dungeon RPG called Hero Squad. Attached original knight is a style and scale reference only. Match its fixed three-quarter camera facing screen LEFT, roughly three-head heroic chibi proportions, eye height, squat sturdy boots, dark ink outlines, simplified chunky pixel clusters, warm upper-left key light, clean restrained palette with 2–3 values per material and hard stepped edges. Pose relaxed but game-ready, both feet visible and planted. Face, hands and main prop clearly readable when reduced to 145 pixels tall. One centered character, generous margins so every extremity and prop stays inside the canvas. Transparent background and no cast shadow. No text, diagrams, borders, scenery, gradients, emissive glows, trails, noise, or antialiasing. A game sprite, with compact shape and decisive pixel clusters comparable to the reference. Subject: adult fire mage with a warm brown face, a slate-blue short shoulder mantle over a deep aubergine robe with brass clasp and small warm gold edging, short pale swept hair visible under a broad angular plum hood. A stout straight ashwood staff held in the screen-left hand, topped by a single amber faceted ember held inside a compact two-prong bronze crown. Staff crown level with the hood rather than above it. Free hand near waist, leather boots visible under split knee-length coat. Distinct tall staff silhouette and bold plum cloth shape.
```

### 弓手

```text
Use case: stylized-concept. Create a single original full-body idle sprite concept for an adult companion from an original 16-bit dungeon RPG called Hero Squad. Attached original knight is a style and scale reference only. Match its fixed three-quarter camera facing screen LEFT, roughly three-head heroic chibi proportions, eye height, squat sturdy boots, dark ink outlines, simplified chunky pixel clusters, warm upper-left key light, clean restrained palette with 2–3 values per material and hard stepped edges. Pose relaxed but game-ready, both feet visible and planted. Face, hands and main prop clearly readable when reduced to 145 pixels tall. One centered character, generous margins so every extremity and prop stays inside the canvas. Transparent background and no cast shadow. No text, diagrams, borders, scenery, gradients, emissive glows, trails, noise, or antialiasing. A game sprite, with compact shape and decisive pixel clusters comparable to the reference. Subject: adult elven archer with a tan face and short dark copper hair visible beneath a compact moss-green hood. Moss shoulder short cape, warm ochre scarf accent, dark brown fitted leather bracers and boots, compact tan belt and small quiver behind the shoulder. Hold a short recurved wooden bow low at screen left, un-nocked, with clear negative space between stave and taut thin string, one arm relaxed. Brisk grounded stance and readable curved bow silhouette. No flame, armor plating or shield.
```
