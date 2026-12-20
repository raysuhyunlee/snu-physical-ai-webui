<script lang="ts">
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';

	import { getAccessToken } from '$lib/stores/session';
	import {
		getCourses,
		getCourseById,
		createNewCourse,
		updateCourseById,
		deleteCourseById,
		addFileToCourseById,
		removeFileFromCourseById
	} from '$lib/apis/courses';
	import { uploadFile } from '$lib/apis/files';
	import { courses as coursesStore, models } from '$lib/stores';

	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');

	let loaded = false;
	let courses: any[] = [];

	let selectedCourse: any = null; // detailed course (with files)
	let uploading = false;
	let savingPrompts = false;

	// create form
	let showCreate = false;
	let newName = '';

	let fileInputElement: HTMLInputElement;

	const loadCourses = async () => {
		const res = await getCourses(getAccessToken()).catch((e) => {
			toast.error(`${e}`);
			return null;
		});
		courses = (res?.items ?? []).sort((a, b) => (a.name ?? '').localeCompare(b.name ?? ''));
		coursesStore.set(courses);
	};

	const selectCourse = async (id: string) => {
		const course = await getCourseById(getAccessToken(), id).catch((e) => {
			toast.error(`${e}`);
			return null;
		});
		selectedCourse = course
			? { ...course, prompt_suggestions: course.prompt_suggestions ?? [] }
			: null;
	};

	const createHandler = async () => {
		if (!newName.trim()) {
			toast.error($i18n.t('Name is required'));
			return;
		}
		const res = await createNewCourse(getAccessToken(), newName.trim()).catch((e) => {
			toast.error(`${e}`);
			return null;
		});
		if (res) {
			toast.success($i18n.t('Course created'));
			showCreate = false;
			newName = '';
			await loadCourses();
			await selectCourse(res.id);
		}
	};

	const updateModelHandler = async (event: Event) => {
		if (!selectedCourse) return;
		const modelId = (event.currentTarget as HTMLSelectElement).value || null;
		const res = await updateCourseById(getAccessToken(), selectedCourse.id, {
			name: selectedCourse.name,
			model_id: modelId,
			prompt_suggestions: selectedCourse.prompt_suggestions ?? []
		}).catch((e) => {
			toast.error(`${e}`);
			return null;
		});
		if (res) {
			selectedCourse = {
				...selectedCourse,
				model_id: res.model_id ?? null,
				prompt_suggestions: res.prompt_suggestions ?? []
			};
			toast.success($i18n.t('Course model updated'));
			await loadCourses();
		}
	};

	const addPromptHandler = () => {
		if (!selectedCourse) return;
		selectedCourse = {
			...selectedCourse,
			prompt_suggestions: [...(selectedCourse.prompt_suggestions ?? []), { content: '' }]
		};
	};

	const removePromptHandler = (index: number) => {
		if (!selectedCourse) return;
		selectedCourse = {
			...selectedCourse,
			prompt_suggestions: (selectedCourse.prompt_suggestions ?? []).filter(
				(_: unknown, i: number) => i !== index
			)
		};
	};

	const savePromptsHandler = async () => {
		if (!selectedCourse) return;
		savingPrompts = true;
		const prompt_suggestions = (selectedCourse.prompt_suggestions ?? [])
			.map((suggestion: any) => ({ ...suggestion, content: (suggestion?.content ?? '').trim() }))
			.filter((suggestion: any) => suggestion.content);
		const res = await updateCourseById(getAccessToken(), selectedCourse.id, {
			name: selectedCourse.name,
			model_id: selectedCourse.model_id ?? null,
			prompt_suggestions
		}).catch((e) => {
			toast.error(`${e}`);
			return null;
		});
		savingPrompts = false;
		if (res) {
			selectedCourse = { ...selectedCourse, prompt_suggestions: res.prompt_suggestions ?? [] };
			toast.success($i18n.t('Course prompts saved'));
			await loadCourses();
		}
	};

	const deleteHandler = async (id: string) => {
		const res = await deleteCourseById(getAccessToken(), id).catch((e) => {
			toast.error(`${e}`);
			return null;
		});
		if (res) {
			toast.success($i18n.t('Course deleted'));
			if (selectedCourse?.id === id) selectedCourse = null;
			await loadCourses();
		}
	};

	const uploadHandler = async (event: Event) => {
		const file = (event.currentTarget as HTMLInputElement).files?.[0];
		if (!file || !selectedCourse) return;

		uploading = true;
		try {
			const uploaded = await uploadFile(getAccessToken(), file);
			if (!uploaded?.id) throw $i18n.t('Upload failed');
			await addFileToCourseById(getAccessToken(), selectedCourse.id, uploaded.id);
			toast.success($i18n.t('Material uploaded'));
			await selectCourse(selectedCourse.id);
		} catch (e) {
			toast.error(`${e}`);
		} finally {
			uploading = false;
			if (fileInputElement) fileInputElement.value = '';
		}
	};

	const removeFileHandler = async (fileId: string) => {
		const res = await removeFileFromCourseById(getAccessToken(), selectedCourse.id, fileId).catch(
			(e) => {
				toast.error(`${e}`);
				return null;
			}
		);
		if (res) {
			toast.success($i18n.t('Material removed'));
			await selectCourse(selectedCourse.id);
		}
	};

	onMount(async () => {
		await loadCourses();
		loaded = true;
	});
