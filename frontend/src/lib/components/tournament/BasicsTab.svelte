<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { COMPETITION_TYPES, KINDS } from '$lib/api/tournaments';
	import type { Verein } from '$lib/api/vereinsverwaltung';
	import type { TournamentForm } from '$lib/tournamentForm.svelte';
	import { toasts } from '$lib/stores/toast.svelte';
	import { fmtDate as formatDate } from '$lib/format';
	import PdfViewer from '$lib/components/PdfViewer.svelte';
	import FieldError from './FieldError.svelte';
	import {
		Alert,
		Button,
		Card,
		CardBody,
		CardHeader,
		Col,
		FormGroup,
		Icon,
		Input,
		Label,
		Row,
		Spinner
	} from '@sveltestrap/sveltestrap';

	// Reiter „Grunddaten“: links die Ausschreibung, rechts die Werte, die daraus vorbelegt und verglichen werden.
	interface Props {
		form: TournamentForm;
		vereine: Verein[];
		pdfUrl: string | null;
		pdfFilename: string;
		/** PDF wird hochgeladen oder ausgewertet */
		busy: boolean;
		onFile: (file: File) => void;
		onRemovePdf: () => void;
	}
	let { form, vereine, pdfUrl, pdfFilename, busy, onFile, onRemovePdf }: Props = $props();

	let dragOver = $state(false);
	let fileInput = $state<HTMLInputElement | null>(null);

	function pick(file: File | undefined) {
		if (fileInput) fileInput.value = '';
		if (file) onFile(file);
	}

	function onDrop(e: DragEvent) {
		e.preventDefault();
		dragOver = false;
		pick(e.dataTransfer?.files?.[0]);
	}

	function kindChanged() {
		const before = form.forwardingEnabled;
		form.applyKindDefaults();
		// Die Weitermeldung steht auf einem anderen Reiter, daher darauf hinweisen
		if (!before && form.forwardingEnabled) toasts.info($_('turniere.forwarding_switched_on'));
	}

	const fmtDate = (iso: string) => formatDate(iso, $locale);
</script>

