<script lang="ts">
  import type { ToastData } from "#lib/utils/Toast.svelte.ts";

  interface Props {
    data: ToastData;

    onDestroySelf: () => void;
  }

  let isDestroying = $state(false);
  let { data, onDestroySelf: destroySelf }: Props = $props();

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key == "Escape") {
      startDestroying();
    }
  }

  export function startDestroying() {
    if (isDestroying) {
      return;
    }
    isDestroying = true;
  }
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<div
  class={[
    "toast",
    {
      positive: data.kind == "positive",
      neutral: data.kind == "neutral",
      negative: data.kind == "negative",
      destroying: isDestroying,
    },
  ]}
  onclick={startDestroying}
  onkeydown={handleKeyDown}
  onanimationend={() => {
    if (isDestroying) {
      destroySelf();
    }
  }}
  role="alert"
>
  <div class="title">{data.title}</div>
  {#if data.description}
    <div class="description">{data.description}</div>
  {/if}
</div>

<style>
  @keyframes destroy {
    from {
      opacity: 100;
    }

    to {
      opacity: 0;
    }
  }

  @keyframes show {
    from {
      opacity: 0;
    }

    to {
      opacity: 100;
    }
  }

  .toast {
    cursor: pointer;
    padding: var(--sm);
    display: flex;
    flex-direction: column;
    background-color: var(--bg2);
    min-width: 15vw;
    border-radius: var(--rad);
    animation: show var(--quick) linear;

    gap: var(--md);
  }

  .toast.destroying {
    animation: destroy var(--quick) linear !important;
  }

  .toast.positive {
    background-color: var(--green);
  }

  .toast.negative {
    background-color: var(--red);
  }

  .title {
    font-size: var(--f-lg);
  }

  .description {
    font-size: var(--f-md);
  }
</style>
