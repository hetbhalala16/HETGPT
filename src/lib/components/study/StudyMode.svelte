<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { page } from '$app/stores';
	import { toast } from 'svelte-sonner';
	import { getAccessToken } from '$lib/stores/session';
	import { models } from '$lib/stores';
	import {
		deleteHetgptStudySession,
		generateHetgptStudy,
		listHetgptDocuments,
		listHetgptStudySessions,
		updateHetgptStudyProgress,
		type HetgptDocumentItem,
		type HetgptStudySession,
		type HetgptStudyStats
	} from '$lib/apis/hetgpt';
	import Markdown from '$lib/components/chat/Messages/Markdown.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	type McqQuestion = {
		id: string;
		question: string;
		options?: string[];
		correct_index?: number;
		answer_index?: number;
		explanation?: string;
	};

	type StudyFlashcard = {
		id: string;
		front: string;
		back: string;
		hint?: string;
	};

	type PracticeExamItem = {
		id?: string;
		question?: string;
		prompt?: string;
		marks?: number;
		hint?: string;
		sample_answer?: string;
		answer_guide?: string;
	};

	type ExplainSection = {
		heading: string;
		summary: string;
		example?: string;
	};

	const STUDY_MODES: Array<{
		id: 'mcq' | 'flashcards' | 'explain' | 'practice' | 'notes';
		label: string;
	}> = [
		{ id: 'mcq', label: 'MCQ Quiz' },
		{ id: 'flashcards', label: 'Flashcards' },
		{ id: 'explain', label: 'Topic Explainer' },
		{ id: 'practice', label: 'Practice Exam' },
		{ id: 'notes', label: 'Study Notes' }
	];

	let mode: 'mcq' | 'flashcards' | 'explain' | 'practice' | 'notes' = 'mcq';
	let language: 'en' | 'gu' | 'hi' = 'en';
	let difficulty: 'beginner' | 'advanced' = 'beginner';
	let sourceType: 'topic' | 'file' = 'topic';
	let sourceId = '';
	let topic = '';
	let count = 5;
	let selectedModelId = '';

	let generating = false;
	let loadingList = true;
	let sessions: HetgptStudySession[] = [];
	let stats: HetgptStudyStats = {
		total_sessions: 0,
		completed_quizzes: 0,
		average_accuracy: null,
		mastered_cards: 0,
		revision_items: 0
	};
	let documents: HetgptDocumentItem[] = [];
	let activeSession: HetgptStudySession | null = null;

	// Interactive MCQ state
	let selectedAnswers: Record<string, number> = {};
	let quizSubmitted = false;

	// Interactive Flashcard state
	let cardIdx = 0;
	let cardFlipped = false;
	let revisionOnly = false;

	// Interactive Practice Exam revealed rubrics
	let revealedExamIds: Record<string, boolean> = {};

	$: if (!selectedModelId && ($models ?? []).length > 0) {
		selectedModelId = ($models ?? []).find((m) => !m?.info?.meta?.hidden)?.id || '';
	}

	const loadInitial = async () => {
		loadingList = true;
		try {
			const [sessRes, docsRes] = await Promise.all([
				listHetgptStudySessions(getAccessToken()),
				listHetgptDocuments(getAccessToken()).catch(() => ({ items: [], total: 0 }))
			]);
			sessions = sessRes.items ?? [];
			stats = sessRes.stats ?? stats;
			documents = docsRes.items ?? [];

			const urlFileId = $page.url.searchParams.get('fileId');
			const urlLang = $page.url.searchParams.get('lang');
			if (urlFileId && documents.some((d) => d.id === urlFileId)) {
				sourceType = 'file';
				sourceId = urlFileId;
			}
			if (urlLang === 'gu' || urlLang === 'hi' || urlLang === 'en') {
				language = urlLang;
			}
			if (!activeSession && sessions.length > 0 && !urlFileId) {
				openSession(sessions[0]);
			}
		} catch (err) {
			toast.error(`${err}`);
		} finally {
			loadingList = false;
		}
	};

	onMount(() => {
		void loadInitial();
	});

	const openSession = (session: HetgptStudySession) => {
		activeSession = session;
		selectedAnswers = { ...(session.progress?.selected_answers ?? {}) };
		quizSubmitted = Boolean(session.score !== null && session.score !== undefined);
		cardIdx = 0;
		cardFlipped = false;
		revisionOnly = false;
		revealedExamIds = {};
	};

	const handleGenerate = async () => {
		if (sourceType === 'topic' && !topic.trim()) {
			toast.error($i18n.t('Enter a study topic or switch to Document source.'));
			return;
		}
		if (sourceType === 'file' && !sourceId) {
			toast.error($i18n.t('Select an uploaded PDF, DOCX, or TXT document first.'));
			return;
		}
		generating = true;
		try {
			const created = await generateHetgptStudy(getAccessToken(), {
				mode,
				language,
				difficulty,
				source_type: sourceType,
				source_id: sourceType === 'file' ? sourceId : undefined,
				topic: sourceType === 'topic' ? topic.trim() : undefined,
				count,
				model_id: selectedModelId || undefined
			});
			openSession(created);
			await refreshSessionsOnly();
			toast.success($i18n.t('Study material ready'));
		} catch (err) {
			toast.error(`${err}`);
		} finally {
			generating = false;
		}
	};

	const refreshSessionsOnly = async () => {
		const sessRes = await listHetgptStudySessions(getAccessToken()).catch(() => null);
		if (sessRes) {
			sessions = sessRes.items ?? [];
			stats = sessRes.stats ?? stats;
		}
	};

	const submitQuiz = async () => {
		if (!activeSession) return;
		const questions = (activeSession.content?.questions as McqQuestion[] | undefined) ?? [];
		if (questions.length === 0) return;

		let correct = 0;
		const revisionIds: string[] = [];
		for (const q of questions) {
			const picked = selectedAnswers[q.id];
			const expected = q.correct_index ?? q.answer_index;
			if (picked === expected) {
				correct += 1;
			} else {
				revisionIds.push(q.id);
			}
		}
		quizSubmitted = true;
		try {
			const updated = await updateHetgptStudyProgress(getAccessToken(), activeSession.id, {
				score: correct,
				total_questions: questions.length,
				progress: {
					...(activeSession.progress ?? {}),
					selected_answers: selectedAnswers,
					revision_ids: revisionIds
				}
			});
			activeSession = updated;
			await refreshSessionsOnly();
			toast.success(
				$i18n.t('Quiz scored: {{score}}/{{total}}', {
					score: correct,
					total: questions.length
				})
			);
		} catch (err) {
			toast.error(`${err}`);
		}
	};

	const updateCardFlags = async (cardId: string, action: 'mastered' | 'revision') => {
		if (!activeSession) return;
		const prevProgress = activeSession.progress ?? {};
		const mastered = new Set<string>(prevProgress.mastered_ids ?? []);
		const revision = new Set<string>(prevProgress.revision_ids ?? []);

		if (action === 'mastered') {
			if (mastered.has(cardId)) mastered.delete(cardId);
			else {
				mastered.add(cardId);
				revision.delete(cardId);
			}
		} else {
			if (revision.has(cardId)) revision.delete(cardId);
			else {
				revision.add(cardId);
				mastered.delete(cardId);
			}
		}

		try {
			const updated = await updateHetgptStudyProgress(getAccessToken(), activeSession.id, {
				progress: {
					...prevProgress,
					mastered_ids: [...mastered],
					revision_ids: [...revision]
				}
			});
			activeSession = updated;
			await refreshSessionsOnly();
		} catch (err) {
			toast.error(`${err}`);
		}
	};

	const handleDeleteSession = async (sessionId: string) => {
		try {
			await deleteHetgptStudySession(getAccessToken(), sessionId);
			sessions = sessions.filter((s) => s.id !== sessionId);
			if (activeSession?.id === sessionId) {
				activeSession = sessions[0] ?? null;
			}
			await refreshSessionsOnly();
			toast.success($i18n.t('Study session deleted'));
		} catch (err) {
			toast.error(`${err}`);
		}
	};

	$: visibleCards = (() => {
		const cards = (activeSession?.content?.cards as StudyFlashcard[] | undefined) ?? [];
		if (!revisionOnly) return cards;
		const revIds = new Set<string>(
			(activeSession?.progress?.revision_ids as string[] | undefined) ?? []
		);
		return cards.filter((c) => revIds.has(c.id));
	})();

	$: if (cardIdx >= visibleCards.length && visibleCards.length > 0) {
		cardIdx = 0;
	}

	$: visibleQuestions = (() => {
		const qs = (activeSession?.content?.questions as McqQuestion[] | undefined) ?? [];
		if (!revisionOnly) return qs;
		const revIds = new Set<string>(
			(activeSession?.progress?.revision_ids as string[] | undefined) ?? []
		);
		return qs.filter((q) => revIds.has(q.id));
	})();

	$: revisionCount = ((activeSession?.progress?.revision_ids as string[] | undefined) ?? []).length;
	$: masteredIds = (activeSession?.progress?.mastered_ids as string[] | undefined) ?? [];
	$: revisionIdsList = (activeSession?.progress?.revision_ids as string[] | undefined) ?? [];
	$: examItemsList =
		((activeSession?.content?.items ?? activeSession?.content?.exam_questions) as
			| PracticeExamItem[]
			| undefined) ?? null;
	$: explainSectionsList =
		(activeSession?.content?.sections as ExplainSection[] | undefined) ?? null;
	$: explainTakeaways = (activeSession?.content?.key_takeaways as string[] | undefined) ?? [];
