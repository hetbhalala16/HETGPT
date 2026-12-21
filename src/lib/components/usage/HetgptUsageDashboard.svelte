<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';
	import { getAccessToken } from '$lib/stores/session';
	import { models } from '$lib/stores';
	import { getUserUsage, type UserUsageResponse } from '$lib/apis/users';
	import { listHetgptStudySessions, type HetgptStudyStats } from '$lib/apis/hetgpt';
	import UsageHeatmap from '$lib/components/chat/Settings/UsageHeatmap.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	let days = 30;
	let loading = true;
	let usage: UserUsageResponse | null = null;
	let studyStats: HetgptStudyStats | null = null;

	const modelDisplayName = (modelId: string) => {
		const found = ($models ?? []).find((m) => m.id === modelId);
		return found?.name || modelId;
	};

	const formatNum = (val?: number | null) => {
		return (val ?? 0).toLocaleString();
	};

	const formatCost = (cost: number | null | undefined, count: number | undefined) => {
		if (!count || cost === null || cost === undefined) {
			return null;
		}
		return `$${cost.toFixed(4)}`;
	};

	const loadData = async () => {
		loading = true;
		try {
			const [usageRes, studyRes] = await Promise.all([
				getUserUsage(getAccessToken(), { days }),
				listHetgptStudySessions(getAccessToken()).catch(() => null)
			]);
			usage = usageRes;
			studyStats = studyRes?.stats ?? null;
		} catch (err) {
			toast.error(`${err}`);
		} finally {
			loading = false;
		}
	};

	onMount(() => {
		void loadData();
	});

	$: labelFor = (entry: { date?: string; tokens?: number }) =>
		`${entry?.date ? `${entry.date}: ` : ''}${(entry?.tokens ?? 0).toLocaleString()} ${$i18n.t('tokens')}`;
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
				<h1 class="text-xl font-semibold tracking-tight">{$i18n.t('AI Usage Dashboard')}</h1>
			</div>
			<p class="mt-1 text-xs text-base-500 dark:text-base-400">
				{$i18n.t(
					'Measured token counts, model activity, and provider-reported API costs when available.'
				)}
			</p>
		</div>

		<div class="flex items-center gap-2">
			<select
				bind:value={days}
				aria-label={$i18n.t('Time range')}
				on:change={() => loadData()}
				class="rounded-xl border border-base-200 bg-transparent px-3 py-1.5 text-xs outline-hidden dark:border-base-800 dark:bg-base-900"
			>
				<option value={7}>{$i18n.t('Last 7 days')}</option>
				<option value={30}>{$i18n.t('Last 30 days')}</option>
				<option value={90}>{$i18n.t('Last 90 days')}</option>
				<option value={365}>{$i18n.t('Last 365 days')}</option>
			</select>
			<a
				href="/"
				class="rounded-xl border border-base-200 px-3 py-1.5 text-xs hover:bg-base-100 dark:border-base-800 dark:hover:bg-base-800"
			>
				{$i18n.t('Back to Chat')}
			</a>
		</div>
	</div>

	{#if loading}
		<div class="flex h-64 items-center justify-center">
			<Spinner className="size-6" />
		</div>
	{:else if !usage}
		<div
			class="rounded-2xl border border-dashed border-base-200 p-10 text-center text-sm text-base-500 dark:border-base-800"
		>
			{$i18n.t('No usage data found')}
		</div>
	{:else}
		<div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
			<div class="hetgpt-surface rounded-2xl p-4">
				<div class="text-xs text-base-500 dark:text-base-400">{$i18n.t('Lifetime tokens')}</div>
				<div class="mt-1 text-2xl font-semibold tabular-nums">
					{formatNum(usage.totals.lifetime_tokens)}
				</div>
				<div class="mt-1 text-[0.6875rem] text-base-500 dark:text-base-400">
					{$i18n.t('Peak daily')}: {formatNum(usage.totals.peak_daily_tokens)}
				</div>
			</div>

			<div class="hetgpt-surface rounded-2xl p-4">
				<div class="text-xs text-base-500 dark:text-base-400">{$i18n.t('Input tokens')}</div>
				<div class="mt-1 text-2xl font-semibold tabular-nums text-indigo-600 dark:text-indigo-400">
					{formatNum(usage.totals.input_tokens)}
				</div>
				<div class="mt-1 text-[0.6875rem] text-base-500 dark:text-base-400">
					{$i18n.t('User messages')}: {formatNum(usage.totals.user_messages)}
				</div>
			</div>

			<div class="hetgpt-surface rounded-2xl p-4">
				<div class="text-xs text-base-500 dark:text-base-400">{$i18n.t('Output tokens')}</div>
				<div class="mt-1 text-2xl font-semibold tabular-nums text-cyan-600 dark:text-cyan-400">
					{formatNum(usage.totals.output_tokens)}
				</div>
				<div class="mt-1 text-[0.6875rem] text-base-500 dark:text-base-400">
					{$i18n.t('Assistant messages')}: {formatNum(usage.totals.assistant_messages)}
				</div>
			</div>

			<div class="hetgpt-surface rounded-2xl p-4">
				<div class="text-xs text-base-500 dark:text-base-400">
					{$i18n.t('Provider-reported cost')}
				</div>
				{#if formatCost(usage.totals.reported_cost, usage.totals.messages_with_cost)}
					<div
						class="mt-1 text-2xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400"
					>
						{formatCost(usage.totals.reported_cost, usage.totals.messages_with_cost)}
					</div>
					<div class="mt-1 text-[0.6875rem] text-base-500 dark:text-base-400">
						{$i18n.t('Reported across {{count}} responses', {
							count: usage.totals.messages_with_cost
						})}
					</div>
				{:else}
					<div class="mt-1 text-base font-medium text-base-500 dark:text-base-400">
						{$i18n.t('Unavailable')}
					</div>
					<div class="mt-1 text-[0.6875rem] text-base-500 dark:text-base-400">
						{$i18n.t('Connected model provider did not return billing cost data.')}
					</div>
				{/if}
			</div>
		</div>

		<div class="grid gap-4 lg:grid-cols-3">
			<div class="hetgpt-surface rounded-2xl p-5 lg:col-span-2">
				<div class="mb-3 flex items-center justify-between">
					<h2 class="text-sm font-semibold">{$i18n.t('Token activity')}</h2>
					<span class="text-xs text-base-500 dark:text-base-400">
						{$i18n.t('Active days')}: {usage.totals.active_days} · {$i18n.t('Current streak')}: {usage
							.totals.current_streak}
					</span>
				</div>
				<UsageHeatmap days={usage.heatmap} minColumns={20} showMonths {labelFor} />
			</div>

			<div class="hetgpt-surface flex flex-col justify-between rounded-2xl p-5">
				<div>
					<h2 class="text-sm font-semibold">{$i18n.t('Summary')}</h2>
					<dl class="mt-3 space-y-2.5 text-xs">
						<div class="flex justify-between">
							<dt class="text-base-500">{$i18n.t('Models used')}</dt>
							<dd class="font-medium">{usage.totals.models_used}</dd>
						</div>
						<div class="flex justify-between">
							<dt class="text-base-500">{$i18n.t('Total chats')}</dt>
							<dd class="font-medium">{usage.totals.total_chats}</dd>
						</div>
						<div class="flex justify-between">
							<dt class="text-base-500">{$i18n.t('Average tokens per chat')}</dt>
							<dd class="font-medium">{formatNum(usage.insights.average_tokens_per_chat)}</dd>
						</div>
						<div class="flex justify-between">
							<dt class="text-base-500">{$i18n.t('Most used model')}</dt>
							<dd class="max-w-44 truncate font-medium">
								{usage.insights.most_used_model
									? modelDisplayName(usage.insights.most_used_model)
									: $i18n.t('Unavailable')}
							</dd>
						</div>
						{#if studyStats}
							<div
								class="flex justify-between border-t border-base-200/70 pt-2 dark:border-base-800"
							>
								<dt class="text-base-500">{$i18n.t('Study sessions')}</dt>
								<dd class="font-medium">{studyStats.total_sessions}</dd>
							</div>
						{/if}
					</dl>
				</div>
				<p class="mt-4 text-[0.6875rem] leading-relaxed text-base-500 dark:text-base-400">
					{$i18n.t(
						'HETGPT never fabricates pricing estimates. Billing figures appear only when your provider includes cost fields in API usage responses.'
					)}
				</p>
			</div>
		</div>

		<div class="hetgpt-surface rounded-2xl p-5">
			<h2 class="mb-3 text-sm font-semibold">{$i18n.t('Model usage statistics')}</h2>
			{#if usage.top_models.length === 0}
				<p class="text-xs text-base-500">{$i18n.t('No model usage recorded for this period.')}</p>
			{:else}
				<div class="overflow-x-auto">
					<table class="w-full text-left text-xs">
						<thead class="border-b border-base-200 text-base-500 dark:border-base-800">
							<tr>
								<th class="py-2 pr-4 font-medium">{$i18n.t('Model')}</th>
								<th class="py-2 px-3 font-medium">{$i18n.t('Messages')}</th>
								<th class="py-2 px-3 font-medium">{$i18n.t('Input tokens')}</th>
								<th class="py-2 px-3 font-medium">{$i18n.t('Output tokens')}</th>
								<th class="py-2 px-3 font-medium">{$i18n.t('Total tokens')}</th>
								<th class="py-2 pl-3 font-medium">{$i18n.t('Reported cost')}</th>
							</tr>
						</thead>
						<tbody class="divide-y divide-base-100 dark:divide-base-850">
							{#each usage.top_models as m}
								{@const costStr = formatCost(m.reported_cost, m.messages_with_cost)}
								<tr>
									<td class="py-2.5 pr-4 font-medium">{modelDisplayName(m.model_id)}</td>
									<td class="py-2.5 px-3 tabular-nums">{m.messages.toLocaleString()}</td>
									<td class="py-2.5 px-3 tabular-nums">{m.input_tokens.toLocaleString()}</td>
									<td class="py-2.5 px-3 tabular-nums">{m.output_tokens.toLocaleString()}</td>
									<td class="py-2.5 px-3 font-medium tabular-nums"
										>{m.total_tokens.toLocaleString()}</td
									>
									<td class="py-2.5 pl-3 tabular-nums">
										{#if costStr}
											<span class="text-emerald-600 dark:text-emerald-400">{costStr}</span>
										{:else}
											<span class="text-base-400">{$i18n.t('Not reported')}</span>
										{/if}
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			{/if}
		</div>
	{/if}
</div>
