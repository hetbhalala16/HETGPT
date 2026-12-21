<script lang="ts">
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';
	import Modal from '$lib/components/common/Modal.svelte';
	import Switch from '$lib/components/common/Switch.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import {
		addNewMemory,
		deleteMemoryById,
		getMemories,
		updateMemoryById
	} from '$lib/apis/memories';
	import { updateUserSettings } from '$lib/apis/users';
	import { config, privateConversation, settings } from '$lib/stores';
	import { getAccessToken } from '$lib/stores/session';

	const i18n = getContext<Writable<i18nType>>('i18n');

	export let show = false;

	type MemoryItem = {
		id: string;
		content: string;
		updated_at?: number;
		type?: string;
	};

	let memories: MemoryItem[] = [];
	let loading = false;
	let searchQuery = '';
	let newMemoryText = '';
	let editingId: string | null = null;
	let editingText = '';

	$: memoryEnabled = $settings?.memory ?? false;
	$: memoryPaused = $settings?.memoryPaused ?? false;
	$: filteredMemories = memories.filter((m) =>
		m.content.toLowerCase().includes(searchQuery.trim().toLowerCase())
	);

	const loadMemories = async () => {
		loading = true;
		try {
			const res = await getMemories(getAccessToken());
			memories = Array.isArray(res) ? res : [];
		} catch (err) {
			toast.error(`${err}`);
		} finally {
			loading = false;
		}
	};

	$: if (show) {
		void loadMemories();
	}

	const persistSetting = async (patch: Record<string, unknown>) => {
		const updated = { ...$settings, ...patch };
		settings.set(updated);
		await updateUserSettings(getAccessToken(), { ui: updated }).catch((err) => {
			toast.error(`${err}`);
		});
	};

	const handleAdd = async () => {
		const text = newMemoryText.trim();
		if (!text) return;
		try {
			await addNewMemory(getAccessToken(), text);
			newMemoryText = '';
			toast.success($i18n.t('Memory saved'));
			await loadMemories();
		} catch (err) {
			toast.error(`${err}`);
		}
	};

	const handleSaveEdit = async (id: string) => {
		const text = editingText.trim();
		if (!text) return;
		try {
			await updateMemoryById(getAccessToken(), id, text);
			editingId = null;
			editingText = '';
			toast.success($i18n.t('Memory updated'));
			await loadMemories();
		} catch (err) {
			toast.error(`${err}`);
		}
	};

	const handleDelete = async (id: string) => {
		try {
			await deleteMemoryById(getAccessToken(), id);
			memories = memories.filter((m) => m.id !== id);
			toast.success($i18n.t('Memory deleted'));
		} catch (err) {
			toast.error(`${err}`);
		}
	};
</script>

