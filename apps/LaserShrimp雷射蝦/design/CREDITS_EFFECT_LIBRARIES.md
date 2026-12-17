# Laser Shrimp 效果庫來源

| 遊戲效果 | 來源 | 授權 |
| --- | --- | --- |
| 雷射紋理 | Effekseer 的 blue_laser 範例所用 LaserMain02.png，AndrewFM | CC0 |
| 雷射折光、槍口與命中水壓 | 同一範例的 aurora01.png 與 Shock_wave004.png，AndrewFM | CC0 |
| 免費轉入場水壓波 | Ink Studio 的 ripple-into-a-vision，siliconjungle | MIT |
| 槍口與訊標聚合的局部光暈 | Ink Studio 的 Beacon halation，siliconjungle | MIT |
| 開火時的槍身補光 | Ink Studio 的 Lantern relight 用法，siliconjungle | MIT |
| 出膛、命中與收光的聲音 | Lumina SFX 的 beam-cutter-strike 與 electrical-arc-snap，LuminaBench contributors | Lumina Open Game Audio License 1.0 |

從本案執行 `python design/import_effekseer_laser.py` 可把工作區樣本轉成青綠、冰藍和琥珀三道橫向光帶。遊戲依實際槍口、光束前鋒和射色來取樣。[Effekseer 範例授權](../../../library/Effekseer/docs/readme_sample.txt) · [AndrewFM 範例](../../../library/Effekseer/Release/Sample/01_AndrewFM01/blue_laser.efkproj)

水壓波採用 Ink Studio 的正弦位移與指數衰減，改為盤心向外擴散，接在訊標聚合後、免費轉亮相前。執行版保留 MIT 授權。[漣漪原始碼](../../../library/ink-studio/src/webgl/transition-shaders.mjs) · [Ink Studio MIT](../static/assets/licenses/ink-studio.txt) · [動作及特效庫總表](../../../library/LIBRARIES.md)

光暈採 Beacon halation 的局部光源遮罩、核心亮度與外暈分層。槍口沿著實際炮口座標發光，盤心每收到一個訊標才加亮。 [Beacon halation 配方](../../../library/ink-studio/examples/effect-recipes/beacon-halation.json)

槍身補光沿用 Lantern relight 把光源和受光素材分開的做法。補光限制在《雷射蝦》原槍身的透明輪廓，隨抬槍、開火和收光移動。[Lantern relight 配方](../../../library/ink-studio/examples/effect-recipes/lantern-relight.json)

折光與水壓貼圖裁成三種遊戲色，折光受光束前緣與尾端遮罩限制，水壓依炮口和命中座標擴張。Lumina 兩個配方以遊戲專用參數渲染，經 EQ 後混入現有的發射、命中和收束音效。[音效來源與渲染參數](source/laser_audio/LICENSES.json)
