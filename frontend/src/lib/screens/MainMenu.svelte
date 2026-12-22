<script lang="ts">
  import Button from "#lib/components/Button.svelte";

  let s = $state(false);
</script>

<div class="menu"></div>

<style>
  .menu {
    position: absolute;
    top: 50%;
    right: 50%;
    transform: translate(50%, -50%);

    padding: var(--xl);
    background-color: var(--bg1);
    border-radius: var(--rad);

    display: flex;
    flex-direction: column;
  }
</style>
