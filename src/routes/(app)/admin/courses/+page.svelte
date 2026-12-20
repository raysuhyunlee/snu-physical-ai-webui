<script lang="ts">
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';

	// Courses live in Settings now; keep the old address working.
	onMount(() => {
		goto('/settings/admin/courses', { replaceState: true });
	});
</script>
