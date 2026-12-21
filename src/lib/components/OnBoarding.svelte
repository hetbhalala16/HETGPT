<script lang="ts">
	import { getContext } from 'svelte';
	import { WEBUI_NAME } from '$lib/stores';
	import HetgptLogo from '$lib/components/common/HetgptLogo.svelte';

	const i18n: any = getContext('i18n');

	export let show = true;
	export let getStartedHandler = () => {};

	const highlights = [
		{
			title: 'Multi-Model Intelligence',
			description: 'Compare responses side by side across local and cloud AI providers.'
		},
		{
			title: 'HETGPT Study Mode',
			description: 'Generate quizzes, flashcards, and explanations in Gujarati, Hindi, and English.'
		},
		{
			title: 'Document Intelligence',
			description:
				'Summarize PDF, DOCX, and TXT files, extract key notes, and ask targeted questions.'
		},
		{
			title: 'Private & Transparent',
			description:
				'Full control over your memory, voice permissions, and real provider usage metrics.'
		}
	];
</script>

{#if show}
	<div
		class="relative flex h-screen max-h-[100dvh] w-full flex-col justify-between overflow-y-auto bg-[#0b1020] text-slate-100"
	>
		<!-- Subtle electric indigo & cyan aura -->
		<div
			aria-hidden="true"
			class="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_15%_20%,rgba(99,102,241,0.22),transparent_42%),radial-gradient(circle_at_85%_75%,rgba(34,211,238,0.16),transparent_45%)]"
		></div>

		<header class="relative z-10 flex items-center justify-between px-6 pt-6 sm:px-10 sm:pt-8">
			<HetgptLogo sizeClass="size-8" showWordmark showTagline />
			<span
				class="rounded-full border border-indigo-400/25 bg-indigo-500/10 px-3 py-1 text-[0.6875rem] font-medium text-cyan-300"
			>
				{$i18n.t('Powered by HETGPT')}
			</span>
		</header>

		<main
			class="relative z-10 mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center px-6 py-8 sm:px-10"
		>
			<div class="max-w-2xl">
				<div
					class="mb-3 inline-flex items-center gap-2 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-xs text-cyan-200"
				>
					<span class="size-1.5 rounded-full bg-cyan-400"></span>
					<span>{$WEBUI_NAME} · {$i18n.t('Your AI. Your Intelligence.')}</span>
				</div>

				<h1 class="text-3xl font-semibold tracking-tight text-white sm:text-5xl">
					{$i18n.t('Your personal AI workspace,')}
					<span class="hetgpt-gradient-text">{$i18n.t('reimagined.')}</span>
				</h1>

				<p class="mt-4 max-w-xl text-sm leading-relaxed text-slate-300 sm:text-base">
					{$i18n.t(
						'Chat across multiple models, study smarter with interactive quizzes and flashcards, analyze documents, and collaborate naturally in Gujarati, Hindi, and English.'
					)}
				</p>

				<div class="mt-7 flex flex-wrap items-center gap-4">
					<button
						type="button"
						aria-label={$i18n.t('Get started')}
						class="hetgpt-accent-btn inline-flex h-11 items-center gap-2.5 rounded-xl px-6 text-sm font-medium shadow-lg"
						on:click={() => {
							getStartedHandler();
						}}
					>
						<span>{$i18n.t('Get started')}</span>
						<svg
							class="size-4"
							fill="none"
							viewBox="0 0 24 24"
							stroke="currentColor"
							stroke-width="2"
							aria-hidden="true"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								d="M13.5 4.5L21 12m0 0l-7.5 7.5M21 12H3"
							/>
						</svg>
					</button>
				</div>
			</div>

			<div class="mt-10 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
				{#each highlights as item}
					<div class="rounded-2xl border border-white/10 bg-white/[0.03] p-4 backdrop-blur-sm">
						<div class="text-sm font-medium text-white">{$i18n.t(item.title)}</div>
						<p class="mt-1 text-xs leading-relaxed text-slate-400">
							{$i18n.t(item.description)}
						</p>
					</div>
				{/each}
			</div>
		</main>

		<footer
			class="relative z-10 flex flex-wrap items-center justify-between gap-2 px-6 pb-6 text-[0.6875rem] text-slate-400 sm:px-10"
		>
			<span>{$i18n.t('Powered by HETGPT')} — {$i18n.t('Your AI. Your Intelligence.')}</span>
			<span>{$WEBUI_NAME}</span>
		</footer>
	</div>
{/if}
