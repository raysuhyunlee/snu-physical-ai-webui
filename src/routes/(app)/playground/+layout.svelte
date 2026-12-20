<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';

	import { user } from '$lib/stores';
	import Playground from '$lib/components/playground/Playground.svelte';

	let loaded = false;

	// Playground is an admin tool: keep regular users out of it.
	onMount(async () => {
		if ($user?.role !== 'admin') {
			await goto('/', { replaceState: true });
			return;
		}
		loaded = true;
	});
</script>

{#if loaded}
	<Playground><slot /></Playground>
{/if}
