<script lang="ts">
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';
	import Modal from '$lib/components/common/Modal.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import {
		createNewPrompt,
		getFavoritePrompts,
		getPrompts,
		toggleFavoritePrompt
	} from '$lib/apis/prompts';
	import { getAccessToken } from '$lib/stores/session';

	const i18n = getContext<Writable<i18nType>>('i18n');

	type PromptLibraryEntry = {
		id: string;
		name: string;
		command: string;
		content: string;
		tags?: string[];
		meta?: { category?: string };
		category?: string;
		isTemplate?: boolean;
		isFavorite?: boolean;
	};

	export let show = false;
	export let onInsertPrompt: (content: string) => void = () => {};

	const CATEGORIES = [
		'All',
		'Favorites',
		'Study',
		'Gujarati',
		'Writing',
		'Coding',
		'Analysis',
		'General'
	];

	const STARTER_TEMPLATES = [
		{
			id: 'tpl-study-notes',
			name: 'Structured Study Notes',
			command: 'study-notes',
			category: 'Study',
			tags: ['study', 'notes'],
			content:
				'Create clear, exam-ready study notes on the following topic with Key Definitions, Core Concepts, Real-world Examples, and 3 Self-check Questions:\n\n{{TOPIC}}'
		},
		{
			id: 'tpl-gujarati-explain',
			name: 'Gujarati Concept Explainer',
			command: 'gujarati-explain',
			category: 'Gujarati',
			tags: ['gujarati', 'learning'],
			content:
				'આ વિષય સરળ ગુજરાતી ભાષામાં ઉદાહરણો સાથે સમજાવો અને અંતે મુખ્ય મુદ્દાઓની યાદી આપો:\n\n{{TOPIC}}'
		},
		{
			id: 'tpl-code-review',
			name: 'Senior Code Review',
			command: 'code-review',
			category: 'Coding',
			tags: ['engineering', 'review'],
			content:
				'Review the following code for correctness, edge cases, security vulnerabilities, readability, and performance. Provide specific actionable fixes:\n\n```\n{{CODE}}\n```'
		},
		{
			id: 'tpl-exec-summary',
			name: 'Executive Brief & Action Plan',
			command: 'exec-brief',
			category: 'Writing',
			tags: ['summary', 'productivity'],
			content:
				'Distill the information below into: 1) A 3-sentence executive summary, 2) Key risks/trade-offs, and 3) A prioritized action checklist:\n\n{{INPUT}}'
		}
	];

	let prompts: PromptLibraryEntry[] = [];
	let favoriteIds: string[] = [];
	let loading = false;
	let search = '';
	let selectedCategory = 'All';

	const loadLibrary = async () => {
		loading = true;
		try {
			const [listRes, favRes] = await Promise.all([
				getPrompts(getAccessToken()).catch(() => []),
				getFavoritePrompts(getAccessToken()).catch(() => [])
			]);
			prompts = Array.isArray(listRes) ? listRes : [];
			favoriteIds = Array.isArray(favRes) ? favRes : [];
		} finally {
			loading = false;
		}
	};

	$: if (show) {
		void loadLibrary();
	}

	const getCategory = (p: PromptLibraryEntry): string => {
		return p?.meta?.category || p?.category || 'General';
	};

	$: normalizedUserPrompts = prompts.map((p) => ({
		...p,
		isTemplate: false,
		category: getCategory(p),
		isFavorite: favoriteIds.includes(p.id)
	}));

	$: normalizedTemplates = STARTER_TEMPLATES.map((t) => ({
		...t,
		isTemplate: true,
		isFavorite: false
	}));

	$: allEntries = [...normalizedUserPrompts, ...normalizedTemplates];

	$: filtered = allEntries
		.filter((item) => {
			if (selectedCategory === 'Favorites') return item.isFavorite;
			if (selectedCategory !== 'All' && item.category !== selectedCategory) return false;
			if (!search.trim()) return true;
			const q = search.trim().toLowerCase();
			return (
				(item.name || '').toLowerCase().includes(q) ||
				(item.command || '').toLowerCase().includes(q) ||
				(item.content || '').toLowerCase().includes(q) ||
				(item.tags || []).some((tag: string) => tag.toLowerCase().includes(q))
			);
		})
		.sort((a, b) => Number(b.isFavorite) - Number(a.isFavorite));

	const handleToggleFavorite = async (item: PromptLibraryEntry) => {
		if (item.isTemplate) return;
		try {
			const res = await toggleFavoritePrompt(getAccessToken(), item.id);
			favoriteIds = res.favorites ?? [];
		} catch (err) {
			toast.error(`${err}`);
		}
	};

	const handleSaveTemplate = async (tpl: PromptLibraryEntry) => {
		const suffix = Math.floor(Math.random() * 900 + 100);
		try {
			await createNewPrompt(getAccessToken(), {
				name: tpl.name,
				command: `${tpl.command}-${suffix}`,
				content: tpl.content,
				tags: tpl.tags,
				meta: { category: tpl.category }
			});
			toast.success($i18n.t('Saved to your Prompt Library'));
			await loadLibrary();
		} catch (err) {
			toast.error(`${err}`);
		}
	};
