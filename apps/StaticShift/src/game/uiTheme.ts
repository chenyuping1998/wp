export const uiSkin:string='platform';
import { GAME_FONT, NUMBER_FONT, BODY_FONT } from './fonts';
import { setUiTheme } from 'components-ui-pixi';
import { stateConfig } from 'state-shared';
if(typeof document!=='undefined') document.documentElement.dataset.uiSkin='platform';
setUiTheme({
 // labels in the hand-lettered display face (Archivo bold read as a stock UI font)
 fontFamily:GAME_FONT,fontWeight:'400',valueFontFamily:NUMBER_FONT,valueFontWeight:'400',labelFontWeight:'400',
 betBarLayout:'compactBottom',barStyle:'flat',barFill:0x22252e,barAlpha:1,
 panelFill:0x22252e,panelBorder:0x535e88,labelFill:0xaab4cb,balanceLabelFill:0xaab4cb,
 winAccent:{border:0xb8d080,label:0xb8d080},betAccent:{border:0x535e88,label:0xaab4cb},
 valueFill:0xe5e2d6,valueStroke:0x22252e,valueShadow:0x22252e,
 buttonFill:0xe5e2d6,buttonFillLight:0xe7aa53,buttonFillDisabled:0x535e88,buttonFillActive:0xe7aa53,
 buttonBorder:0x15191f,buttonBorderWidth:2,buttonBorderWidthActive:4,
 buttonIconFill:0x22252e,buttonIconStroke:0xe5e2d6,
 betFill:0xb8d080,betBorder:0x15191f,
 buyBonusOnRail:false,buyBonusButtonScale:.72,buyBonusHideInFreeSpins:true,
 buyBonusLabelFill:0x15191f,buyBonusLabelSizeRatio:.41,buyBonusLabelWrapWidth:118,buyBonusLabelOffsetY:-.03,portraitBuyBonusScale:1.55,
 buyBonusPlateScale:1,buyBonusPlateInset:{width:.96,height:.4},buyBonusHighlightPad:0,
 buyBonusDisabledStyle:'dim',buyBonusDisabledTint:0x8294b6,buyBonusIdleTint:0xffffff,
 buyBonusHoverSprite:'buyBonusGlyph',buyBonusHoverSpriteTint:0xffffff,buyBonusHoverSpriteBlend:'normal',
 sprites:{buyBonus:'gbUiBuyBonusStone',buyBonusGlyph:'gbUiBuyBonusStoneLit',bar:'ssBarPlate'},
 // bar_plate.png (2026-11-05): 64px end caps either side keep their VU/knob; only the dark middle stretches
 barSpriteSlice:64,
 hoverHighlight:true,hoverPlateLight:0xe7aa53,pressFeedback:true,spinButtonGlow:false,
 portraitSideButtonX:430,portraitStepButtonScale:.68,stepButtonScale:.46,stepButtonGap:28,stepperLayout:'flank',
 valuePop:.12,winFlashTint:0xb8d080,
 // 12-06: the platform conventions Pickle Panic and Sumo Monkey ship with (same MummyBar): shift-key shortcuts
 // (Shift+I rules, Shift+P paytable, T turbo, S sound, A autoplay — house-rules B16's phone-memory probe opens the
 // panels this way), hold -/+ to keep stepping, a short spin lock after a stake change, panels closing on spin.
 platformUx:{betRepeatMs:150,betToSpinCooldownMs:500,idleReminderMs:30000,idlePulseMs:2000,shortcuts:true,keybindThrottleMs:100,closePanelsOnSpin:true},
 icons:{menu:'gbIconMenu',menuExit:'gbIconMenuExit',settings:'gbIconSettings',info:'gbIconInfo',payTable:'gbIconPayTable',soundOn:'gbIconSoundOn',soundOff:'gbIconSoundOff',autoSpin:'gbIconAutoSpin',replay:'gbIconReplay'},
 autoSpinsCounterFill:0x22252e,autoSpinsCounterBorder:0xb8d080,autoSpinsCounterLabel:0xe5e2d6,autoSpinsCounterLabelStroke:0x22252e,
});
stateConfig.explainInsufficientBalance=true;
