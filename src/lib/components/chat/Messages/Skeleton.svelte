<script lang="ts">
	export let size = 'md';
</script>

<span
	class="inline-flex items-center gap-1 {size === 'md'
		? 'my-2'
		: size === 'xs'
			? 'my-0.5'
			: 'my-1'} mx-1"
	aria-label="HETGPT thinking"
>
	<span
		class="hetgpt-dot hetgpt-dot-1 rounded-full bg-indigo-500 {size === 'md'
			? 'size-2'
			: size === 'xs'
				? 'size-1'
				: 'size-1.5'}"
	></span>
	<span
		class="hetgpt-dot hetgpt-dot-2 rounded-full bg-sky-400 {size === 'md'
			? 'size-2'
			: size === 'xs'
				? 'size-1'
				: 'size-1.5'}"
	></span>
	<span
		class="hetgpt-dot hetgpt-dot-3 rounded-full bg-cyan-400 {size === 'md'
			? 'size-2'
			: size === 'xs'
				? 'size-1'
				: 'size-1.5'}"
	></span>
</span>

<style>
	.hetgpt-dot {
		animation: hetgptBounce 1.2s ease-in-out infinite;
	}
	.hetgpt-dot-2 {
		animation-delay: 0.18s;
	}
	.hetgpt-dot-3 {
		animation-delay: 0.36s;
	}

	@keyframes hetgptBounce {
		0%,
		80%,
		100% {
			transform: scale(0.7);
			opacity: 0.45;
		}
		40% {
			transform: scale(1.15);
			opacity: 1;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.hetgpt-dot {
			animation: none;
			opacity: 0.8;
		}
	}
</style>