</script>

<Modal bind:show size="lg">
	<div class="flex flex-col gap-4 p-5 text-base-900 dark:text-base-100">
		<div class="flex items-start justify-between gap-3">
			<div>
				<h2 class="text-base font-semibold">{$i18n.t('Smart Prompt Library')}</h2>
				<p class="mt-0.5 text-xs text-base-500 dark:text-base-400">
					{$i18n.t('Search saved prompts, star favorites, filter by category, or reuse templates.')}
				</p>
			</div>
			<div class="flex items-center gap-2">
				<a
					href="/workspace/prompts"
					class="rounded-lg border border-base-200 px-2.5 py-1 text-xs hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
					on:click={() => (show = false)}
				>
					{$i18n.t('Manage All')}
				</a>
				<button
					type="button"
					class="rounded-lg px-2 py-1 text-xs text-base-500 hover:bg-base-100 dark:hover:bg-base-800"
					on:click={() => (show = false)}
				>
					{$i18n.t('Close')}
				</button>
			</div>
		</div>

		<input
			type="search"
			bind:value={search}
			placeholder={$i18n.t('Search prompts by title, /command, tag, or content...')}
			class="w-full rounded-xl border border-base-200 bg-transparent px-3 py-2 text-xs outline-hidden focus:border-indigo-500 dark:border-base-800"
		/>

		<div class="flex flex-wrap gap-1.5">
			{#each CATEGORIES as cat}
				<button
					type="button"
					class="rounded-full px-3 py-1 text-xs transition {selectedCategory === cat
						? 'bg-indigo-600 font-medium text-white'
						: 'border border-base-200 text-base-600 hover:bg-base-100 dark:border-base-800 dark:text-base-300 dark:hover:bg-base-800'}"
					on:click={() => (selectedCategory = cat)}
				>
					{$i18n.t(cat)}
				</button>
			{/each}
		</div>

		<div class="max-h-80 overflow-y-auto space-y-2 pr-1">
			{#if loading}
				<div class="flex h-32 items-center justify-center">
					<Spinner className="size-4" />
				</div>
			{:else if filtered.length === 0}
				<div
					class="rounded-xl border border-dashed border-base-200 p-8 text-center text-xs text-base-500 dark:border-base-800"
				>
					{$i18n.t('No prompts match your filter.')}
				</div>
			{:else}
				{#each filtered as item (item.id)}
					<div
						class="flex flex-col gap-2 rounded-xl border border-base-200/80 bg-base-50/50 p-3 dark:border-base-800 dark:bg-base-950/40"
					>
						<div class="flex items-start justify-between gap-2">
							<div class="min-w-0">
								<div class="flex items-center gap-2">
									<span class="truncate text-xs font-semibold">{item.name}</span>
									<span
										class="rounded-md bg-base-200/70 px-1.5 py-0.5 text-[0.65rem] dark:bg-base-800"
									>
										/{item.command}
									</span>
									<span
										class="rounded-md bg-indigo-500/10 px-1.5 py-0.5 text-[0.65rem] text-indigo-600 dark:text-indigo-300"
									>
										{item.category}
									</span>
									{#if item.isTemplate}
										<span
											class="rounded-md bg-cyan-500/10 px-1.5 py-0.5 text-[0.65rem] text-cyan-600 dark:text-cyan-300"
										>
											{$i18n.t('Template')}
										</span>
									{/if}
								</div>
							</div>

							<div class="flex shrink-0 items-center gap-1.5">
								{#if !item.isTemplate}
									<button
										type="button"
										aria-label={$i18n.t('Favorite')}
										class="rounded-lg px-2 py-1 text-xs transition {item.isFavorite
											? 'text-amber-500'
											: 'text-base-400 hover:text-amber-500'}"
										on:click={() => handleToggleFavorite(item)}
									>
										{item.isFavorite ? '★' : '☆'}
									</button>
								{:else}
									<button
										type="button"
										class="rounded-lg border border-base-200 px-2 py-1 text-[0.6875rem] hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
										on:click={() => handleSaveTemplate(item)}
									>
										{$i18n.t('Save Template')}
									</button>
								{/if}
								<button
									type="button"
									class="rounded-lg bg-indigo-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-indigo-500"
									on:click={() => {
										onInsertPrompt(item.content);
										show = false;
									}}
								>
									{$i18n.t('Use Prompt')}
								</button>
							</div>
						</div>
						<p
							class="line-clamp-2 whitespace-pre-wrap text-[0.75rem] text-base-600 dark:text-base-300"
						>
							{item.content}
						</p>
					</div>
				{/each}
			{/if}
		</div>
	</div>
</Modal>
