<script lang="ts">
  import Button from "#lib/components/Button.svelte";
  import Section from "#lib/components/Section.svelte";
  import TextInput from "#lib/components/TextInput.svelte";

  import { toastManager } from "#lib/utils/Toast.svelte.ts";

  function dummyValidCheck(text: string): boolean {
    return text.length % 2 == 0;
  }

  function toDoToast() {
    toastManager.addToast({
      title: "Not implemented!",
      kind: "neutral",
    });
  }

  let joinName = $state("");
  function handleJoinLobbyPress() {
    if (joinName == "") {
      toastManager.addToast({
        title: "Failed to join Lobby!",
        description: "Name can not be empty.",
        kind: "negative",
      });
      return;
    }
    toDoToast();
  }

  let newLobbyName = $state("");
  function handleNewLobbyPress() {
    if (newLobbyName == "") {
      toastManager.addToast({
        title: "Failed to create new Lobby!",
        description: "Name can not be empty.",
        kind: "negative",
      });
      return;
    }
    toDoToast();
  }

  $effect(() => {
    console.log(`join: ${joinName}\nlobby: ${newLobbyName}`);
  });
</script>

<div class="structure">
  <h1>word-rush</h1>

  <div class="menu">
    <Section label={"Join"} />
    <div class="section">
      <TextInput
        label={"Name"}
        bind:value={joinName}
        checkValid={dummyValidCheck}
      />
      <TextInput label={"Lobby Code"} checkValid={dummyValidCheck} />
      <Button label={"Join"} isPrimary={true} onPress={handleJoinLobbyPress} />
    </div>
    <Section label={"Create New Room"} topMargin={true} />
    <div class="section">
      <TextInput
        label={"Name"}
        bind:value={newLobbyName}
        checkValid={dummyValidCheck}
      />
      <Button label={"New"} isPrimary={true} onPress={handleNewLobbyPress} />
    </div>
  </div>
</div>

<style>
  .structure {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }

  h1 {
    font-weight: bold;
    font-size: var(--f-xl);
  }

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
