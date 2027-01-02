# Pixel Heist 技能演出素材

`build_skill_fx.mjs` 取用工作區 PixelFX 的 spell-charge 配方做出手蓄力；`build_caper_fx.mjs` 取用 plasma-explosion、parry、barrel-explosion、grenade、coin-drop、ice-shatter、poof 做命中與獎圖特效。兩者都調整時間、取景、色票和亮度，並拿掉光環與星芒。人物和獎圖為本案設計。

技能聲音由 `build_pixel_heist_audio.py` 產生。arc_data 使用 Lumina 的 ph-key-return，arc_brass 使用 Kenney 金屬與硬幣和 VCSL 指鈸，arc_fuse 使用 VCSL 小鼓，bank_in 使用 Kenney 卡榫與硬幣和 VCSL 木琴。授權見 `source/pixel_heist_audio/LICENSES.json`。

## 角色語音

三位角色各 22 句英文台詞，用本機的 Kokoro 82M（Apache-2.0）與 kokoro-onnx（MIT）錄製。台詞表是 `design/crew_lines.json`，產生器是 `design/build_crew_voices.py`，原始錄音在 `source/pixel_heist_audio/voices/kokoro/`。音高起伏、壓縮與音量由產生器處理。

第一版 10 句用 OpenAI Sound 製作，原始 WAV 保留在 `source/pixel_heist_audio/voices/` 各角色目錄。2027-01-02 改成同一聲線重錄，遊戲內不再使用。

## PixelFX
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
