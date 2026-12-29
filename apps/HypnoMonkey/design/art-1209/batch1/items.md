# 催眠猴 12-09 整批重畫生圖單（batch1）

說明在 build_order.py 開頭。

| 項目 | 提示詞 | 參考圖 | 候選 | 畫布 | 內容 |
|---|---|---|---:|---|---|
| suit-sheet | prompts/suit-sheet.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1024×1024 | 小圖四種花色（貼在 card-low 上；欄位色 Claude 調：星金、月紅、菱青、心紫） |
| watches-tiers | prompts/watches-tiers.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 懷錶倍數五階（<8 青、8–14 藍、15–99 紫、100–249 紅＋燈泡、250+ 金＋放射） |
| watches-metal | prompts/watches-metal.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 懷錶三色（MultiplierFx 的銅、銀、金） |
| bg-mg-plate | prompts/bg-mg-plate.txt | refs/style-anchor.png, refs/kit-anchor.png, refs/bg-mg-approved.png | 2 | 1536×1024 | MG 底圖（定稿 A 去掉彩旗、氣球、雲；會動的另畫） |
| bg-mg-objects | prompts/bg-mg-objects.txt | refs/style-anchor.png, refs/kit-anchor.png, refs/bg-mg-approved.png | 2 | 1536×1024 | MG 會動的物件（兩串彩旗、氣球、三朵雲、小旗） |
| bg-fg-plate | prompts/bg-fg-plate.txt | refs/style-anchor.png, refs/kit-anchor.png, refs/bg-mg-approved.png | 2 | 1536×1024 | FG 底圖（大帳篷內、明亮；光束另畫） |
| bg-fg-objects | prompts/bg-fg-objects.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | FG 會動的物件（燈泡串、兩道光束、彩旗、彩紙） |
| curtain | prompts/curtain.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1024×1536 | 轉場布幕（半邊；兩片在畫面中間合起） |
| props-row | prompts/props-row.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 盤面左下道具列（螺旋棒棒糖牌、氣球） |
| round-buttons | prompts/round-buttons.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 小圓鈕一般＋亮（選單、−、＋、自動、加速） |
| spin-button | prompts/spin-button.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 轉動鈕一般＋亮（紅鈕＋金圈＋紅白圓章圈） |
| buy-sign | prompts/buy-sign.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | BUY BONUS 直立牌一般＋亮（字由遊戲寫兩行） |
| icon-sheet | prompts/icon-sheet.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1024×1024 | 手繪墨色圖示 16 個（取代梅杜莎通用白圖示） |
| popup-frame | prompts/popup-frame.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 彈窗框（押注、自動轉、選單、設定、付費表、購買視窗） |
| option-tiles | prompts/option-tiles.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 押注金額／自動轉次數選項格（一般＋選中） |
| cta-button | prompts/cta-button.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 購買／確認／START 鈕（一般＋亮） |
| feature-card | prompts/feature-card.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1024×1536 | 購買視窗與開場頁功能卡（直式） |
| fs-counter | prompts/fs-counter.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | FG 剩餘次數牌 |
| fs-sign | prompts/fs-sign.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | FG 開場大招牌（字由遊戲排） |
| amount-plates | prompts/amount-plates.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | FG 累計倍數牌三階（一般、燈泡、燈亮＋放射） |
| banner-big | prompts/banner-big.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 大獎牌 1 BIG（最樸素） |
| banner-super | prompts/banner-super.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 大獎牌 2 SUPER（加星） |
| banner-mega | prompts/banner-mega.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 大獎牌 3 MEGA（加燈泡） |
| banner-epic | prompts/banner-epic.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 大獎牌 4 EPIC（加圓章、頂冠） |
| banner-max | prompts/banner-max.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1536×1024 | 大獎牌 5 MAX（最華麗：燈亮、螺旋徽、放射） |
| intro-1 | prompts/intro-1.txt | refs/style-anchor.png, refs/kit-anchor.png, refs/bg-mg-approved.png | 2 | 1536×1024 | 開場卡 1：圖騰消除＋Scatter（不畫角色） |
| intro-2 | prompts/intro-2.txt | refs/style-anchor.png, refs/kit-anchor.png, refs/bg-mg-approved.png | 2 | 1536×1024 | 開場卡 2：懷錶倍數（左 40% 留給團長） |
| intro-3 | prompts/intro-3.txt | refs/style-anchor.png, refs/kit-anchor.png, refs/bg-mg-approved.png | 2 | 1536×1024 | 開場卡 3：FG 累計倍數（右 40% 留給助手） |
| fx-sheet | prompts/fx-sheet.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1024×1024 | 特效零件（彩紙、星芒、螺旋、煙、錶面裂紋、速度線、小放射） |
| ray-burst | prompts/ray-burst.txt | refs/style-anchor.png, refs/kit-anchor.png | 2 | 1024×1024 | 中獎／大獎放射光（圖騰後面、大獎牌後面） |
