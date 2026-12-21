<script lang="ts">
	export let label: string = '';
	export let size: 'sm' | 'md' | 'lg' = 'md';

	$: ringSize = size === 'sm' ? 'size-5' : size === 'lg' ? 'size-11' : 'size-7';
</script>

<div class="inline-flex flex-col items-center justify-center gap-2" role="status" aria-live="polite">
	<div class="relative flex items-center justify-center {ringSize}">
		<span
			class="hetgpt-loader-ring absolute inset-0 rounded-full border-2 border-indigo-500/25 border-t-indigo-500 border-r-cyan-400"
		></span>
		<span
			class="hetgpt-loader-core size-2 rounded-full bg-linear-to-tr from-indigo-500 to-cyan-400 shadow-[0_0_10px_rgba(34,211,238,0.55)]"
		></span>
	</div>
	{#if label}
		<span class="text-xs font-medium text-base-500 dark:text-base-400">{label}</span>
	{/if}
</div>

<style>
	.hetgpt-loader-ring {
		animation: hetgptSpin 0.9s cubic-bezier(0.55, 0.15, 0.45, 0.85) infinite;
	}

	.hetgpt-loader-core {
		animation: hetgptCorePulse 1.4s ease-in-out infinite;
	}

	@keyframes hetgptSpin {
		to {
			transform: rotate(360deg);
		}
	}

	@keyframes hetgptCorePulse {
		0%,
		100% {
			transform: scale(0.85);
			opacity: 0.75;
		}
		50% {
			transform: scale(1.15);
			opacity: 1;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.hetgpt-loader-ring,
		.hetgpt-loader-core {
			animation: none;
		}
	}
</style>
