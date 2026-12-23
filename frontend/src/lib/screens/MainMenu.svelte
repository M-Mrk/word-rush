<script lang="ts">
  import Button from "#lib/components/Button.svelte";
  import Section from "#lib/components/Section.svelte";
  import TextInput from "#lib/components/TextInput.svelte";

  import { client } from "../api/client.svelte";
  import { toastManager } from "#lib/utils/Toast.svelte.ts";

  interface Props {
    onJoinRoom: (roomId: string, userId: string) => void;
  }

  let { onJoinRoom }: Props = $props();

  function dummyValidCheck(text: string): boolean {
    return text.length % 2 == 0;
  }

  function toDoToast() {
    toastManager.addToast({
      title: "Not implemented!",
      kind: "neutral",
    });
  }

  async function getUserId(name: string) {
    const { data, error } = await client.POST("/api/users/", {
      body: {
        username: joinName,
      },
    });
    if (error) {
      toastManager.addToast({
        title: "Failed to use Name!",
        description: JSON.stringify(error.detail),
        kind: "negative",
      });
      return "";
    }
    return data;
  }

  let joinName = $state("");
  let roomCode = $state("");
  async function handleJoinLobbyPress() {
    if (joinName == "") {
      toastManager.addToast({
        title: "Failed to join Lobby!",
        description: "Name can not be empty.",
        kind: "negative",
      });
      return;
    }
    if (roomCode == "") {
      toastManager.addToast({
        title: "Failed to join Lobby!",
        description: "Room Code can not be empty.",
        kind: "negative",
      });
      return;
    }

    const userId = await getUserId(joinName);
    if (userId == "") {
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
      <TextInput
        label={"Room Code"}
        bind:value={roomCode}
        checkValid={dummyValidCheck}
      />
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
