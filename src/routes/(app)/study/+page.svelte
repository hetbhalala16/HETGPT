<script lang="ts">
	import { getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { WEBUI_NAME } from '$lib/stores';
	import PageTitle from '$lib/components/common/PageTitle.svelte';
	import StudyMode from '$lib/components/study/StudyMode.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');
</script>

<PageTitle title={`${$i18n.t('HETGPT Study Mode')} | ${$WEBUI_NAME}`} />

<div class="h-screen w-full overflow-y-auto">
	<StudyMode />
</div>
