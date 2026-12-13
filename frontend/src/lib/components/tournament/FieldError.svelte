<script lang="ts">
	import { _ } from 'svelte-i18n';
	import type { TournamentForm } from '$lib/tournamentForm.svelte';

	// Fehlermeldung unter einem Feld der Turniermaske (erst nach einem Speicherversuch sichtbar)
	let { form, field }: { form: TournamentForm; field: string } = $props();
	const message = $derived(form.error(field));
</script>

{#if message}
	<div class="invalid-feedback d-block">{$_(`turniere.${message}`)}</div>
{/if}
