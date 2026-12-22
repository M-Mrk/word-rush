<script lang="ts">
  import Button from "#lib/components/Button.svelte";
  import Section from "#lib/components/Section.svelte";
  import TextInput from "#lib/components/TextInput.svelte";

  import { toastManager } from "#lib/utils/Toast.svelte.ts";

  function dummyValidCheck(text: string): boolean {
    return text.length % 2 == 0;
  }

  function test() {
    toastManager.addToast({
      title: "AAAh",
      description: "bbbb",
      kind: "negative",
    });
  }
</script>

<div class="menu">
  <Section label={"Join"} />
  <div class="section">
    <TextInput label={"Name"} checkValid={dummyValidCheck} />
    <TextInput label={"Lobby Code"} checkValid={dummyValidCheck} />
    <Button label={"Join"} isPrimary={true} onPress={() => {}} />
  </div>
  <Section label={"Create New Room"} topMargin={true} />
  <div class="section">
    <TextInput label={"Name"} checkValid={dummyValidCheck} />
    <Button label={"New"} isPrimary={true} onPress={test} />
  </div>
</div>

<style>
  .menu {
    position: absolute;
    top: 50%;
    right: 50%;
    transform: translate(50%, -50%);

    padding: var(--lg);
    background-color: var(--bg1);
    border-radius: var(--rad);

    display: flex;
    flex-direction: column;
  }

  .section {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: var(--sm);
  }
</style>
