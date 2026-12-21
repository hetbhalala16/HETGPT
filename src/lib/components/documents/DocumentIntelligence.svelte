<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { goto } from '$app/navigation';
	import { toast } from 'svelte-sonner';
	import { getAccessToken } from '$lib/stores/session';
	import { models } from '$lib/stores';
	import { uploadFile } from '$lib/apis/files';
	import {
		analyzeHetgptDocument,
		listHetgptDocuments,
		type HetgptDocumentItem
	} from '$lib/apis/hetgpt';
	import { copyToClipboard } from '$lib/utils';
	import Markdown from '$lib/components/chat/Messages/Markdown.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	let documents: HetgptDocumentItem[] = [];
	let loadingDocs = true;
	let uploading = false;
	let analyzing = false;

	let selectedFileId = '';
	let task: 'summary' | 'key_points' | 'study_notes' | 'terminology' | 'qa' = 'summary';
	let language: 'en' | 'gu' | 'hi' = 'en';
	let question = '';
	let selectedModelId = '';

	let fileInputEl: HTMLInputElement;
	let resultText = '';
	let usedFilename = '';
	let usedModel = '';
	let sources: Array<{ section: string; excerpt: string }> = [];
	let truncated = false;

	$: if (!selectedModelId && ($models ?? []).length > 0) {
		selectedModelId = ($models ?? []).find((m) => !m?.info?.meta?.hidden)?.id || '';
	}

	const loadDocuments = async (preferId?: string) => {
		loadingDocs = true;
		try {
			const res = await listHetgptDocuments(getAccessToken());
			documents = res.items ?? [];
			if (preferId && documents.some((d) => d.id === preferId)) {
				selectedFileId = preferId;
			} else if (!selectedFileId && documents.length > 0) {
				selectedFileId = documents[0].id;
			}
		} catch (err) {
			toast.error(`${err}`);
		} finally {
			loadingDocs = false;
		}
	};

	onMount(() => {
		void loadDocuments();
	});

	const handleUploadChange = async (e: Event) => {
		const target = e.currentTarget as HTMLInputElement;
		const file = target.files?.[0];
		if (!file) return;

		uploading = true;
		try {
			const uploaded = await uploadFile(
				getAccessToken(),
				file,
				{ source: 'hetgpt-documents' },
				true,
				false
			);
			if (uploaded?.id) {
				toast.success($i18n.t('Document uploaded and indexed'));
				await loadDocuments(uploaded.id);
			}
		} catch (err) {
			toast.error(`${err}`);
		} finally {
			uploading = false;
			target.value = '';
		}
	};

	const ANALYSIS_TASKS: Array<{
		id: 'summary' | 'key_points' | 'study_notes' | 'terminology' | 'qa';
		label: string;
	}> = [
		{ id: 'summary', label: 'Summary' },
		{ id: 'key_points', label: 'Key Points' },
		{ id: 'study_notes', label: 'Study Notes' },
		{ id: 'terminology', label: 'Terminology' },
		{ id: 'qa', label: 'Ask Question' }
	];

	const runAnalysis = async () => {
		if (!selectedFileId) {
			toast.error($i18n.t('Select or upload a PDF, DOCX, or TXT document first.'));
			return;
		}
		if (task === 'qa' && !question.trim()) {
			toast.error($i18n.t('Enter a question about the selected document.'));
			return;
		}
		analyzing = true;
		try {
			const res = await analyzeHetgptDocument(getAccessToken(), {
				file_id: selectedFileId,
				task,
				question: task === 'qa' ? question.trim() : undefined,
				language,
				model_id: selectedModelId || undefined
			});
			resultText = res.result;
			usedFilename = res.filename;
			usedModel = res.model_id;
			sources = res.sources ?? [];
			truncated = Boolean(res.truncated);
		} catch (err) {
			toast.error(`${err}`);
		} finally {
			analyzing = false;
		}
	};

	const formatBytes = (bytes?: number | null) => {
		if (!bytes) return '';
		if (bytes < 1024) return `${bytes} B`;
		if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
		return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
	};
</script>

<div
	class="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6 text-base-900 dark:text-base-100"
