<script lang="ts">
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { WEBUI_NAME } from '$lib/stores';
	import PageTitle from '$lib/components/common/PageTitle.svelte';
	import HetgptUsageDashboard from '$lib/components/usage/HetgptUsageDashboard.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');
</script>

<PageTitle title={`${$i18n.t('AI Usage Dashboard')} | ${$WEBUI_NAME}`} />

<div class="h-screen w-full overflow-y-auto">
	<HetgptUsageDashboard />
</div>
