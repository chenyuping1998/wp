<script lang="ts">
 const { title, subtitle = 'STATIC SHIFT · FIELD GUIDE', channel = 'INFO' }: {
  title: string; subtitle?: string; channel?: string;
 } = $props();
</script>

<header class="broadcast-heading">
 <div class="frequency" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
 <div class="heading-copy"><span>{subtitle}</span><h2>{title}</h2></div>
 <div class="channel"><b>●</b>{channel}</div>
</header>

<style>
 .broadcast-heading { display:flex; align-items:center; gap:18px; padding:22px 24px; color:#f0ead9; background:#242735; border-bottom:3px solid #15191f; }
 .heading-copy { flex:1; min-width:0; }
 .heading-copy span { display:block; font:800 10px/1.4 var(--gb-body-font,sans-serif); letter-spacing:2px; color:#bacb85; }
 .heading-copy h2 { margin:5px 0 0; color:#f0ead9 !important; font:400 clamp(22px,3vw,32px)/1.15 var(--gb-display-font,sans-serif); letter-spacing:.4px; }
 .channel { display:flex; align-items:center; gap:7px; padding:8px 10px; border:1px solid #6a718a; border-radius:3px; color:#f0ead9; font:800 10px var(--gb-body-font,sans-serif); letter-spacing:1px; white-space:nowrap; }
 .channel b { color:#b8d080; font-size:12px; }
 .frequency { display:flex; align-items:center; justify-content:center; gap:3px; width:46px; height:42px; flex-shrink:0; }
 .frequency i { display:block; width:4px; height:14px; background:#b8d080; }
 .frequency i:nth-child(2),.frequency i:nth-child(6) {height:26px;}
 .frequency i:nth-child(3),.frequency i:nth-child(5) {height:36px;}
 .frequency i:nth-child(4) {height:21px;background:#e7aa53;}
 @media(max-width:520px) { .broadcast-heading {padding:16px 14px;gap:10px;} .frequency {width:31px;gap:2px;} .channel {padding:7px;font-size:9px;} .heading-copy span {font-size:8px;letter-spacing:1.3px;} }
</style>