>
	<div
		class="flex flex-wrap items-center justify-between gap-4 border-b border-base-200/80 pb-4 dark:border-base-800"
	>
		<div>
			<div class="flex items-center gap-2">
				<span class="hetgpt-pill rounded-full px-2.5 py-0.5 text-[0.6875rem] font-semibold"
					>HETGPT</span
				>
				<h1 class="text-xl font-semibold tracking-tight">{$i18n.t('AI Document Intelligence')}</h1>
			</div>
			<p class="mt-1 text-xs text-base-500 dark:text-base-400">
				{$i18n.t(
					'Analyze PDF, DOCX, and TXT files for summaries, key points, terminology, Q&A, and study notes.'
				)}
			</p>
		</div>

		<div class="flex flex-wrap items-center gap-2">
			<input
				bind:this={fileInputEl}
				type="file"
				accept=".pdf,.docx,.txt,.md,.csv,.json"
				class="hidden"
				on:change={handleUploadChange}
			/>
			<button
				type="button"
				disabled={uploading}
				class="rounded-xl bg-gradient-to-r from-indigo-600 to-cyan-500 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:opacity-95 disabled:opacity-50"
				on:click={() => fileInputEl?.click()}
			>
				{uploading ? $i18n.t('Uploading...') : `+ ${$i18n.t('Upload PDF / DOCX / TXT')}`}
			</button>
			<a
				href="/study"
				class="rounded-xl border border-base-200 px-3 py-1.5 text-xs hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
			>
				{$i18n.t('Study Mode')}
			</a>
			<a
				href="/"
				class="rounded-xl border border-base-200 px-3 py-1.5 text-xs hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
			>
				{$i18n.t('Back to Chat')}
			</a>
		</div>
	</div>

	<div class="grid gap-6 lg:grid-cols-12">
		<div class="flex flex-col gap-4 lg:col-span-4">
			<div class="hetgpt-surface rounded-2xl p-4">
				<div class="mb-2 flex items-center justify-between">
					<h2 class="text-xs font-semibold uppercase tracking-wide text-base-500">
						{$i18n.t('Your Documents')}
					</h2>
					<span class="text-xs text-base-400">{documents.length}</span>
				</div>

				{#if loadingDocs}
					<div class="flex h-24 items-center justify-center"><Spinner className="size-4" /></div>
				{:else if documents.length === 0}
					<div
						class="rounded-xl border border-dashed border-base-200 p-6 text-center text-xs text-base-500 dark:border-base-800"
					>
						{$i18n.t('No documents uploaded yet. Upload a PDF, DOCX, or TXT file above.')}
					</div>
				{:else}
					<div class="max-h-72 space-y-1.5 overflow-y-auto pr-1">
						{#each documents as doc (doc.id)}
							<button
								type="button"
								class="flex w-full items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left text-xs transition {selectedFileId ===
								doc.id
									? 'border-indigo-500 bg-indigo-500/10 font-medium text-indigo-700 dark:text-indigo-200'
									: 'border-base-200/70 hover:bg-base-100/60 dark:border-base-800 dark:hover:bg-base-800/40'}"
								on:click={() => {
									selectedFileId = doc.id;
								}}
							>
								<span class="truncate">{doc.filename}</span>
								<span
									class="shrink-0 rounded bg-base-200/70 px-1.5 py-0.5 text-[0.65rem] uppercase dark:bg-base-800"
								>
									{doc.extension.replace('.', '') || 'file'}
									{#if doc.size}
										· {formatBytes(doc.size)}{/if}
								</span>
							</button>
						{/each}
					</div>
				{/if}
			</div>

			<div class="hetgpt-surface flex flex-col gap-3 rounded-2xl p-4">
				<h2 class="text-sm font-semibold">{$i18n.t('Analysis Action')}</h2>

				<div class="grid grid-cols-2 gap-1.5">
					{#each ANALYSIS_TASKS as item}
						<button
							type="button"
							class="rounded-xl border px-2.5 py-2 text-left text-xs transition {task === item.id
								? 'border-indigo-500 bg-indigo-500/10 font-medium text-indigo-600 dark:text-indigo-300'
								: 'border-base-200 hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800'}"
							on:click={() => (task = item.id)}
						>
							{$i18n.t(item.label)}
						</button>
					{/each}
				</div>

				{#if task === 'qa'}
					<textarea
						rows="3"
						bind:value={question}
						placeholder={$i18n.t('Ask any specific question grounded in this document...')}
						class="w-full rounded-xl border border-base-200 bg-transparent p-2.5 text-xs outline-hidden focus:border-indigo-500 dark:border-base-800"
					></textarea>
				{/if}

				<div class="grid grid-cols-2 gap-2">
					<label class="flex flex-col gap-1 text-xs">
						<span class="text-base-500">{$i18n.t('Language')}</span>
						<select
							bind:value={language}
							class="rounded-xl border border-base-200 bg-transparent px-2.5 py-1.5 dark:border-base-800 dark:bg-base-900"
						>
							<option value="en">English</option>
							<option value="gu">ગુજરાતી (Gujarati)</option>
							<option value="hi">हिन्दी (Hindi)</option>
						</select>
					</label>

					<label class="flex flex-col gap-1 text-xs">
						<span class="text-base-500">{$i18n.t('Model')}</span>
						<select
							bind:value={selectedModelId}
							class="truncate rounded-xl border border-base-200 bg-transparent px-2.5 py-1.5 dark:border-base-800 dark:bg-base-900"
						>
							{#each ($models ?? []).filter((m) => !m?.info?.meta?.hidden) as m}
								<option value={m.id}>{m.name || m.id}</option>
							{/each}
						</select>
					</label>
				</div>

				<button
					type="button"
					disabled={analyzing || !selectedFileId}
					class="w-full rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-indigo-500 disabled:opacity-50"
					on:click={runAnalysis}
				>
					{analyzing ? $i18n.t('Analyzing document...') : $i18n.t('Analyze Document')}
				</button>

				{#if selectedFileId}
					<button
						type="button"
						class="w-full rounded-xl border border-indigo-500/30 bg-indigo-500/5 px-3 py-2 text-xs font-medium text-indigo-600 hover:bg-indigo-500/15 dark:text-indigo-300"
						on:click={() =>
							goto(`/study?fileId=${encodeURIComponent(selectedFileId)}&lang=${language}`)}
					>
						{$i18n.t('Open in Study Mode (Quizzes & Flashcards)')} →
					</button>
				{/if}
			</div>
		</div>

		<div class="lg:col-span-8 flex flex-col gap-4">
			<div class="hetgpt-surface min-h-80 rounded-2xl p-5">
				<div
					class="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-base-200/70 pb-3 dark:border-base-800"
				>
					<div>
						<h2 class="text-sm font-semibold">
							{usedFilename || $i18n.t('Intelligence Output')}
						</h2>
						{#if usedModel}
							<p class="text-[0.6875rem] text-base-500">{$i18n.t('Model')}: {usedModel}</p>
						{/if}
					</div>
					<div class="flex items-center gap-2">
						{#if truncated}
							<span
								class="rounded-full bg-amber-500/15 px-2.5 py-0.5 text-[0.6875rem] text-amber-600 dark:text-amber-300"
							>
								{$i18n.t('Long document excerpt analyzed')}
							</span>
						{/if}
						{#if resultText}
							<button
								type="button"
								class="rounded-lg border border-base-200 px-2.5 py-1 text-xs hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
								on:click={async () => {
									if (await copyToClipboard(resultText)) {
										toast.success($i18n.t('Copied to clipboard'));
									}
								}}
							>
								{$i18n.t('Copy')}
							</button>
						{/if}
					</div>
				</div>

				{#if analyzing}
					<div class="flex h-56 flex-col items-center justify-center gap-2 text-xs text-base-500">
						<Spinner className="size-5" />
						<span>{$i18n.t('Reading document and generating structured intelligence...')}</span>
					</div>
				{:else if resultText}
					<div class="prose prose-sm max-w-none dark:prose-invert">
						<Markdown id="hetgpt-doc-result" content={resultText} />
					</div>
				{:else}
					<div
						class="flex h-56 flex-col items-center justify-center text-center text-xs text-base-500"
					>
						<p>
							{$i18n.t(
								'Select a document, pick an action (Summary, Key Points, Study Notes, Terminology, or Q&A), and click Analyze.'
							)}
						</p>
					</div>
				{/if}
			</div>

			{#if sources.length > 0}
				<div class="hetgpt-surface rounded-2xl p-4">
					<h3 class="mb-2 text-xs font-semibold uppercase tracking-wide text-base-500">
						{$i18n.t('Source Excerpts Referenced')}
					</h3>
					<div class="space-y-2">
						{#each sources as src}
							<div
								class="rounded-xl border border-base-200/70 bg-base-50/40 p-3 text-xs dark:border-base-800 dark:bg-base-950/40"
							>
								<div class="mb-1 font-medium text-indigo-600 dark:text-indigo-300">
									{src.section}
								</div>
								<p class="whitespace-pre-wrap text-base-600 dark:text-base-300">{src.excerpt}</p>
							</div>
						{/each}
					</div>
				</div>
			{/if}
		</div>
	</div>
</div>
