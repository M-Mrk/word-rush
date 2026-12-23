<script lang="ts">
  import ToastSection from "#lib/components/ToastSection.svelte";
  import MainMenu from "#lib/screens/MainMenu.svelte";
</script>

<main class="main">
  <ToastSection />
  <MainMenu onJoinRoom={(roomId, userId) => {}} />
</main>
