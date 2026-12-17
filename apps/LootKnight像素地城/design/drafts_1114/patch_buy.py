p='/Users/stone/stake-engine/wp-bounty/apps/BountyBlade/src/components/ui/ModalBuyBonus.svelte'
s=open(p).read()
s=s.replace("	import { FEATURE_RULES } from '../../game/featureRules';","	import { FEATURE_RULES, featureTextVars } from '../../game/featureRules';\n	import { FEATURE_BUYS } from '../../game/betModeMeta';")
s=s.replace("""	 * The feature-buy menu, overriding the shared one: one CARD per buy mode
	 * (FREE GAME 100×, SUPER FREE GAME 250×) — the feature scene behind it, the
	 * Scatter count that opens it and the WILD card it plays for drawn rather
	 * than described, and the price. The card wears the parchment frame
	 * (waPanel) over a sepia field; colours come from game/palette.ts.""","""	 * The feature-buy menu, overriding the shared one: one CARD per buy mode
	 * (VOLLEY 60×, DUEL 60×, BOUNTY HUNT 100×, SUPER BOUNTY HUNT 200×; costs
	 * from config): what the buy lands drawn rather than described (the VOLLEY /
	 * DUEL symbol, or the scatters that open the free game), a one-line summary
	 * (FEATURE_BUYS) and the price. Colours from game/palette.ts.""")
a=s.index("	/** Per-tier art, keyed by the maths mode")
b=s.index("	const costOf = ")
s=s[:a]+"""	/** Per-mode art, keyed by the maths mode so it cannot drift from betModeMeta. */
	type TierArt = { backdrop: string; icon: string; count: number; accent: string; glow: string; summary: string; rank: number };
	const V = $derived(featureTextVars(rulesLang()));
	const summaryOf = (mode: string) => FEATURE_BUYS.find((buy) => buy.mode === mode)?.summary(V) ?? '';
	const TIER_ART = $derived<Record<string, TierArt>>({
		BUY_FIRE: { backdrop: src('bbSceneMg'), icon: src('bbFIRE'), count: 1, accent: '#d9a441', glow: 'rgba(217,164,65,.5)', summary: summaryOf('BUY_FIRE'), rank: 1 },
		BUY_VS: { backdrop: src('bbSceneMg'), icon: src('bbVS'), count: 2, accent: '#d9a441', glow: 'rgba(217,164,65,.5)', summary: summaryOf('BUY_VS'), rank: 1 },
		BONUS: { backdrop: src('bbSceneFg'), icon: src('bbS'), count: FEATURE_RULES.triggerScatters, accent: '#ecd08f', glow: 'rgba(94,140,97,.6)', summary: summaryOf('BONUS'), rank: 1 },
		SUPER_BONUS: { backdrop: src('bbSceneSfg'), icon: src('bbS'), count: FEATURE_RULES.superTriggerScatters, accent: '#f2e8d5', glow: 'rgba(215,54,43,.55)', summary: summaryOf('SUPER_BONUS'), rank: 2 },
	});

"""+s[b:]
a=s.index("						<div class=\"art\">")
b=s.index("						<h3>{betMode.text.title}</h3>")
s=s[:a]+"""						<div class="art">
							<!-- what the buy lands, drawn rather than described -->
							<div class="scatters">
								{#each Array(art?.count ?? 1) as _, index (index)}
									<img class="scatter" style:animation-delay={`${index * 0.18}s`} src={art?.icon} alt="" />
								{/each}
							</div>
						</div>

"""+s[b:]
s=s.replace("<p class=\"gives\">{art?.givesLabel}</p>","<p class=\"gives\">{art?.summary}</p>")
s=s.replace("""						style:--card-frame={`url("${src('waPanel')}")`}
""","")
s=s.replace("""		grid-template-columns: repeat(2, minmax(0, 19rem));""","""		grid-template-columns: repeat(4, minmax(0, 14rem));""")
s=s.replace("""		@media (max-width: 46rem) {
			grid-template-columns: 1fr;
		}""","""		@media (max-width: 62rem) {
			grid-template-columns: repeat(2, minmax(0, 17rem));
		}
		@media (max-width: 34rem) {
			grid-template-columns: 1fr;
		}""")
s=s.replace("""		border-style: solid;
		border-width: 1.7rem;
		/* waPanel (ui-modal-b, 1060×673 runtime): parchment frame with verdigris
		   corner leaves; 58 source px takes the whole frame band and its corners */
		border-image: var(--card-frame) 58 stretch;""","""		border: 3px solid var(--capo-gold);
		border-radius: 14px;""")
s=s.replace("src={src('hmS')}","src={src('bbS')}").replace("src={src('hmW')}","src={src('bbW')}")
open(p,'w').write(s)
print('ok', 'hmS' in s, 'waPanel' in s, 'G.tiers' in s)
