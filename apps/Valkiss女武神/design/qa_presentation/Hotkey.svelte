<script lang="ts">const {hotkey,onpress}:{hotkey:string;onpress:()=>void}=$props();</script>
<svelte:window onkeydown={e=>{if(e.code===hotkey&&!e.repeat){e.preventDefault();onpress();}}} />