</script>

{#if loaded}
	<div class="flex flex-col md:flex-row gap-4 px-4 md:px-8 py-2 h-full">
		<!-- Course list -->
		<div class="md:w-1/3 w-full flex flex-col gap-2">
			<div class="flex items-center justify-between">
				<div class="text-lg font-medium">{$i18n.t('Courses')}</div>
				<button
					class="px-2.5 py-1 text-sm rounded-lg bg-base-100 dark:bg-base-850 hover:bg-base-200 dark:hover:bg-base-800 transition"
					on:click={() => (showCreate = !showCreate)}
				>
					{$i18n.t('New Course')}
				</button>
			</div>

			{#if showCreate}
				<div class="flex flex-col gap-2 p-3 rounded-lg bg-base-50 dark:bg-base-900">
					<input
						class="px-3 py-1.5 text-sm rounded-lg bg-base-0 dark:bg-base-850 outline-none"
						placeholder={$i18n.t('Course name')}
						bind:value={newName}
					/>
					<div class="flex justify-end gap-2">
						<button
							class="px-2.5 py-1 text-sm rounded-lg hover:bg-base-100 dark:hover:bg-base-850 transition"
							on:click={() => (showCreate = false)}>{$i18n.t('Cancel')}</button
						>
						<button
							class="px-2.5 py-1 text-sm rounded-lg bg-black text-white dark:bg-white dark:text-black transition"
							on:click={createHandler}>{$i18n.t('Create')}</button
						>
					</div>
				</div>
			{/if}

			<div class="flex flex-col gap-1 overflow-y-auto">
				{#each courses as course (course.id)}
					<button
						class="flex flex-col text-left px-3 py-2 rounded-lg transition {selectedCourse?.id ===
						course.id
							? 'bg-base-100 dark:bg-base-850'
							: 'hover:bg-base-50 dark:hover:bg-base-900'}"
						on:click={() => selectCourse(course.id)}
					>
						<div class="text-sm font-medium">{course.name}</div>
					</button>
				{:else}
					<div class="text-sm text-base-500 px-3 py-2">{$i18n.t('No courses yet')}</div>
				{/each}
			</div>
		</div>

		<!-- Course detail -->
		<div class="md:w-2/3 w-full flex flex-col gap-3">
			{#if selectedCourse}
				<div class="flex items-start justify-between">
					<div>
						<div class="text-lg font-medium">{selectedCourse.name}</div>
					</div>
					<button
						class="px-2.5 py-1 text-sm rounded-lg text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 transition"
						on:click={() => deleteHandler(selectedCourse.id)}>{$i18n.t('Delete')}</button
					>
				</div>

				<div class="flex flex-col gap-1">
					<div class="text-sm font-medium">{$i18n.t('Model')}</div>
					<select
						class="px-3 py-1.5 text-sm rounded-lg bg-base-50 dark:bg-base-900 outline-none"
						value={selectedCourse.model_id ?? ''}
						on:change={updateModelHandler}
					>
						<option value="">{$i18n.t('No model selected')}</option>
						{#each ($models ?? []).filter((m) => m.id) as model (model.id)}
							<option value={model.id}>{model.name ?? model.id}</option>
						{/each}
					</select>
					{#if selectedCourse.model_id}
						<div class="text-xs text-amber-600 dark:text-amber-500">
							{$i18n.t(
								'Students can only use this course when the selected model is shared with them. Check the model access in Workspace → Models.'
							)}
						</div>
					{/if}
				</div>

				<div class="flex flex-col gap-1">
					<div class="flex items-center justify-between">
						<div class="text-sm font-medium">{$i18n.t('Example Prompts')}</div>
						<button
							class="px-2.5 py-1 text-sm rounded-lg bg-base-100 dark:bg-base-850 hover:bg-base-200 dark:hover:bg-base-800 transition"
							on:click={addPromptHandler}
						>
							{$i18n.t('Add prompt')}
						</button>
					</div>
					<div class="text-xs text-base-500">
						{$i18n.t('Shown on the new chat screen while this course is selected.')}
					</div>
					{#each selectedCourse.prompt_suggestions ?? [] as suggestion, index}
						<div class="flex items-center gap-2">
							<input
								class="min-w-0 flex-1 px-3 py-1.5 text-sm rounded-lg bg-base-50 dark:bg-base-900 outline-none"
								placeholder={$i18n.t('Prompt')}
								bind:value={suggestion.content}
							/>
							<button
								class="text-xs text-red-500 hover:underline shrink-0"
								on:click={() => removePromptHandler(index)}
							>
								{$i18n.t('Remove')}
							</button>
						</div>
					{:else}
						<div class="text-sm text-base-500 px-3 py-2">{$i18n.t('No example prompts yet')}</div>
					{/each}
					{#if (selectedCourse.prompt_suggestions ?? []).length > 0}
						<div class="flex justify-end">
							<button
								class="px-2.5 py-1 text-sm rounded-lg bg-black text-white dark:bg-white dark:text-black transition disabled:opacity-60"
								on:click={savePromptsHandler}
								disabled={savingPrompts}
							>
								{$i18n.t('Save prompts')}
							</button>
						</div>
					{/if}
				</div>

				<div class="flex items-center justify-between">
					<div class="text-sm font-medium">{$i18n.t('Materials')}</div>
					<button
						class="px-2.5 py-1 text-sm rounded-lg bg-base-100 dark:bg-base-850 hover:bg-base-200 dark:hover:bg-base-800 transition flex items-center gap-1.5"
						on:click={() => fileInputElement?.click()}
						disabled={uploading}
					>
						{#if uploading}<Spinner className="size-3.5" />{/if}
						{$i18n.t('Upload material')}
					</button>
					<input
						bind:this={fileInputElement}
						type="file"
						class="hidden"
						on:change={uploadHandler}
					/>
				</div>

				<div class="flex flex-col gap-1 overflow-y-auto">
					{#each selectedCourse.files ?? [] as file (file.id)}
						<div
							class="flex items-center justify-between px-3 py-2 rounded-lg bg-base-50 dark:bg-base-900"
						>
							<div class="text-sm truncate">
								{file?.meta?.name ?? file?.filename ?? file.id}
							</div>
							<button
								class="text-xs text-red-500 hover:underline"
								on:click={() => removeFileHandler(file.id)}>{$i18n.t('Remove')}</button
							>
						</div>
					{:else}
						<div class="text-sm text-base-500 px-3 py-2">
							{$i18n.t('No materials uploaded yet')}
						</div>
					{/each}
				</div>
			{:else}
				<div class="text-sm text-base-500 flex items-center justify-center h-full">
					{$i18n.t('Select a course to manage its materials')}
				</div>
			{/if}
		</div>
	</div>
{:else}
	<div class="flex h-full items-center justify-center">
		<Spinner />
	</div>
{/if}
