<script lang="ts">
	// A short tachometer sweep keyed to the actual tool tip. Run up to
	// full pressure, then send the hot rim and a few fragments outwards.
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as Ink } from 'pixi.js';
	import Cel from './Cel.svelte';
	const props: {
		x:number; y:number; radius:number; jade:boolean;
		charge:number; release:number;
	} = $props();
	const clamp=(n:number)=>Math.min(1,Math.max(0,n));
	const u=$derived(clamp(props.release));
	const c=$derived(props.release<0 ? clamp(props.charge) : 1);
	const power=$derived(c*c*(1-u)**1.35);
	const colour=$derived(props.jade ? 0x28baff : 0xff571a);
	const edge=$derived(props.jade ? 0xaffbff : 0xffdf82);
	const flash=$derived(Math.sin(Math.PI*clamp(u*2.6)));
	const sweep=Math.PI*1.48;
	function dial(g:Ink) {
		g.clear();
		const start=Math.PI*.76+.52*u;
		const r=55+33*c+85*(1-(1-u)**3);
		const arc = (radius:number,a:number,b:number,tint:number,width:number,alpha:number) =>
			g.arc(0,0,radius,a,b).stroke({color:tint,width,alpha});
		if(c>0 && u<.74) {
			const a=clamp(1-u/.74);
			arc(r,start,start+sweep*c,colour,8,a*.53);
			arc(r-6,start,start+sweep*c,edge,2,a);
			for(let i=0;i<18*c;i++) {
				const angle=start+sweep*i/18;
				arc(r+8,angle,angle+.123,i>13 ? 0xffffff : edge,i%3 ? 6 : 12,a);
			}
		}
		// The needle winds up with the wrist, then vanishes on release.
		if (!u) {
			const a = start+sweep*c, dx = Math.cos(a), dy = Math.sin(a);
			g.moveTo(dx*27,dy*27).lineTo(dx*(r+12),dy*(r+12))
				.stroke({color:0xfff9e1,width:5,cap:'round'});
			return;
		}
		for(let i=0;i<21;i++){
			const angle=i*2.4, seed=.5+.5*Math.sin(i*42.8);
			const p=clamp(u*(1+.56*seed)), length=76+seed*144;
			const tip=length*(1-(1-p)**2), tail=tip-(12+seed*38)*(1-p);
			const fall=(props.jade ? -42 : 92)*p*p;
			const x=Math.cos(angle), y=Math.sin(angle);
			g.moveTo(x*tail,y*tail+fall).lineTo(x*tip,y*tip+fall)
				.stroke({color:i%3 ? edge : 0xffffff,width:2+3*seed,alpha:1-p,cap:'round'});
		}
	}
</script>

{#if power>.003}
	<Container x={props.x} y={props.y} scale={props.radius/100} eventMode="none">
		<Sprite key="fxGlow" anchor={.5} tint={colour} width={222+155*flash} height={180+80*flash}
			blendMode="add" alpha={power*.84}/>
		<Graphics draw={dial} alpha={Math.min(1,power*2.5)}/>
		<Sprite key="hlLightTrail" anchor={.5} rotation={props.jade ? -.13 : -.34} width={96+268*flash} height={29+27*flash}
			tint={edge} blendMode="add" alpha={power}/>
		{#if props.release>=0}
			<Cel key2={props.jade ? 'hlNitro' : 'hlSparks'} frame={u*16} x={0} y={0}
				width={300+160*u} alpha={1-u} blendMode="add"/>
		{/if}
	</Container>
{/if}