<Modal bind:show size="lg">
	<div class="flex flex-col gap-4 p-5 text-base-900 dark:text-base-100">
		<div class="flex items-start justify-between gap-3">
			<div>
				<h2 class="text-base font-semibold">{$i18n.t('HETGPT Smart Memory')}</h2>
				<p class="mt-0.5 text-xs text-base-500 dark:text-base-400">
					{$i18n.t('Review, edit, pause, or delete what HETGPT remembers across conversations.')}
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

		<div class="grid gap-2 sm:grid-cols-2">
			<div
				class="flex items-center justify-between gap-3 rounded-xl border border-base-200 p-3 dark:border-base-800"
			>
				<div>
					<div class="text-xs font-medium">{$i18n.t('Pause Memory')}</div>
					<div class="text-[0.6875rem] text-base-500 dark:text-base-400">
						{$i18n.t('Keep existing memories without reading or updating them in chats.')}
					</div>
				</div>
				<Switch
					state={memoryPaused}
					on:change={(e) => persistSetting({ memoryPaused: e.detail })}
				/>
			</div>

			<div
				class="flex items-center justify-between gap-3 rounded-xl border border-base-200 p-3 dark:border-base-800"
			>
				<div>
					<div class="text-xs font-medium">{$i18n.t('Private Conversation Mode')}</div>
					<div class="text-[0.6875rem] text-base-500 dark:text-base-400">
						{$i18n.t('Disable memory recall and learning for current chat turns.')}
					</div>
				</div>
				<Switch state={$privateConversation} on:change={(e) => privateConversation.set(e.detail)} />
			</div>
		</div>

		<div
			class="rounded-xl border border-indigo-500/20 bg-indigo-500/5 px-3 py-2 text-[0.75rem] text-base-600 dark:text-base-300"
		>
			{#if $privateConversation}
				{$i18n.t(
					'Private Conversation Mode is ON — memories will not be read or saved for this conversation.'
				)}
			{:else if memoryPaused}
				{$i18n.t('Smart Memory is PAUSED — saved items stay intact but are hidden from models.')}
			{:else if memoryEnabled || ($config?.features?.enable_memories ?? false)}
				{$i18n.t(
					'Privacy notice: Only your saved personal memories below are shared with selected models when Memory is active.'
				)}
			{:else}
				{$i18n.t('Memory personalization is currently turned off in Settings.')}
			{/if}
		</div>

		<div class="flex gap-2">
			<input
				type="text"
				bind:value={newMemoryText}
				placeholder={$i18n.t(
					'Add a preference (e.g., "Explain concepts step by step in Gujarati")'
				)}
				class="flex-1 rounded-xl border border-base-200 bg-transparent px-3 py-2 text-xs outline-hidden focus:border-indigo-500 dark:border-base-800"
				on:keydown={(e) => {
					if (e.key === 'Enter') handleAdd();
				}}
			/>
			<button
				type="button"
				class="rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-500"
				on:click={handleAdd}
			>
				{$i18n.t('Add Memory')}
			</button>
		</div>

		<div class="flex items-center justify-between gap-2">
			<input
				type="search"
				bind:value={searchQuery}
				placeholder={$i18n.t('Search Memories')}
				class="w-full rounded-xl border border-base-200 bg-transparent px-3 py-1.5 text-xs outline-hidden focus:border-indigo-500 dark:border-base-800"
			/>
			<span class="shrink-0 text-xs text-base-500">
				{filteredMemories.length}
				{$i18n.t('Saved')}
			</span>
		</div>

		<div class="max-h-72 overflow-y-auto space-y-2 pr-1">
			{#if loading}
				<div class="flex h-24 items-center justify-center">
					<Spinner className="size-4" />
				</div>
			{:else if filteredMemories.length === 0}
				<div
					class="rounded-xl border border-dashed border-base-200 p-6 text-center text-xs text-base-500 dark:border-base-800"
				>
					{$i18n.t('No memories saved yet.')}
				</div>
			{:else}
				{#each filteredMemories as mem (mem.id)}
					<div
						class="flex items-start justify-between gap-3 rounded-xl border border-base-200/80 bg-base-50/40 p-3 text-xs dark:border-base-800 dark:bg-base-950/40"
					>
						{#if editingId === mem.id}
							<div class="flex flex-1 flex-col gap-2">
								<textarea
									bind:value={editingText}
									rows="2"
									class="w-full rounded-lg border border-base-300 bg-transparent p-2 text-xs outline-hidden dark:border-base-700"
								></textarea>
								<div class="flex justify-end gap-2">
									<button
										type="button"
										class="rounded-lg px-2.5 py-1 text-xs text-base-500 hover:bg-base-100 dark:hover:bg-base-800"
										on:click={() => (editingId = null)}
									>
										{$i18n.t('Cancel')}
									</button>
									<button
										type="button"
										class="rounded-lg bg-indigo-600 px-2.5 py-1 text-xs text-white hover:bg-indigo-500"
										on:click={() => handleSaveEdit(mem.id)}
									>
										{$i18n.t('Save')}
									</button>
								</div>
							</div>
						{:else}
							<div class="flex-1 whitespace-pre-wrap leading-relaxed">{mem.content}</div>
							<div class="flex shrink-0 items-center gap-1.5">
								<button
									type="button"
									class="rounded-lg px-2 py-1 text-[0.6875rem] text-base-500 hover:bg-base-200/60 hover:text-base-900 dark:hover:bg-base-800 dark:hover:text-base-100"
									on:click={() => {
										editingId = mem.id;
										editingText = mem.content;
									}}
								>
									{$i18n.t('Edit')}
								</button>
								<button
									type="button"
									class="rounded-lg px-2 py-1 text-[0.6875rem] text-red-500 hover:bg-red-500/10"
									on:click={() => handleDelete(mem.id)}
								>
									{$i18n.t('Delete')}
								</button>
							</div>
						{/if}
					</div>
				{/each}
			{/if}
		</div>
	</div>
</Modal>
