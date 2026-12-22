<script lang="ts">
  import Button from "#lib/components/Button.svelte";
  import Section from "#lib/components/Section.svelte";
</script>

<div class="menu">
  <Section label={"Join"} />
  <Section label={"Create New Room"} />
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
</style>
