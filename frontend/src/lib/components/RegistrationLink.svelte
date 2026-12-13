<script lang="ts">
	import { _ } from 'svelte-i18n';
	import QRCode from 'qrcode';
	import {
		Card,
		CardHeader,
		CardBody,
		InputGroup,
		Input,
		Button,
		Icon
	} from '@sveltestrap/sveltestrap';
	import { toasts } from '$lib/stores/toast.svelte';

	// Anmeldelink eines veröffentlichten Turniers als Text und QR-Code (z. B. für Aushang oder Ausschreibung).
	interface Props {
		url: string;
		/** für den Dateinamen der Downloads */
		title: string;
	}
	let { url, title }: Props = $props();

	let preview = $state('');

	$effect(() => {
		QRCode.toDataURL(url, { width: 220, margin: 2, errorCorrectionLevel: 'M' }).then(
			(d) => (preview = d)
		);
	});

	const fileBase = $derived(
		`anmeldung-${
			title
				.toLowerCase()
				.replace(/[^a-z0-9äöüß]+/g, '-')
				.replace(/^-|-$/g, '')
				.slice(0, 60) || 'turnier'
		}`
	);

	async function copy() {
		try {
			await navigator.clipboard.writeText(url);
			toasts.success($_('turniere.link_copied'));
		} catch {
			toasts.error($_('turniere.link_copy_failed'));
		}
	}

	function download(href: string, name: string) {
		const a = document.createElement('a');
		a.href = href;
		a.download = name;
		a.click();
	}

	async function downloadPng() {
		// große Auflösung für den Druck
		download(await QRCode.toDataURL(url, { width: 1200, margin: 4 }), `${fileBase}.png`);
	}

	async function downloadSvg() {
		const svg = await QRCode.toString(url, { type: 'svg', margin: 4 });
		const blobUrl = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }));
		download(blobUrl, `${fileBase}.svg`);
		setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
	}
</script>

<Card class="mb-4 border-success">
	<CardHeader class="fw-semibold">
		<Icon name="qr-code" class="me-1" />{$_('turniere.registration_link')}
	</CardHeader>
	<CardBody>
		<p class="small text-muted">{$_('turniere.registration_link_hint')}</p>
		<InputGroup class="mb-3">
			<Input
				readonly
				value={url}
				aria-label={$_('turniere.registration_link')}
				onfocus={(e) => (e.target as HTMLInputElement).select()}
			/>
			<Button type="button" color="outline-primary" onclick={copy} title={$_('turniere.link_copy')}>
				<Icon name="clipboard" class="me-1" />{$_('turniere.link_copy')}
			</Button>
		</InputGroup>
		<div class="d-flex flex-wrap align-items-center gap-3">
			{#if preview}
				<img
					src={preview}
					alt={$_('turniere.registration_qr')}
					width="220"
					height="220"
					class="border rounded bg-white"
				/>
			{/if}
			<div class="d-flex flex-column gap-2">
				<Button type="button" color="outline-secondary" size="sm" onclick={downloadPng}>
					<Icon name="download" class="me-1" />{$_('turniere.qr_png')}
				</Button>
				<Button type="button" color="outline-secondary" size="sm" onclick={downloadSvg}>
					<Icon name="download" class="me-1" />{$_('turniere.qr_svg')}
				</Button>
				<Button color="outline-secondary" size="sm" href={url} target="_blank" rel="noopener">
					<Icon name="box-arrow-up-right" class="me-1" />{$_('turniere.link_open')}
				</Button>
			</div>
		</div>
	</CardBody>
</Card>
