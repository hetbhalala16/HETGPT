<script lang="ts">
	export let sizeClass: string = 'size-7';
	export let showWordmark: boolean = false;
	export let showTagline: boolean = false;
	export let wordmarkClass: string = 'text-sm font-semibold tracking-tight';
	export let animated: boolean = false;

	const uid = Math.random().toString(36).slice(2, 8);
</script>

<div class="inline-flex items-center gap-2.5 select-none">
	<svg
		class="{sizeClass} shrink-0 {animated ? 'hetgpt-logo-float' : ''}"
		viewBox="0 0 512 512"
		fill="none"
		xmlns="http://www.w3.org/2000/svg"
		aria-hidden="true"
	>
		<defs>
			<linearGradient
				id="hetgpt-bg-{uid}"
				x1="48"
				y1="32"
				x2="464"
				y2="480"
				gradientUnits="userSpaceOnUse"
			>
				<stop offset="0%" stop-color="#0B1026" />
				<stop offset="55%" stop-color="#111834" />
				<stop offset="100%" stop-color="#081C2E" />
			</linearGradient>
			<linearGradient
				id="hetgpt-accent-{uid}"
				x1="96"
				y1="96"
				x2="416"
				y2="416"
				gradientUnits="userSpaceOnUse"
			>
				<stop offset="0%" stop-color="#6366F1" />
				<stop offset="50%" stop-color="#38BDF8" />
				<stop offset="100%" stop-color="#22D3EE" />
			</linearGradient>
			<linearGradient
				id="hetgpt-bridge-{uid}"
				x1="152"
				y1="256"
				x2="360"
				y2="256"
				gradientUnits="userSpaceOnUse"
			>
				<stop offset="0%" stop-color="#818CF8" />
				<stop offset="100%" stop-color="#22D3EE" />
			</linearGradient>
		</defs>
		<rect x="20" y="20" width="472" height="472" rx="116" fill="url(#hetgpt-bg-{uid})" />
		<rect
			x="20"
			y="20"
			width="472"
			height="472"
			rx="116"
			stroke="url(#hetgpt-accent-{uid})"
			stroke-width="14"
			stroke-opacity="0.78"
		/>
		<rect x="132" y="128" width="54" height="256" rx="27" fill="#F8FAFC" />
		<rect x="326" y="128" width="54" height="256" rx="27" fill="url(#hetgpt-accent-{uid})" />
		<path
			d="M168 256H344"
			stroke="url(#hetgpt-bridge-{uid})"
			stroke-width="46"
			stroke-linecap="round"
		/>
		<circle cx="256" cy="256" r="24" fill="#F8FAFC" />
		<circle cx="256" cy="256" r="11" fill="#06B6D4" />
		<circle cx="353" cy="110" r="18" fill="#22D3EE" />
	</svg>

	{#if showWordmark}
		<div class="flex flex-col leading-none">
			<span class="{wordmarkClass} hetgpt-gradient-text">HETGPT</span>
			{#if showTagline}
				<span class="mt-0.5 text-[0.6875rem] font-normal text-base-500 dark:text-base-400">
					Your AI. Your Intelligence.
				</span>
			{/if}
		</div>
	{/if}
</div>

<style>
	.hetgpt-logo-float {
		animation: hetgptFloat 4s ease-in-out infinite;
	}

	@keyframes hetgptFloat {
		0%,
		100% {
			transform: translateY(0px);
		}
		50% {
			transform: translateY(-3px);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.hetgpt-logo-float {
			animation: none;
		}
	}
</style>
