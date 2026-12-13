<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { Button, Container, Icon, Spinner } from '@sveltestrap/sveltestrap';

	// Speicherleiste am unteren Rand: gilt für alle Reiter der Turniermaske.
	interface Props {
		isNew: boolean;
		dirty: boolean;
		saving: boolean;
		disabled?: boolean;
		/** Anzahl fehlerhafter Felder (nach einem Speicherversuch) */
		errorCount: number;
		onDiscard: () => void;
	}
	let { isNew, dirty, saving, disabled = false, errorCount, onDiscard }: Props = $props();

	// Toasts erscheinen unten rechts und würden die Knöpfe verdecken: um die Höhe der Leiste anheben
	let height = $state(0);
	$effect(() => {
		const root = document.documentElement.style;
		root.setProperty('--toast-offset', `${height}px`);
		return () => root.removeProperty('--toast-offset');
	});
</script>

<!-- Platzhalter: Die fest verankerte Leiste soll das Ende der Seite nicht verdecken -->
<div style:height="{height}px"></div>
<div
	bind:offsetHeight={height}
	class="position-fixed bottom-0 start-0 end-0 z-3 bg-body border-top"
>
	<Container xl class="py-2 d-flex flex-wrap align-items-center gap-2">
		<span class="small me-auto" aria-live="polite">
			{#if errorCount > 0}
				<span class="text-danger">
					<Icon name="exclamation-circle" class="me-1" />{$_('turniere.save_errors', {
						values: { count: errorCount }
					})}
				</span>
			{:else if dirty && !isNew}
				<span class="text-warning-emphasis">
					<Icon name="pencil" class="me-1" />{$_('turniere.unsaved')}
				</span>
			{:else if !isNew}
				<span class="text-muted">{$_('turniere.all_saved')}</span>
			{/if}
		</span>
		<Button
			type="button"
			color="outline-secondary"
			disabled={saving || (!isNew && !dirty)}
			onclick={onDiscard}
		>
			{isNew ? $_('turniere.cancel') : $_('turniere.discard')}
		</Button>
		<Button type="submit" color="success" disabled={disabled || saving || (!isNew && !dirty)}>
			{#if saving}
				<Spinner size="sm" class="me-1" />{$_('turniere.saving')}
			{:else}
				<Icon name="check-lg" class="me-1" />{isNew ? $_('turniere.create') : $_('turniere.save')}
			{/if}
		</Button>
	</Container>
</div>
