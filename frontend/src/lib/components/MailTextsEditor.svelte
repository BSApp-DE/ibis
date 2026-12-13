<script lang="ts">
	import ConfirmModal from './ConfirmModal.svelte';
	import { _ } from 'svelte-i18n';
	import {
		Alert,
		Badge,
		Button,
		Col,
		FormGroup,
		Icon,
		Input,
		Label,
		ListGroup,
		ListGroupItem,
		Modal,
		ModalBody,
		ModalFooter,
		ModalHeader,
		Row,
		Spinner
	} from '@sveltestrap/sveltestrap';
	import { auth } from '$lib/stores/auth.svelte';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import {
		mailTextsApi,
		type MailKind,
		type MailText,
		type MailTextScope,
		type MailTexts
	} from '$lib/api/mailTexts';

	// Mailtexte an Melder anpassen: Betreff, Einleitung, Schlusstext mit Platzhaltern. Anmeldedaten, offene
	// Punkte, Zahlungshinweis und Links fügt das System selbst ein. Am Turnier überschreibt ein Text den des Vereins.
	interface Props {
		scope: MailTextScope;
		ownerId: number;
		canEdit: boolean;
	}
	let { scope, ownerId, canEdit }: Props = $props();

	let data = $state<MailTexts | null>(null);
	let selected = $state<MailKind>('EINGANG_BESTAETIGT');
	let draft = $state({ subject: '', intro: '', outro: '' });
	let saving = $state(false);
	let preview = $state<{ subject: string; html: string } | null>(null);
	let previewLoading = $state(false);
	let lastField = $state<'subject' | 'intro' | 'outro'>('intro');

	const current = $derived(data?.texts.find((t) => t.kind === selected) ?? null);
	const own = $derived(current?.source === (scope === 'tournaments' ? 'TURNIER' : 'VEREIN'));
	const dirty = $derived(
		!!current &&
			(draft.subject !== current.subject ||
				draft.intro !== current.intro ||
				draft.outro !== current.outro)
	);

	$effect(() => {
		const id = ownerId;
		mailTextsApi
			.list(auth.accessToken!, scope, id)
			.then((d) => {
				data = d;
				select(selected);
			})
			.catch(toastFromError);
	});

	function select(kind: MailKind) {
		selected = kind;
		const t = data?.texts.find((x) => x.kind === kind);
		if (t) draft = { subject: t.subject, intro: t.intro, outro: t.outro };
	}

	function replaceText(t: MailText) {
		if (!data) return;
		data = { ...data, texts: data.texts.map((x) => (x.kind === t.kind ? t : x)) };
		select(t.kind);
	}

	async function save() {
		saving = true;
		try {
			replaceText(await mailTextsApi.save(auth.accessToken!, scope, ownerId, selected, draft));
			toasts.success($_('mailtexte.saved'));
		} catch (e) {
			toastFromError(e);
		} finally {
			saving = false;
		}
	}

	let confirmReset = $state(false);
	async function reset() {
		saving = true;
		try {
			replaceText(await mailTextsApi.reset(auth.accessToken!, scope, ownerId, selected));
			toasts.success($_('mailtexte.reset_done'));
		} catch (e) {
			toastFromError(e);
		} finally {
			saving = false;
			confirmReset = false;
		}
	}

	async function showPreview() {
		previewLoading = true;
		try {
			preview = await mailTextsApi.preview(auth.accessToken!, scope, ownerId, selected, draft);
		} catch (e) {
			toastFromError(e);
		} finally {
			previewLoading = false;
		}
	}

	function insert(key: string) {
		draft[lastField] = `${draft[lastField]}{${key}}`;
	}

	const sourceColor: Record<string, string> = {
		TURNIER: 'primary',
		VEREIN: 'info',
		STANDARD: 'secondary'
	};
</script>

