<script lang="ts">
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';
	import Modal from '$lib/components/common/Modal.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import Markdown from '$lib/components/chat/Messages/Markdown.svelte';
	import { analyzeHetgptConversation } from '$lib/apis/hetgpt';
	import { getAccessToken } from '$lib/stores/session';
	import { models } from '$lib/stores';
	import { copyToClipboard } from '$lib/utils';

	const i18n = getContext<Writable<i18nType>>('i18n');

	export let show = false;
	export let chatId = '';
	export let selectedModels: string[] = [];
	export let onExportMarkdown: (() => void) | null = null;

	let mode: 'summary' | 'action_items' = 'summary';
	let language: 'auto' | 'en' | 'gu' | 'hi' = 'auto';
	let selectedModelId = '';
	let loading = false;
	let result = '';
	let usedModel = '';
	let errorMsg = '';

	$: if (show && !selectedModelId) {
		selectedModelId =
			selectedModels?.[0] || ($models ?? []).find((m) => !m?.info?.meta?.hidden)?.id || '';
	}

	const runAnalysis = async (nextMode: 'summary' | 'action_items') => {
		mode = nextMode;
		if (!chatId || chatId.startsWith('local')) {
			errorMsg = $i18n.t(
				'Save the conversation first before running AI Conversation Intelligence.'
			);
			result = '';
			return;
		}
		loading = true;
		errorMsg = '';
		try {
			const res = await analyzeHetgptConversation(getAccessToken(), {
				chat_id: chatId,
				mode,
				language,
				model_id: selectedModelId || undefined
			});
			result = res.result;
			usedModel = res.model_id;
		} catch (err) {
			errorMsg = `${err}`;
			toast.error(errorMsg);
		} finally {
			loading = false;
		}
	};
</script>

<Modal bind:show size="lg">
	<div class="flex flex-col gap-4 p-5 text-base-900 dark:text-base-100">
		<div class="flex items-start justify-between gap-3">
			<div>
				<h2 class="text-base font-semibold">{$i18n.t('Conversation Intelligence')}</h2>
				<p class="mt-0.5 text-xs text-base-500 dark:text-base-400">
					{$i18n.t('Summarize long threads, extract actionable tasks, or export clean Markdown.')}
				</p>
			</div>
			<button
				type="button"
				class="rounded-lg px-2 py-1 text-xs text-base-500 hover:bg-base-100 dark:hover:bg-base-800"
				on:click={() => (show = false)}
			>
				{$i18n.t('Close')}
			</button>
		</div>

		<div class="flex flex-wrap items-center gap-2">
			<div class="flex rounded-xl border border-base-200 p-0.5 dark:border-base-800">
				<button
					type="button"
					class="rounded-lg px-3 py-1.5 text-xs font-medium transition {mode === 'summary'
						? 'bg-indigo-600 text-white'
						: 'text-base-600 hover:text-base-900 dark:text-base-300 dark:hover:text-base-0'}"
					on:click={() => runAnalysis('summary')}
				>
					{$i18n.t('Summarize Conversation')}
				</button>
				<button
					type="button"
					class="rounded-lg px-3 py-1.5 text-xs font-medium transition {mode === 'action_items'
						? 'bg-indigo-600 text-white'
						: 'text-base-600 hover:text-base-900 dark:text-base-300 dark:hover:text-base-0'}"
					on:click={() => runAnalysis('action_items')}
				>
					{$i18n.t('Extract Action Items')}
				</button>
			</div>

			<select
				bind:value={language}
				aria-label={$i18n.t('Output Language')}
				class="rounded-lg border border-base-200 bg-transparent px-2.5 py-1.5 text-xs dark:border-base-800 dark:bg-base-900"
			>
				<option value="auto">{$i18n.t('Auto-detect language')}</option>
				<option value="en">English</option>
				<option value="gu">ગુજરાતી (Gujarati)</option>
				<option value="hi">हिन्दी (Hindi)</option>
			</select>

			{#if ($models ?? []).length > 0}
				<select
					bind:value={selectedModelId}
					aria-label={$i18n.t('Model')}
					class="max-w-52 truncate rounded-lg border border-base-200 bg-transparent px-2.5 py-1.5 text-xs dark:border-base-800 dark:bg-base-900"
				>
					{#each ($models ?? []).filter((m) => !m?.info?.meta?.hidden) as m}
						<option value={m.id}>{m.name || m.id}</option>
					{/each}
				</select>
			{/if}

			<button
				type="button"
				disabled={loading}
				class="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
				on:click={() => runAnalysis(mode)}
			>
				{loading ? $i18n.t('Analyzing...') : $i18n.t('Generate')}
			</button>
		</div>

		<div
			class="min-h-48 max-h-[55vh] overflow-y-auto rounded-2xl border border-base-200/80 bg-base-50/50 p-4 dark:border-base-800 dark:bg-base-950/40"
		>
			{#if loading}
				<div class="flex h-40 flex-col items-center justify-center gap-2 text-xs text-base-500">
					<Spinner className="size-5" />
					<span>{$i18n.t('Analyzing conversation with AI...')}</span>
				</div>
			{:else if errorMsg}
				<div
					class="rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-xs text-red-600 dark:text-red-400"
				>
					{errorMsg}
				</div>
			{:else if result}
				<div class="prose prose-sm max-w-none dark:prose-invert">
					<Markdown id="hetgpt-conversation-insights" content={result} />
				</div>
			{:else}
				<div
					class="flex h-36 flex-col items-center justify-center gap-2 text-center text-xs text-base-500"
				>
					<p>
						{$i18n.t(
							'Choose "Summarize Conversation" or "Extract Action Items" and click Generate.'
						)}
					</p>
				</div>
			{/if}
		</div>

		<div class="flex flex-wrap items-center justify-between gap-2 text-xs">
			<div class="text-base-500 dark:text-base-400">
				{#if usedModel}
					{$i18n.t('Model')}:
					<span class="font-medium text-base-700 dark:text-base-200">{usedModel}</span>
				{:else}
					<span>{$i18n.t('Powered by HETGPT')}</span>
				{/if}
			</div>
			<div class="flex items-center gap-2">
				{#if result}
					<button
						type="button"
						class="rounded-lg border border-base-200 px-3 py-1.5 text-xs hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
						on:click={async () => {
							if (await copyToClipboard(result)) {
								toast.success($i18n.t('Copied to clipboard'));
							}
						}}
					>
						{$i18n.t('Copy')}
					</button>
				{/if}
				{#if onExportMarkdown}
					<button
						type="button"
						class="rounded-lg border border-indigo-500/30 bg-indigo-500/10 px-3 py-1.5 text-xs font-medium text-indigo-600 hover:bg-indigo-500/20 dark:text-indigo-300"
						on:click={() => onExportMarkdown?.()}
					>
						{$i18n.t('Markdown (.md)')}
					</button>
				{/if}
			</div>
		</div>
	</div>
</Modal>
