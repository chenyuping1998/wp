<script lang="ts">
	/**
	 * 12-11（使用者）：info 和 paytable 合成一個 GAME INFO。獎表內容在 PayTableBody，
	 * 由 ModalGameRules 當前兩頁顯示；任何地方仍開 'payTable'（快捷鍵、共用元件）就轉到
	 * GAME INFO 的獎表頁。
	 */
	import { stateModal } from 'state-shared';
	import { infoNav } from '../../game/infoNav.svelte';

	$effect(() => {
		if (stateModal.modal?.name === 'payTable') {
			infoNav.page = 'symbols';
			stateModal.modal = { name: 'gameRules' };
		}
	});
</script>