</script>

<div
	class="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6 text-base-900 dark:text-base-100"
>
	<div
		class="flex flex-wrap items-center justify-between gap-4 border-b border-base-200/80 pb-4 dark:border-base-800"
	>
		<div>
			<div class="flex items-center gap-2">
				<span class="hetgpt-pill rounded-full px-2.5 py-0.5 text-[0.6875rem] font-semibold">
					HETGPT
				</span>
				<h1 class="text-xl font-semibold tracking-tight">{$i18n.t('HETGPT Study Mode')}</h1>
			</div>
			<p class="mt-1 text-xs text-base-500 dark:text-base-400">
				{$i18n.t(
					'Interactive quizzes, flip flashcards, practice exams, and topic mastery in Gujarati, Hindi, and English.'
				)}
			</p>
		</div>

		<div class="flex items-center gap-2">
			<a
				href="/documents"
				class="rounded-xl border border-base-200 px-3 py-1.5 text-xs hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
			>
				{$i18n.t('Document Intelligence')}
			</a>
			<a
				href="/"
				class="rounded-xl border border-base-200 px-3 py-1.5 text-xs hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
			>
				{$i18n.t('Back to Chat')}
			</a>
		</div>
	</div>

	<div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
		<div class="hetgpt-surface rounded-2xl p-3.5">
			<div class="text-[0.6875rem] text-base-500">{$i18n.t('Study sessions')}</div>
			<div class="mt-1 text-xl font-semibold tabular-nums">{stats.total_sessions}</div>
		</div>
		<div class="hetgpt-surface rounded-2xl p-3.5">
			<div class="text-[0.6875rem] text-base-500">{$i18n.t('Completed quizzes')}</div>
			<div class="mt-1 text-xl font-semibold tabular-nums">{stats.completed_quizzes}</div>
		</div>
		<div class="hetgpt-surface rounded-2xl p-3.5">
			<div class="text-[0.6875rem] text-base-500">{$i18n.t('Average accuracy')}</div>
			<div class="mt-1 text-xl font-semibold tabular-nums text-indigo-600 dark:text-indigo-400">
				{stats.average_accuracy !== null ? `${stats.average_accuracy}%` : '—'}
			</div>
		</div>
		<div class="hetgpt-surface rounded-2xl p-3.5">
			<div class="text-[0.6875rem] text-base-500">{$i18n.t('Mastered cards')}</div>
			<div class="mt-1 text-xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
				{stats.mastered_cards}
			</div>
		</div>
		<div class="hetgpt-surface rounded-2xl p-3.5">
			<div class="text-[0.6875rem] text-base-500">{$i18n.t('Revision queue')}</div>
			<div class="mt-1 text-xl font-semibold tabular-nums text-amber-600 dark:text-amber-400">
				{stats.revision_items}
			</div>
		</div>
	</div>

	<div class="grid gap-6 lg:grid-cols-12">
		<div class="flex flex-col gap-4 lg:col-span-4">
			<div class="hetgpt-surface flex flex-col gap-3 rounded-2xl p-4">
				<h2 class="text-sm font-semibold">{$i18n.t('Create Study Material')}</h2>

				<div class="space-y-1.5">
					<span class="text-xs font-medium text-base-500">{$i18n.t('Study Mode')}</span>
					<div class="grid grid-cols-2 gap-1.5">
						{#each STUDY_MODES as item}
							<button
								type="button"
								class="rounded-xl border px-2.5 py-2 text-left text-xs transition {mode === item.id
									? 'border-indigo-500 bg-indigo-500/10 font-medium text-indigo-600 dark:text-indigo-300'
									: 'border-base-200 hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800'}"
								on:click={() => (mode = item.id)}
							>
								{$i18n.t(item.label)}
							</button>
						{/each}
					</div>
				</div>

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
						<span class="text-base-500">{$i18n.t('Level')}</span>
						<select
							bind:value={difficulty}
							class="rounded-xl border border-base-200 bg-transparent px-2.5 py-1.5 dark:border-base-800 dark:bg-base-900"
						>
							<option value="beginner">{$i18n.t('Beginner')}</option>
							<option value="advanced">{$i18n.t('Advanced')}</option>
						</select>
					</label>
				</div>

				<div class="flex gap-2">
					<button
						type="button"
						class="flex-1 rounded-xl border py-1.5 text-xs transition {sourceType === 'topic'
							? 'border-indigo-500 bg-indigo-500/10 font-medium text-indigo-600 dark:text-indigo-300'
							: 'border-base-200 dark:border-base-800'}"
						on:click={() => (sourceType = 'topic')}
					>
						{$i18n.t('By Topic')}
					</button>
					<button
						type="button"
						class="flex-1 rounded-xl border py-1.5 text-xs transition {sourceType === 'file'
							? 'border-indigo-500 bg-indigo-500/10 font-medium text-indigo-600 dark:text-indigo-300'
							: 'border-base-200 dark:border-base-800'}"
						on:click={() => (sourceType = 'file')}
					>
						{$i18n.t('From Document')}
					</button>
				</div>

				{#if sourceType === 'topic'}
					<input
						type="text"
						bind:value={topic}
						placeholder={$i18n.t('e.g., Photosynthesis, Quantum Mechanics, ભારતનું બંધારણ')}
						class="w-full rounded-xl border border-base-200 bg-transparent px-3 py-2 text-xs outline-hidden focus:border-indigo-500 dark:border-base-800"
					/>
				{:else}
					<select
						bind:value={sourceId}
						class="w-full rounded-xl border border-base-200 bg-transparent px-2.5 py-2 text-xs dark:border-base-800 dark:bg-base-900"
					>
						<option value="">{$i18n.t('Select uploaded PDF, DOCX, or TXT...')}</option>
						{#each documents as doc}
							<option value={doc.id}>{doc.filename}</option>
						{/each}
					</select>
				{/if}

				<div class="grid grid-cols-2 gap-2">
					{#if mode === 'mcq' || mode === 'flashcards'}
						<label class="flex flex-col gap-1 text-xs">
							<span class="text-base-500">{$i18n.t('Items')}</span>
							<input
								type="number"
								min="3"
								max="15"
								bind:value={count}
								class="rounded-xl border border-base-200 bg-transparent px-2.5 py-1.5 dark:border-base-800"
							/>
						</label>
					{/if}
					<label
						class="flex flex-col gap-1 text-xs {mode !== 'mcq' && mode !== 'flashcards'
							? 'col-span-2'
							: ''}"
					>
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
					disabled={generating}
					class="w-full rounded-xl bg-gradient-to-r from-indigo-600 to-cyan-500 px-4 py-2.5 text-xs font-semibold text-white transition hover:opacity-95 disabled:opacity-50"
					on:click={handleGenerate}
				>
					{generating ? $i18n.t('Generating study session...') : $i18n.t('Generate with HETGPT')}
				</button>
			</div>

			<div class="hetgpt-surface rounded-2xl p-4">
				<h2 class="mb-2 text-xs font-semibold uppercase tracking-wide text-base-500">
					{$i18n.t('Recent Study Sessions')}
				</h2>
				{#if loadingList}
					<div class="flex h-20 items-center justify-center"><Spinner className="size-4" /></div>
				{:else if sessions.length === 0}
					<p class="text-xs text-base-500">{$i18n.t('No study sessions saved yet.')}</p>
				{:else}
					<div class="max-h-72 space-y-1.5 overflow-y-auto pr-1">
						{#each sessions as s (s.id)}
							<div
								class="flex items-center justify-between gap-2 rounded-xl border px-2.5 py-2 text-xs transition {activeSession?.id ===
								s.id
									? 'border-indigo-500 bg-indigo-500/10'
									: 'border-base-200/70 hover:bg-base-100/60 dark:border-base-800 dark:hover:bg-base-800/40'}"
							>
								<button
									type="button"
									class="min-w-0 flex-1 text-left"
									on:click={() => openSession(s)}
								>
									<div class="truncate font-medium">{s.title}</div>
									<div class="mt-0.5 flex items-center gap-1.5 text-[0.65rem] text-base-500">
										<span>{s.mode.toUpperCase()}</span>
										<span>·</span>
										<span>{s.language.toUpperCase()}</span>
										{#if s.score !== null && s.score !== undefined && s.total_questions}
											<span>· {s.score}/{s.total_questions}</span>
										{/if}
									</div>
								</button>
								<button
									type="button"
									class="rounded px-1.5 py-0.5 text-[0.65rem] text-red-500 hover:bg-red-500/10"
									on:click={() => handleDeleteSession(s.id)}
								>
									{$i18n.t('Delete')}
								</button>
							</div>
						{/each}
					</div>
				{/if}
			</div>
		</div>

		<div class="lg:col-span-8">
			{#if !activeSession}
				<div
					class="hetgpt-surface flex h-full min-h-80 flex-col items-center justify-center rounded-2xl p-8 text-center"
				>
					<h3 class="text-base font-semibold">{$i18n.t('Ready to Learn Faster')}</h3>
					<p class="mt-2 max-w-md text-xs text-base-500 dark:text-base-400">
						{$i18n.t(
							'Enter a topic or pick an uploaded document to generate quizzes, flashcards, explanations, or exam practice in Gujarati, Hindi, or English.'
						)}
					</p>
				</div>
			{:else}
				<div class="hetgpt-surface flex flex-col gap-4 rounded-2xl p-5">
					<div
						class="flex flex-wrap items-center justify-between gap-3 border-b border-base-200/70 pb-3 dark:border-base-800"
					>
						<div>
							<h2 class="text-base font-semibold">{activeSession.title}</h2>
							<div class="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-base-500">
								<span
									class="rounded-md bg-indigo-500/10 px-2 py-0.5 text-indigo-600 dark:text-indigo-300"
								>
									{activeSession.mode.toUpperCase()}
								</span>
								<span>{activeSession.difficulty}</span>
								<span>·</span>
								<span>{activeSession.language.toUpperCase()}</span>
								{#if activeSession.model_id}
									<span>· {activeSession.model_id}</span>
								{/if}
							</div>
						</div>

						{#if activeSession.mode === 'mcq' || activeSession.mode === 'flashcards'}
							<button
								type="button"
								class="rounded-full border px-3 py-1 text-xs transition {revisionOnly
									? 'border-amber-500 bg-amber-500/10 font-medium text-amber-600 dark:text-amber-300'
									: 'border-base-200 text-base-600 hover:bg-base-100 dark:border-base-800 dark:text-base-300'}"
								on:click={() => (revisionOnly = !revisionOnly)}
							>
								{revisionOnly
									? `${$i18n.t('Revision Mode')}: ON`
									: `${$i18n.t('Revision Mode')} (${revisionCount})`}
							</button>
						{/if}
					</div>

					{#if activeSession.mode === 'mcq'}
						{@const questions = visibleQuestions}
						{#if questions.length === 0}
							<p class="py-8 text-center text-xs text-base-500">
								{revisionOnly
									? $i18n.t('No missed or flagged questions in Revision Mode.')
									: $i18n.t(
											'No quiz questions generated. Check raw model output below if available.'
										)}
							</p>
							{#if activeSession.content?.markdown || activeSession.content?.raw}
								<div class="prose prose-sm max-w-none dark:prose-invert">
									<Markdown
										id={`study-raw-${activeSession.id}`}
										content={String(
											activeSession.content.markdown || activeSession.content.raw || ''
										)}
									/>
								</div>
							{/if}
						{:else}
							{#if quizSubmitted && activeSession.score !== null && activeSession.score !== undefined}
								<div
									class="rounded-xl border border-indigo-500/30 bg-indigo-500/10 px-4 py-3 text-sm font-medium text-indigo-700 dark:text-indigo-200"
								>
									{$i18n.t('Score')}: {activeSession.score} / {activeSession.total_questions}
									({Math.round(
										((activeSession.score ?? 0) / (activeSession.total_questions || 1)) * 100
									)}%)
								</div>
							{/if}

							<div class="space-y-4">
								{#each questions as q, qIdx (q.id)}
									{@const expectedIdx = q.correct_index ?? q.answer_index}
									<div class="rounded-xl border border-base-200/80 p-4 dark:border-base-800">
										<div class="text-sm font-medium">
											{qIdx + 1}. {q.question}
										</div>
										<div class="mt-3 grid gap-2">
											{#each q.options ?? [] as opt, oIdx}
												{@const picked = selectedAnswers[q.id] === oIdx}
												{@const isRight = quizSubmitted && oIdx === expectedIdx}
												{@const isWrong = quizSubmitted && picked && oIdx !== expectedIdx}
												<button
													type="button"
													disabled={quizSubmitted}
													class="rounded-xl border px-3 py-2 text-left text-xs transition {isRight
														? 'border-emerald-500 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
														: isWrong
															? 'border-red-500 bg-red-500/10 text-red-700 dark:text-red-300'
															: picked
																? 'border-indigo-500 bg-indigo-500/10 font-medium text-indigo-700 dark:text-indigo-200'
																: 'border-base-200 hover:bg-base-100/70 dark:border-base-800 dark:hover:bg-base-800/50'}"
													on:click={() => {
														selectedAnswers = { ...selectedAnswers, [q.id]: oIdx };
													}}
												>
													{opt}
												</button>
											{/each}
										</div>
										{#if quizSubmitted && q.explanation}
											<p class="mt-2.5 text-xs text-base-600 dark:text-base-300">
												<strong>{$i18n.t('Explanation')}:</strong>
												{q.explanation}
											</p>
										{/if}
									</div>
								{/each}
							</div>

							<div class="flex items-center justify-end gap-2">
								{#if quizSubmitted}
									<button
										type="button"
										class="rounded-xl border border-base-200 px-4 py-2 text-xs hover:bg-base-100 dark:border-base-800"
										on:click={() => {
											selectedAnswers = {};
											quizSubmitted = false;
										}}
									>
										{$i18n.t('Retry Quiz')}
									</button>
								{:else}
									<button
										type="button"
										class="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-500"
										on:click={submitQuiz}
									>
										{$i18n.t('Submit & Score Quiz')}
									</button>
								{/if}
							</div>
						{/if}
					{:else if activeSession.mode === 'flashcards'}
						{#if visibleCards.length === 0}
							<p class="py-10 text-center text-xs text-base-500">
								{revisionOnly
									? $i18n.t('No cards flagged for revision.')
									: $i18n.t('No flashcards found in response.')}
							</p>
						{:else}
							{@const card = visibleCards[cardIdx]}
							{@const isMastered = masteredIds.includes(card.id)}
							{@const needsRev = revisionIdsList.includes(card.id)}
							<div class="flex flex-col items-center gap-4">
								<div class="text-xs text-base-500">
									{$i18n.t('Card')}
									{cardIdx + 1} / {visibleCards.length} · {$i18n.t('Click card to flip')}
								</div>

								<button
									type="button"
									class="hetgpt-flashcard-stage w-full max-w-xl cursor-pointer text-left"
									on:click={() => (cardFlipped = !cardFlipped)}
								>
									<div class="hetgpt-flashcard-inner {cardFlipped ? 'is-flipped' : ''}">
										<div
											class="hetgpt-flashcard-face hetgpt-surface flex flex-col justify-between rounded-2xl border-2 border-indigo-500/30 p-6"
										>
											<span
												class="text-[0.6875rem] font-semibold uppercase tracking-wider text-indigo-500"
											>
												{$i18n.t('Front · Question / Term')}
											</span>
											<div class="my-auto text-center text-base font-medium leading-relaxed">
												{card.front}
											</div>
											{#if card.hint}
												<span class="text-center text-xs text-base-500">
													{$i18n.t('Hint')}: {card.hint}
												</span>
											{/if}
										</div>

										<div
											class="hetgpt-flashcard-face hetgpt-flashcard-back hetgpt-surface flex flex-col justify-between rounded-2xl border-2 border-cyan-500/40 bg-cyan-500/5 p-6"
										>
											<span
												class="text-[0.6875rem] font-semibold uppercase tracking-wider text-cyan-600 dark:text-cyan-400"
											>
												{$i18n.t('Back · Answer')}
											</span>
											<div class="my-auto text-center text-sm leading-relaxed">
												{card.back}
											</div>
											<span class="text-center text-xs text-base-500"
												>{$i18n.t('Tap to flip back')}</span
											>
										</div>
									</div>
								</button>

								<div class="flex flex-wrap items-center justify-center gap-2">
									<button
										type="button"
										disabled={cardIdx === 0}
										class="rounded-xl border border-base-200 px-3 py-1.5 text-xs disabled:opacity-40 dark:border-base-800"
										on:click={() => {
											cardIdx = Math.max(0, cardIdx - 1);
											cardFlipped = false;
										}}
									>
										← {$i18n.t('Previous')}
									</button>

									<button
										type="button"
										class="rounded-xl border px-3 py-1.5 text-xs transition {isMastered
											? 'border-emerald-500 bg-emerald-500/15 font-medium text-emerald-700 dark:text-emerald-300'
											: 'border-base-200 hover:bg-base-100 dark:border-base-800'}"
										on:click={() => updateCardFlags(card.id, 'mastered')}
									>
										{isMastered ? `✓ ${$i18n.t('Mastered')}` : $i18n.t('Mark Mastered')}
									</button>

									<button
										type="button"
										class="rounded-xl border px-3 py-1.5 text-xs transition {needsRev
											? 'border-amber-500 bg-amber-500/15 font-medium text-amber-700 dark:text-amber-300'
											: 'border-base-200 hover:bg-base-100 dark:border-base-800'}"
										on:click={() => updateCardFlags(card.id, 'revision')}
									>
										{needsRev ? $i18n.t('In Revision Queue') : $i18n.t('Needs Revision')}
									</button>

									<button
										type="button"
										disabled={cardIdx >= visibleCards.length - 1}
										class="rounded-xl border border-base-200 px-3 py-1.5 text-xs disabled:opacity-40 dark:border-base-800"
										on:click={() => {
											cardIdx = Math.min(visibleCards.length - 1, cardIdx + 1);
											cardFlipped = false;
										}}
									>
										{$i18n.t('Next')} →
									</button>
								</div>
							</div>
						{/if}
					{:else if activeSession.mode === 'practice' && Array.isArray(examItemsList)}
						<div class="space-y-4">
							{#each examItemsList as eq, idx (eq.id || idx)}
								<div class="rounded-xl border border-base-200 p-4 dark:border-base-800">
									<div class="flex items-start justify-between gap-2">
										<div class="text-sm font-medium">{idx + 1}. {eq.question ?? eq.prompt}</div>
										{#if eq.marks}
											<span
												class="shrink-0 rounded-md bg-base-100 px-2 py-0.5 text-[0.6875rem] dark:bg-base-800"
											>
												{eq.marks}
												{$i18n.t('marks')}
											</span>
										{/if}
									</div>
									{#if eq.hint}
										<p class="mt-1.5 text-xs text-base-500">{$i18n.t('Hint')}: {eq.hint}</p>
									{/if}
									<button
										type="button"
										class="mt-2.5 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
										on:click={() => {
											const key = String(eq.id || idx);
											revealedExamIds = { ...revealedExamIds, [key]: !revealedExamIds[key] };
										}}
									>
										{revealedExamIds[String(eq.id || idx)]
											? $i18n.t('Hide Marking Guide')
											: $i18n.t('Show Model Answer & Rubric')}
									</button>
									{#if revealedExamIds[String(eq.id || idx)] && (eq.sample_answer ?? eq.answer_guide)}
										<div
											class="mt-2 rounded-lg bg-base-100/70 p-3 text-xs leading-relaxed dark:bg-base-850"
										>
											{eq.sample_answer ?? eq.answer_guide}
										</div>
									{/if}
								</div>
							{/each}
						</div>
					{:else if activeSession.mode === 'explain' && Array.isArray(explainSectionsList)}
						<div class="space-y-4">
							{#if activeSession.content?.overview}
								<div
									class="rounded-xl border border-indigo-500/20 bg-indigo-500/5 p-4 text-sm leading-relaxed"
								>
									{activeSession.content.overview}
								</div>
							{/if}
							{#each explainSectionsList as sec}
								<div class="rounded-xl border border-base-200 p-4 dark:border-base-800">
									<h3 class="text-sm font-semibold">{sec.heading}</h3>
									<p class="mt-1.5 text-xs leading-relaxed text-base-600 dark:text-base-300">
										{sec.summary}
									</p>
									{#if sec.example}
										<div class="mt-2 rounded-lg bg-base-100/60 p-2.5 text-xs dark:bg-base-850">
											<strong>{$i18n.t('Example')}:</strong>
											{sec.example}
										</div>
									{/if}
								</div>
							{/each}
							{#if explainTakeaways.length > 0}
								<div class="rounded-xl border border-cyan-500/20 bg-cyan-500/5 p-4">
									<h3
										class="mb-2 text-xs font-semibold uppercase tracking-wide text-cyan-700 dark:text-cyan-300"
									>
										{$i18n.t('Key Takeaways')}
									</h3>
									<ul class="list-disc space-y-1 pl-4 text-xs">
										{#each explainTakeaways as tk}
											<li>{tk}</li>
										{/each}
									</ul>
								</div>
							{/if}
						</div>
					{:else}
						<div class="prose prose-sm max-w-none dark:prose-invert">
							<Markdown
								id={`study-md-${activeSession.id}`}
								content={String(
									activeSession.content?.markdown || activeSession.content?.raw || ''
								)}
							/>
						</div>
					{/if}
				</div>
			{/if}
		</div>
	</div>
</div>
