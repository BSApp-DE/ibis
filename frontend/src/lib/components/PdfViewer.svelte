<script lang="ts">
	import { Icon } from '@sveltestrap/sveltestrap';
	import { _ } from 'svelte-i18n';

	// Zeigt eine PDF-Datei neben einem Formular an (Turnier anlegen, Anmeldung; 01, 3.2/3.3).
	// `url` ist eine Blob-/Object-URL: Das PDF wird vorher mit Token geladen bzw. ist eine lokal
	// gewählte Datei, daher braucht die Einbettung keine Freigabe per X-Frame-Options.
	interface Props {
		url: string;
		title: string;
	}
	let { url, title }: Props = $props();
</script>

<div class="d-flex flex-column gap-2">
	<iframe src={url} {title} class="w-100 border rounded pdf-frame"></iframe>
	<a href={url} target="_blank" rel="noopener" class="small text-decoration-none">
		<Icon name="box-arrow-up-right" class="me-1" />{$_('turniere.pdf_open')}
	</a>
</div>

<style>
	.pdf-frame {
		height: 70vh;
		min-height: 420px;
	}
	@media (min-width: 992px) {
		.pdf-frame {
			height: calc(100vh - 220px);
		}
	}
</style>
