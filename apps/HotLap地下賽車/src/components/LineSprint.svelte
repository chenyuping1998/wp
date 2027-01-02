<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as Ink } from 'pixi.js';
	import { clampUnit, raceCourse, FLAG_SWEEP, FLAG_END, type TrailPoint } from '../game/fangPresentation';
	import Cel from './Cel.svelte';

	const props: { crowded: boolean; points: TrailPoint[]; age: number; cell: number; blue: boolean; duration: number } = $props();
	const unit = $derived(props.cell);
	const course = $derived(raceCourse(props.points,unit));
	const distance = $derived(course.distance);
	const last = $derived(props.points[props.points.length-1]);
	const colour = $derived(props.blue ? 0x42caff : 0xff8524);
	const progress = $derived(clampUnit(props.age / props.duration));
	const car = $derived(course.at(progress));
	const finish = $derived(props.age - props.duration);
	const flagAngle = $derived(course.heading(distance,unit*.1));
	const ease = (v:number) => { const t=clampUnit(v); return t*t*(3-2*t); };
	const returnT = $derived(clampUnit(finish/FLAG_SWEEP));
	const sweep = $derived(distance*(1-returnT*(.72+.28*returnT)));
	const fold = $derived(ease((finish+.035)/.178));
	const fade = $derived(1-ease((finish-FLAG_SWEEP)/(FLAG_END-FLAG_SWEEP)));
	const tip = $derived(course.position(sweep));
	const brake = $derived(Math.abs(car.drift));

	// The flag trails the rear bumper, then unfurls from the finish line
	// and rolls back across the paid route. Keep its checks in the same
	// distance coordinates through the turn so the fabric never flips.
	function cloth(g: Ink) {
		g.clear();
		if (distance < 1) return;
		const span = Math.min(distance,unit*(props.crowded ? 1.55 : 2.24));
		const end = car.d - unit*.13*(1-fold);
		const tail = Math.max(0,end-span);
		const start = Math.min(tail,sweep);
		const pitch = unit*(props.crowded ? .112 : .147);
		const width = (props.crowded ? .28+.19*fold : .37+.32*fold)*unit*ease(progress*6)*fade;
		if (end<=start || width<.1) return;
		function section(d:number) {
			const p=course.position(d);
			const angle=course.heading(d,.22*unit);
			const wave=d/unit*5.25 - props.age*10;
			const billow = Math.sin(wave);
			const opening = ease((d-sweep+unit*.27)/(unit*.55))*fold;
			const taper = ease((d-tail+unit*.07)/(unit*1.44));
			const trailing = 1-ease((d-sweep-unit*1.58)/(unit*1.71));
			const a = Math.max(taper*(1-ease((returnT-.15)/.41)),opening*trailing);
			// Pull the outer hem taut through bends, leave a free rippling centre.
			const height = width*(.26+.74*a)*(.98+.09*Math.cos(wave));
			const edge=(row:number)=>{
				const w=height*((row/4-.5)+.092*billow);
				return [p.x-Math.sin(angle)*w,p.y+Math.cos(angle)*w];
			};
			return { points:[0,1,2,3,4].map(edge), alpha:ease(a*4)*fade,
				light:.85+.135*Math.cos(wave-.72) };
		}
		// Roll the front of the crest back without losing the outbound tail.
		// Every other square shares the same black underlay.
		const first=Math.floor(start/pitch);
		let prev=section(start);
		for(let col=first;col*pitch<end;col++){
			const next=section(Math.min(end,(col+1)*pitch));
			const a=prev.points,b=next.points;
			const alpha=(prev.alpha+next.alpha)*.5;
			if(alpha>.012){
				g.poly([...a[0],...b[0],...b[4],...a[4]]).fill({color:0x070910,alpha});
				for(let row=col%2;row<4;row+=2)
					g.poly([...a[row],...b[row],...b[row+1],...a[row+1]])
						.fill({color:0xffffff,alpha:prev.light*alpha});
				for(const j of [0,4])
					g.moveTo(a[j][0],a[j][1]).lineTo(b[j][0],b[j][1])
						.stroke({color:colour,width:2.2*unit/118,alpha,cap:'round'});
			}
			prev=next;
		}
	}

	// Top-down race miniature. Local +X is forward. Paint once per livery.
	function body(g: Ink) {
		g.clear();
		const paint = props.blue ? 0x008ad8 : 0xe63210;
		const highlight = props.blue ? 0x7deaff : 0xffaa3c;
		g.roundRect(-25,-11,51,25,8).fill({color:0x050911,alpha:.8});
		for (const y of [-13,7]) for (const x of [-20,10])
			g.roundRect(x,y,11,6,2).fill(0x101116).stroke({color:0x68666b,width:.7});
		g.poly([-24,-9,-18,-12,13,-12,23,-9,26,-5,26,5,23,9,13,12,-18,12,-24,9])
			.fill(paint).stroke({color:0x100e12,width:1.8});
		g.roundRect(-22,-2.2,47,4.4,1).fill(0xffefd0);
		g.rect(-22,-.55,47,1.1).fill(paint);
		g.poly([-16,-7,8,-9,14,-6,14,6,8,9,-16,7]).fill(0x0b1723).stroke({color:highlight,width:1});
		g.poly([5,-7,9,-7,13,-4,13,5,10,7,5,7,7,0]).fill(0x416681);
		g.poly([6,-6,9,-6,12,-4,7,2]).fill(0xb7e5ef);
		g.roundRect(-10,-6,15,12,3).fill(paint);
		g.rect(-9,-1.6,13,3.2).fill(0xfff3d4);
		for (const sign of [-1,1]) {
			g.moveTo(-17,sign*10).lineTo(13,sign*10).lineTo(19,sign*8).stroke({color:highlight,width:1.8});
			g.moveTo(20,sign*8).lineTo(24,sign*4).stroke({color:0xffffec,width:2.5,cap:'round'});
			g.rect(-24,sign*6-2,3,4).fill(0xff7254);
		}
		g.roundRect(-25,-13,4,26,1).fill(0x151c25).stroke({color:0xbecad5,width:.8});
	}
	function stripe(g: Ink) {
		g.clear();
		g.rect(-6,-17,12,34).fill(0x10131b).stroke({color:0xcbd3d7,width:1});
		for(let i=0;i<6;i++) g.rect(-5+5*(i%2),-15+i*5,5,5).fill(0xffffff);
	}
