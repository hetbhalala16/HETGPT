<script lang="ts">
	export let className: string = 'size-4';
</script>

<div class="flex justify-center text-center">
	<svg
		aria-hidden="true"
		class="spinner_hetgpt {className}"
		viewBox="0 0 24 24"
		fill="none"
		xmlns="http://www.w3.org/2000/svg"
	>
		<defs>
			<linearGradient id="hetgpt-spinner-grad" x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
				<stop offset="0%" stop-color="#6366F1" />
				<stop offset="100%" stop-color="#22D3EE" />
			</linearGradient>
		</defs>
		<circle cx="12" cy="12" r="9.5" stroke="currentColor" stroke-opacity="0.18" stroke-width="2.5" />
		<path
			d="M12 2.5A9.5 9.5 0 0 1 21.5 12"
			stroke="url(#hetgpt-spinner-grad)"
			stroke-width="2.5"
			stroke-linecap="round"
		/>
	</svg>
</div>

<style>
	.spinner_hetgpt {
		transform-origin: center;
		animation: hetgptSpinner 0.75s infinite linear;
	}
	@keyframes hetgptSpinner {
		100% {
			transform: rotate(360deg);
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.spinner_hetgpt {
			animation-duration: 1.8s;
		}
	}
</style>
