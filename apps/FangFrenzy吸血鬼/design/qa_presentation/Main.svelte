<script lang="ts">import {Container} from 'pixi-svelte';import type {Snippet} from 'svelte';const {children}:{children:Snippet;alignVertical?:string}=$props();</script>
<Container>{@render children()}</Container>