{#snippet sourceHint(field: string)}
	{#if form.prefilled.has(field) && form.extraction?.sources[field]}
		<div class="form-text text-info-emphasis">
			<Icon name="file-earmark-text" class="me-1" />{$_('turniere.source')}: „{form.extraction
				.sources[field]}“
		</div>
	{/if}
{/snippet}

<Row class="g-4">
	<Col lg="6">
		<div class="sticky-lg-top pt-lg-2">
			<Card>
				<CardHeader class="fw-semibold d-flex align-items-center justify-content-between">
					<span
						><Icon name="file-earmark-pdf" class="me-1" />{$_(
							'turniere.section_announcement'
						)}</span
					>
					{#if pdfUrl}
						<div class="d-flex gap-2">
							<Button
								type="button"
								color="outline-secondary"
								size="sm"
								disabled={busy}
								onclick={() => fileInput?.click()}
								title={$_('turniere.pdf_replace')}
							>
								<Icon name="arrow-repeat" />
							</Button>
							<Button
								type="button"
								color="outline-danger"
								size="sm"
								disabled={busy}
								onclick={onRemovePdf}
								title={$_('turniere.pdf_remove')}
							>
								<Icon name="trash" />
							</Button>
						</div>
					{/if}
				</CardHeader>
				<CardBody>
					{#if !form.isNew}<div class="form-text mt-0 mb-2">
							{$_('turniere.pdf_immediate')}
						</div>{/if}
					<input
						bind:this={fileInput}
						type="file"
						accept="application/pdf,.pdf"
						class="d-none"
						onchange={(e) => pick((e.target as HTMLInputElement).files?.[0])}
					/>
					{#if busy}
						<div class="d-flex align-items-center gap-2 mb-2 text-muted small">
							<Spinner size="sm" />{$_('turniere.pdf_reading')}
						</div>
					{/if}
					{#if pdfUrl}
						{#if pdfFilename}
							<div class="small text-muted mb-2 text-truncate">{pdfFilename}</div>
						{/if}
						<PdfViewer url={pdfUrl} title={pdfFilename || $_('turniere.section_announcement')} />
					{:else}
						<div
							role="button"
							tabindex="0"
							class="dropzone rounded p-5 text-center {dragOver
								? 'border-primary bg-primary-subtle'
								: 'border-secondary-subtle'}"
							ondragover={(e) => {
								e.preventDefault();
								dragOver = true;
							}}
							ondragleave={() => (dragOver = false)}
							ondrop={onDrop}
							onclick={() => fileInput?.click()}
							onkeydown={(e) => (e.key === 'Enter' || e.key === ' ') && fileInput?.click()}
						>
							<Icon name="cloud-arrow-up" class="text-secondary" style="font-size: 2.5rem" />
							<div class="fw-semibold mt-2">{$_('turniere.pdf_choose')}</div>
							<div class="small text-muted mt-1">
								{form.isNew ? $_('turniere.pdf_drop_hint') : $_('turniere.pdf_none')}
							</div>
						</div>
					{/if}
				</CardBody>
			</Card>
		</div></Col
	>
	<Col lg="6">
		{#if form.extraction && (form.prefilled.size > 0 || form.extraction.warnings.length > 0)}
			<Alert color="info" class="small">
				{#if form.prefilled.size > 0}
					<div><Icon name="magic" class="me-1" />{$_('turniere.prefill_info')}</div>
				{/if}
				{#each form.extraction.warnings as w (w)}
					<div class="mt-1"><Icon name="exclamation-triangle" class="me-1" />{w}</div>
				{/each}
			</Alert>
		{/if}
		{#if !form.isNew && form.extraction?.has_text && form.prefilled.size === 0}
			<Button
				type="button"
				color="outline-info"
				size="sm"
				class="mb-3"
				onclick={() => {
					form.applySuggestions(form.extraction!);
					toasts.info($_('turniere.prefill_applied'));
				}}
			>
				<Icon name="magic" class="me-1" />{$_('turniere.prefill_apply')}
			</Button>
		{/if}
		<Card class="mb-4">
			<CardHeader class="fw-semibold">
				<Icon name="trophy" class="me-1" />{$_('turniere.section_data')}
			</CardHeader>
			<CardBody>
				{#if form.isNew && vereine.length > 1}
					<FormGroup>
						<Label for="verein">{$_('turniere.verein')} *</Label>
						<Input id="verein" type="select" bind:value={form.vereinId} required>
							{#each vereine as v (v.id)}
								<option value={v.id}>{v.name}</option>
							{/each}
						</Input>
					</FormGroup>
				{:else}
					<p class="small text-muted mb-3">
						{$_('turniere.verein')}:
						<strong>{form.isNew ? vereine[0]?.name : form.saved?.verein_name}</strong>
					</p>
				{/if}

				<FormGroup>
					<Label for="title">{$_('turniere.name')} *</Label>
					<Input
						id="title"
						invalid={!!form.error('title')}
						type="text"
						bind:value={form.title}
						required
						maxlength={200}
						class={form.prefilled.has('title') ? 'border-info' : ''}
					/>
					<FieldError {form} field="title" />
					{@render sourceHint('title')}
				</FormGroup>

				<Row>
					<Col sm="6">
						<FormGroup>
							<Label for="kind">{$_('turniere.kind')} *</Label>
							<Input
								id="kind"
								type="select"
								bind:value={form.kind}
								onchange={kindChanged}
								class={form.prefilled.has('kind') ? 'border-info' : ''}
							>
								{#each KINDS as k (k)}
									<option value={k}>{$_(`turniere.kinds.${k}`)}</option>
								{/each}
							</Input>
						</FormGroup>
					</Col>
					<Col sm="6">
						<FormGroup>
							<Label for="competition_type">{$_('turniere.competition_type')} *</Label>
							<Input
								id="competition_type"
								invalid={!!form.error('competition_type')}
								type="select"
								bind:value={form.competitionType}
								required
								class={form.prefilled.has('competition_type') ? 'border-info' : ''}
							>
								<option value="" disabled>–</option>
								{#each COMPETITION_TYPES as c (c)}
									<option value={c}>{$_(`turniere.competition_types.${c}`)}</option>
								{/each}
							</Input>
							<FieldError {form} field="competition_type" />
						</FormGroup>
					</Col>
				</Row>
				{#if form.kind === 'LIGA'}
					<div class="form-text mt-n2 mb-3">{$_('turniere.kind_hint_liga')}</div>
				{:else if form.kind === 'VEREINSMEISTERSCHAFT'}
					<div class="form-text mt-n2 mb-3">{$_('turniere.kind_hint_vm')}</div>
				{/if}

				<Row>
					<Col sm="6">
						<FormGroup>
							<Label for="date_from">{$_('turniere.date_from')} *</Label>
							<Input
								id="date_from"
								invalid={!!form.error('date_from')}
								type="date"
								bind:value={form.dateFrom}
								required
								class={form.prefilled.has('date') ? 'border-info' : ''}
							/>
							<FieldError {form} field="date_from" />
						</FormGroup>
					</Col>
					<Col sm="6">
						<FormGroup>
							<Label for="date_to">{$_('turniere.date_to')}</Label>
							<Input
								id="date_to"
								invalid={!!form.error('date_to')}
								type="date"
								bind:value={form.dateTo}
								min={form.dateFrom}
								class={form.prefilled.has('date') ? 'border-info' : ''}
							/>
							<FieldError {form} field="date_to" />
						</FormGroup>
					</Col>
				</Row>
				<div class="mt-n2 mb-3">
					<div class="form-text">{$_('turniere.date_to_hint')}</div>
					{@render sourceHint('date')}
					{#if form.prefilled.has('date') && form.extraction?.additional_dates.length}
						<div class="form-text">
							{$_('turniere.additional_dates', {
								values: { dates: form.extraction.additional_dates.map(fmtDate).join(', ') }
							})}
						</div>
					{/if}
				</div>

				{#if form.sportYearAuto}
					<FormGroup>
						<Label for="sport_year">{$_('turniere.sport_year')} *</Label>
						<div class="d-flex gap-2 align-items-center">
							<Input
								id="sport_year"
								type="select"
								bind:value={form.sportYear}
								onchange={() => (form.sportYearManual = form.sportYear !== form.sportYearAuto)}
								class="w-auto"
							>
								{#each [form.sportYearAuto - 1, form.sportYearAuto, form.sportYearAuto + 1] as y (y)}
									<option value={y}>
										{y}{y === form.sportYearAuto ? ` (${$_('turniere.sport_year_auto')})` : ''}
									</option>
								{/each}
							</Input>
							{#if form.sportYear !== form.sportYearAuto}
								<Button
									type="button"
									color="link"
									size="sm"
									onclick={() => {
										form.sportYear = form.sportYearAuto;
										form.sportYearManual = false;
									}}
								>
									{$_('turniere.sport_year_reset', { values: { year: form.sportYearAuto } })}
								</Button>
							{/if}
						</div>
						<div class="form-text">{$_('turniere.sport_year_hint')}</div>
					</FormGroup>
				{/if}

				<FormGroup>
					<Label for="deadline">{$_('turniere.registration_deadline')} *</Label>
					<Input
						id="deadline"
						invalid={!!form.error('deadline')}
						type="date"
						bind:value={form.deadline}
						required
						class={form.prefilled.has('registration_deadline') ? 'border-info' : ''}
					/>
					<FieldError {form} field="deadline" />
					<div class="form-text">{$_('turniere.registration_deadline_hint')}</div>
					{@render sourceHint('registration_deadline')}
				</FormGroup>

				<FormGroup>
					<Label for="location">{$_('turniere.location')} *</Label>
					<Input
						id="location"
						invalid={!!form.error('location')}
						type="textarea"
						rows={2}
						bind:value={form.location}
						required
						maxlength={1000}
						class={form.prefilled.has('location') ? 'border-info' : ''}
					/>
					<FieldError {form} field="location" />
					{@render sourceHint('location')}
				</FormGroup>
			</CardBody>
		</Card>
	</Col>
</Row>

<style>
	.dropzone {
		border: 2px dashed;
		cursor: pointer;
	}
</style>
