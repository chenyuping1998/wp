# Lumina SFX 用到的音效（2026-11-28）

來源：`wp/library/sounds/lumina-sfx`（v1.5.0）。音效授權 Lumina Open Game Audio License 1.0：渲染出的音效可放進遊戲出貨、免署名；不得把配方庫或整批渲染音檔另外打包散布。各配方底下的錄音為 CC0（freesound 等）。

| 遊戲內檔案 | Lumina 配方 | 用在哪裡 |
|---|---|---|
| `static/assets/audio/wild_alchemy/sfx/theme_cast.wav` | `close-lightning-thunder` | 人物出手（施放離開道具） |
| `static/assets/audio/wild_alchemy/sfx/theme_banner.wav` | `blacksmith-anvil-strike` | 大獎牌落定 |
| `static/assets/audio/wild_alchemy/sfx/theme_big.wav` | `campfire-crackle-loop` | 大場面爐火 |

重產：先跑 v3 音效產生器，再跑 `python design/add_lumina_sfx.py <渲染資料夾>`（它也會把長音效轉成 m4a 騰出空間）。
