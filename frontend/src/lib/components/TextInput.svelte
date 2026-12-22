<script lang="ts">
  interface Props {
    label: string;
    value?: string;
    onInput?: (text: string) => void;
    checkValid?: (text: string) => boolean;
  }

  let {
    label,
    value = $bindable(""),
    onInput,
    checkValid = (_text: string) => {
      return true;
    },
  }: Props = $props();

  let isValid = $derived.by(() => {
    if (value == "" || checkValid(value)) {
      return true;
    } else {
      return false;
    }
  });

  function handleNewInput() {
    onInput?.(value);
  }
</script>

<div class="wrapper">
  <div class="label">{label}</div>
  <input
    id="input"
    bind:value
    type="text"
    oninputcapture={handleNewInput}
    class={["text", { invalid: !isValid }]}
  />
</div>

<style>
  .wrapper {
    display: flex;
    flex-direction: column;
  }

  .label {
    font-size: var(--f-sm);
  }

  .text {
    all: unset;
    padding: var(--xs);
    background-color: var(--bg2);
    border: var(--2xs) solid var(--bg2);
    transition: border-color var(--quick);
    font-size: var(--f-md);

    border-radius: var(--rad);
  }

  .text:focus,
  .text:hover {
    border-color: var(--primary);
  }

  .text.invalid {
    border-color: var(--red);
  }
</style>
