# Zombie Siege：外部素材

## 特效（`static/assets/sprites/zombieSiege/scene/fx.webp`）
`design/build_siege_fx.mjs` 用 PixelFX（MIT，`wp/library/pixelfx`，https://github.com/patch-gg/pixelfx）即時算出來，換成本款 `palette_zombie.json` 的顏色，並拿掉硬邊光環和小十字星。用到：muzzle-pistol、muzzle-shotgun、confetti、blunt-hit、bullet-impact、firework-burst、acid-splash、ricochet、cartoon-pow、heavy-landing、small-explosion、big-explosion、flare、charmed、exclamation、geyser、zap-hit、crit-hit、flame-pillar。

「底片燒穿」轉場（`src/game/filmBurn.ts`）的燃燒場、火邊、火舌和餘燼做法改寫自 PixelFX 的 transitions/burn-away（同一份 MIT 授權），顏色和形狀照本款重寫，可用在任何畫面比例。

## 音效與語音
逐檔來源與授權在 `design/source/zombie_siege_audio/LICENSES.json`（Lumina SFX 單支渲染、CC0 錄音、自製合成）和 `VOICE_SOURCES.json`、`dialogue/manifest.json`（人聲）。

## PixelFX 授權全文

MIT License

Copyright (c) 2026 Patch
Copyright (c) 2026 Hugo Duprez

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
