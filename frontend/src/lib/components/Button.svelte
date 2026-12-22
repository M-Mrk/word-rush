<script lang="ts">
  interface Props {
    label: string;
    onPress: () => void;
    isDisabled?: boolean;
    isPrimary?: boolean;
  }

  let {
    label,
    onPress,
    isDisabled = false,
    isPrimary = false,
  }: Props = $props();

  function handlePress() {
    if (isDisabled) {
      return;
    }

    onPress();
  }
</script>

<button
  aria-label={label}
  onclick={handlePress}
  class={{ disabled: isDisabled, primary: isPrimary, normal: !isPrimary }}
>
  {label}
</button>

<style>
  button {
    all: unset;

    cursor: pointer;
    margin: var(--sm);
    padding: var(--sm);
    border-radius: var(--rad);
    min-width: var(--xl);
    min-height: var(--xl);
    font-weight: bold;

    transition: background-color var(--quick);
  }

  button.primary {
    background-color: var(--primary);
  }

  button.normal {
    background-color: var(--fg);
  }

  button.disabled {
    background-color: var(--disabled) !important;
    cursor: not-allowed;
  }

  button:hover.primary {
    background-color: var(--green);
  }

  button:hover.normal {
    background-color: var(--primary);
  }
</style>