{#if !data}
	<div class="text-center py-3"><Spinner size="sm" /></div>
{:else}
	<p class="small text-muted">{$_(`mailtexte.hint_${scope}`)}</p>
	<Row class="g-3">
		<Col md="4">
			<ListGroup>
				{#each data.texts as t (t.kind)}
					<ListGroupItem
						tag="button"
						action
						active={t.kind === selected}
						class="d-flex justify-content-between align-items-center gap-2 text-start"
						onclick={() => select(t.kind)}
					>
						<span class="small">{t.label}</span>
						<Badge color={sourceColor[t.source]} class="flex-shrink-0"
							>{$_(`mailtexte.source_${t.source}`)}</Badge
						>
					</ListGroupItem>
				{/each}
			</ListGroup>
		</Col>
		<Col md="8">
			{#if current}
				<FormGroup>
					<Label for="mt-subject">{$_('mailtexte.subject')} *</Label>
					<Input
						id="mt-subject"
						bind:value={draft.subject}
						maxlength={200}
						disabled={!canEdit}
						onfocus={() => (lastField = 'subject')}
					/>
				</FormGroup>
				<FormGroup>
					<Label for="mt-intro">{$_('mailtexte.intro')}</Label>
					<Input
						id="mt-intro"
						type="textarea"
						rows={5}
						bind:value={draft.intro}
						maxlength={3000}
						disabled={!canEdit}
						onfocus={() => (lastField = 'intro')}
					/>
				</FormGroup>
				<Alert color="light" class="border small py-2">
					<Icon name="lock" class="me-1" />{$_(`mailtexte.fixed_${selected}`)}
				</Alert>
				<FormGroup>
					<Label for="mt-outro">{$_('mailtexte.outro')}</Label>
					<Input
						id="mt-outro"
						type="textarea"
						rows={3}
						bind:value={draft.outro}
						maxlength={3000}
						disabled={!canEdit}
						onfocus={() => (lastField = 'outro')}
					/>
					<div class="form-text">{$_('mailtexte.format_hint')}</div>
				</FormGroup>
				{#if canEdit}
					<div class="small mb-3">
						<span class="text-muted me-1">{$_('mailtexte.placeholders')}:</span>
						{#each data.placeholders as p (p.key)}
							<Button
								size="sm"
								color="light"
								class="border py-0 px-1 me-1 mb-1 font-monospace"
								title={p.description}
								onclick={() => insert(p.key)}>{`{${p.key}}`}</Button
							>
						{/each}
					</div>
				{/if}
				<div class="d-flex flex-wrap gap-2">
					<Button color="outline-secondary" disabled={previewLoading} onclick={showPreview}>
						{#if previewLoading}<Spinner size="sm" class="me-1" />{:else}<Icon
								name="eye"
								class="me-1"
							/>{/if}{$_('mailtexte.preview')}
					</Button>
					{#if canEdit}
						<Button
							color="primary"
							disabled={saving || !dirty || !draft.subject.trim()}
							onclick={save}
						>
							<Icon name="check-lg" class="me-1" />{$_('mailtexte.save')}
						</Button>
						{#if own}
							<Button
								color="outline-danger"
								disabled={saving}
								onclick={() => (confirmReset = true)}
							>
								<Icon name="arrow-counterclockwise" class="me-1" />{$_(`mailtexte.reset_${scope}`)}
							</Button>
						{/if}
					{/if}
				</div>
			{/if}
		</Col>
	</Row>
{/if}

<Modal isOpen={preview !== null} toggle={() => (preview = null)} size="lg" scrollable>
	<ModalHeader toggle={() => (preview = null)}>{$_('mailtexte.preview')}</ModalHeader>
	<ModalBody>
		{#if preview}
			<div class="small text-muted mb-1">{$_('mailtexte.subject')}</div>
			<div class="fw-semibold mb-3">{preview.subject}</div>
			<!-- Sandbox ohne Skripte: HTML stammt vom Server, Freitexte sind dort maskiert -->
			<iframe
				title={$_('mailtexte.preview')}
				srcdoc={preview.html}
				sandbox=""
				class="w-100 border rounded"
				style="height: 60vh"
			></iframe>
			<div class="form-text">{$_('mailtexte.preview_hint')}</div>
		{/if}
	</ModalBody>
	<ModalFooter>
		<Button color="secondary" onclick={() => (preview = null)}>{$_('common.close')}</Button>
	</ModalFooter>
</Modal>

<ConfirmModal
	open={confirmReset}
	title={$_(`mailtexte.reset_${scope}`)}
	message={$_('mailtexte.reset_confirm')}
	confirmLabel={$_(`mailtexte.reset_${scope}`)}
	confirmIcon="arrow-counterclockwise"
	loading={saving}
	onConfirm={reset}
	onCancel={() => (confirmReset = false)}
/>
