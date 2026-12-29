# 催眠猴 12-09 畫風定錨（style frame）生圖單

說明在 build_order.py 開頭。

| 項目 | 提示詞 | 參考圖 | 候選 | 畫布 | 內容 |
|---|---|---|---:|---|---|
| bg-mg | prompts/bg-mg.txt | refs/style-anchor.png | 2 | 1536×1024 | MG 背景（馬戲團市集、白天；之後整批拆物件層） |
| card-high | prompts/card-high.txt | refs/style-anchor.png | 2 | 1024×1024 | 大圖騰卡框（空白欄位；每個大圖騰的欄位底色由 Claude 調） |
| card-low | prompts/card-low.txt | refs/style-anchor.png | 2 | 1024×1024 | 小圖騰（菱形；四個小圖同框、換欄位色與花色） |
| card-h1-redrawn | prompts/card-h1-redrawn.txt | refs/style-anchor.png | 2 | 1024×1024 | 對照用：大圖騰重畫（高帽）放在卡上；和「現有圖騰＋新卡」並排給 Stone 選 |
| board-frame | prompts/board-frame.txt | refs/style-anchor.png | 2 | 1536×1024 | 盤框（九宮格：四角圓章；洞口 6:5） |
| bar-console | prompts/bar-console.txt | refs/style-anchor.png | 2 | 1536×1024 | 下注列底板（九宮格；兩端斜紋帶，不放圓物） |
| readout-plate | prompts/readout-plate.txt | refs/style-anchor.png | 2 | 1536×1024 | BALANCE／WIN／BET 讀數牌（九宮格） |
