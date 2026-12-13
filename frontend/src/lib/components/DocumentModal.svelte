<script lang="ts">
	import { _ } from 'svelte-i18n';
	import type { Snippet } from 'svelte';
	import { Modal, ModalHeader, ModalBody, ModalFooter, Spinner } from '@sveltestrap/sveltestrap';
	import PdfViewer from './PdfViewer.svelte';

	// Zeigt einen Schießzettel (Bild oder PDF) aus einer Blob-URL. Optional mit Aktionen im Footer (Prüfung).
	interface Props {
		open: boolean;
		/** Blob-URL; null = lädt noch */
		url: string | null;
		contentType: string;
		title: string;
		onClose: () => void;
		footer?: Snippet;
		children?: Snippet;
	}
	let { open, url, contentType, title, onClose, footer, children }: Props = $props();
</script>

<Modal isOpen={open} toggle={onClose} size="xl" scrollable>
	<ModalHeader toggle={onClose}>{title}</ModalHeader>
	<ModalBody>
		{#if children}{@render children()}{/if}
		{#if !url}
			<div class="text-center py-5"><Spinner /></div>
		{:else if contentType === 'application/pdf'}
			<PdfViewer {url} {title} />
		{:else}
			<img
				src={url}
				alt={$_('anmeldung.document')}
				class="img-fluid border rounded d-block mx-auto"
			/>
		{/if}
	</ModalBody>
	{#if footer}
		<ModalFooter>{@render footer()}</ModalFooter>
	{/if}
</Modal>