</script>

<Graphics draw={cloth}/>
{#if finish >= 0 && finish < FLAG_SWEEP}
	<Container x={tip.x} y={tip.y} rotation={course.heading(sweep,.2*unit)} alpha={Math.sin(Math.PI*returnT)**.5}>
		<Sprite key="hlLightTrail" x={0} y={0} anchor={{x:0,y:.5}} width={unit*.83} height={unit*.26}
			tint={colour} blendMode="add" />
		<Sprite key="fxGlow" anchor={.5} width={unit*.19} height={unit*.87} tint={colour} blendMode="add"/>
	</Container>
{/if}
<Container x={last.x} y={last.y} rotation={flagAngle} scale={unit/118} alpha={clampUnit(1-finish/.18)}>
	<Graphics draw={stripe}/>
</Container>
{#if finish < .13}
	<Container x={car.x} y={car.y} rotation={car.angle} scale={unit/106} alpha={clampUnit(1-finish/.13)*ease(progress*12)}>
		{#each [-1,1] as side}
			<Sprite key="hlLightTrail" x={-19} y={side*6} anchor={{x:1,y:.5}}
				width={(18+52*progress)*(1-.55*brake)} height={10} tint={colour} blendMode="add" />
			<Sprite key="fxGlow" x={27} y={side*6} anchor={.5} width={31} height={14} tint={0xfff6d9} blendMode="add"/>
			<Sprite key="fxGlow" x={-25} y={side*7} anchor={.5} width={28} height={18} tint={0xff3824} blendMode="add" alpha={brake}/>
		{/each}
		{#if brake>.04}
			<Cel key2="hlSmoke" frame={progress*15} x={-32} y={-car.drift*19} width={52} alpha={brake*.68}/>
		{/if}
		<Graphics draw={body}/>
	</Container>
{/if}
{#if finish >= 0 && finish < .42}
	<Cel key2="hlSparks" frame={finish*16/.42} x={last.x} y={last.y} width={unit*1.14}
		rotation={flagAngle} blendMode="add" alpha={1-finish/.42} />
{/if}
