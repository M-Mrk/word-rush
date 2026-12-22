<script lang="ts">
  interface Props {
    label: string;
  }

  let { label }: Props = $props();
</script>

<div class="wrapper">
  <div class="label">{label}</div>
  <div class="seperator"></div>
</div>

<style>
  .wrapper {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: var(--sm);
    width: 100%;
  }

  .label {
    margin: 0;
    font-size: var(--f-lg);
  }

  .seperator {
    background-color: var(--fg);
    flex: 1 1 auto;
    min-width: var(--md);
    height: var(--sm);
    min-width: var(--xl);
  }
</style>
