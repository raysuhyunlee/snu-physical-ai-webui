<script lang="ts">
	import { getContext } from 'svelte';
	import { courses, selectedCourse } from '$lib/stores';

	const i18n = getContext('i18n');

	const select = (course) => {
		// A course must always remain selected — no deselect.
		selectedCourse.set(course);
		localStorage.setItem('selectedCourseId', course.id);
	};
</script>

{#if ($courses ?? []).length > 0}
	<div class="flex items-center justify-center gap-1 overflow-x-auto scrollbar-none w-full max-w-xl px-5">
		{#each $courses as course (course.id)}
			<button
				class="px-3 py-1 rounded-full text-sm whitespace-nowrap transition flex-none {$selectedCourse?.id ===
				course.id
					? 'bg-base-100 dark:bg-base-800 text-base-900 dark:text-base-100 font-medium'
					: 'text-base-400 dark:text-base-500 hover:text-base-700 dark:hover:text-base-200'}"
				title={course.name}
				on:click={() => select(course)}
			>
				{course.name}
			</button>
		{/each}
	</div>
{/if}
