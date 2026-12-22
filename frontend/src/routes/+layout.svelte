<script lang="ts">
	import "../app.css";

	import favicon from "#lib/assets/favicon.svg";
	import type { LayoutProps } from "./$types";

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

{@render children()}

<style>
	:global(body) {
		color: var(--text);
		background-color: var(--bg);

		font-family: var(--font-family);
		font-size: var(--f-md);
	}
</style>
