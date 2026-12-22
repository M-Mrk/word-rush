<script lang="ts">
  interface Props {
    label: string;
    topMargin?: boolean;
  }

  let { label, topMargin }: Props = $props();
</script>

<div class={["wrapper", { topMargin }]}>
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
    margin-bottom: var(--sm);
  }

  .wrapper.topMargin {
    margin-top: var(--xl);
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
