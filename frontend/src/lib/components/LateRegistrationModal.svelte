<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { onDestroy } from 'svelte';
	import { auth } from '$lib/stores/auth.svelte';
	import { masterdataApi, type Discipline, type Federation } from '$lib/api/masterdata';
	import { tournamentsApi } from '$lib/api/tournaments';
	import {
		participantsApi,
		publicTournamentsApi,
		type ArcherInput,
		type ClassOption,
		type ClassPreview,
		type Participant,
		type PublicTournament
	} from '$lib/api/registrations';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import { fmtEuro } from '$lib/requirements';
	import ArcherForm from './ArcherForm.svelte';
	import PdfViewer from './PdfViewer.svelte';
	import {
		Alert,
		Badge,
		Button,
		Col,
		FormGroup,
		Icon,
		Input,
		Label,
		Modal,
		ModalBody,
		ModalHeader,
		Row,
		Spinner
	} from '@sveltestrap/sveltestrap';

	// Nachmeldung durch den Sportleiter (01, 3.3): links die Ausschreibung, rechts erst der Schütze,
	// dann Disziplin und Klasse. Auch nach dem Meldeschluss möglich.
	interface Props {
		open: boolean;
		tournamentId: number;
		onClose: () => void;
		onEntered: (p: Participant) => void;
	}
	let { open, tournamentId, onClose, onEntered }: Props = $props();

	let tournament = $state<PublicTournament | null>(null);
	let federations = $state<Federation[]>([]);
	let disciplines = $state<Discipline[]>([]);
	let pdfUrl = $state<string | null>(null);

	let archer = $state<ArcherInput | null>(null);
	let step = $state<'archer' | 'start'>('archer');
	let preview = $state<ClassPreview[]>([]);
	let disciplineId = $state<number | null>(null);
	let classChoice = $state('wsv');
	let affiliationId = $state<number | null>(null);
	let forwarding = $state(false);
	let email = $state('');
	let consent = $state(false);
	let saving = $state(false);

	const selectable = (p: ClassPreview) =>
		!!p.competition_class_id && p.options.length > 0 && !p.already_registered;
	const optionKey = (o: ClassOption) => String(o.custom_class_id ?? 'wsv');

	const selected = $derived(
		preview.find((p) => p.discipline_id === Number(disciplineId) && selectable(p))
	);
	const options = $derived(selected?.options ?? []);
	const option = $derived(options.find((o) => optionKey(o) === classChoice) ?? options[0]);
	const needsAffiliation = $derived(
		!!tournament?.fee_enabled && tournament.affiliations.length > 0
	);
	const feeAmount = $derived.by(() => {
		if (!tournament?.fee_enabled || !selected) return null;
		const aff = needsAffiliation ? Number(affiliationId) || null : null;
		if (needsAffiliation && !aff) return null;
		return (
			tournament.fees.find(
				(f) => f.class_group === selected.class_group && f.affiliation_id === aff
			)?.amount ?? null
		);
	});
	const canSubmit = $derived(
		!!selected && !!option && consent && (!needsAffiliation || !!affiliationId) && !saving
	);

	let wasOpen = false;
	$effect(() => {
		if (open && !wasOpen) {
			reset();
			load();
		}
		wasOpen = open;
	});

	function releasePdf() {
		if (pdfUrl) URL.revokeObjectURL(pdfUrl);
		pdfUrl = null;
	}
	onDestroy(releasePdf);

	function reset() {
		archer = null;
		step = 'archer';
		preview = [];
		disciplineId = null;
		classChoice = 'wsv';
		affiliationId = null;
		forwarding = false;
		email = '';
		consent = false;
	}

	async function load() {
		try {
			const [t, f, d] = await Promise.all([
				publicTournamentsApi.get(tournamentId),
				masterdataApi.federations(),
				masterdataApi.disciplines()
			]);
			tournament = t;
			disciplines = d;
			federations = f;
			if (t.has_announcement && !pdfUrl) {
				const blob = await tournamentsApi.getAnnouncement(auth.accessToken!, tournamentId);
				pdfUrl = URL.createObjectURL(blob);
			}
		} catch (e) {
			toastFromError(e);
		}
	}

	async function archerDone(data: ArcherInput) {
		saving = true;
		try {
			preview = await participantsApi.entryPreview(tournamentId, data, auth.accessToken!);
			archer = data;
			disciplineId = preview.find(selectable)?.discipline_id ?? null;
			step = 'start';
		} catch (e) {
			toastFromError(e);
		} finally {
			saving = false;
		}
	}

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		if (!canSubmit || !archer || !selected || !option) return;
		saving = true;
		try {
			const p = await participantsApi.enter(
				tournamentId,
				{
					archer,
					email: email.trim(),
					discipline_id: selected.discipline_id,
					custom_class_id: option.custom_class_id,
					affiliation_id: needsAffiliation ? Number(affiliationId) : null,
					forwarding_requested: forwarding && option.forwarding_allowed,
					publication_consent: consent
				},
				auth.accessToken!
			);
			onEntered(p);
		} catch (err) {
			toastFromError(err);
		} finally {
			saving = false;
		}
	}

	function disciplineLabel(p: ClassPreview) {
		const name = disciplines.find((d) => d.id === p.discipline_id)?.name ?? '';
		if (p.already_registered) return `${name} (${$_('anmeldung.already_registered')})`;
		if (!p.competition_class_id) return `${name} (${$_('anmeldung.no_class')})`;
		if (!p.options.length) return `${name} (${$_('anmeldung.class_not_offered')})`;
		return name;
	}
</script>

<Modal isOpen={open} toggle={onClose} size={pdfUrl ? 'xl' : 'lg'} backdrop="static">
	<ModalHeader toggle={onClose}>{$_('teilnehmer.entry_title')}</ModalHeader>
	<ModalBody>
		<Row>
			{#if pdfUrl}
				<Col lg="6" class="mb-3"><PdfViewer url={pdfUrl} title={tournament?.title ?? ''} /></Col>
			{/if}
			<!-- Sveltestrap-Col übernimmt eine spätere Änderung der Breite nicht (PDF wird nachgeladen) -->
			<div class={pdfUrl ? 'col-lg-6' : 'col-12'}>
				<Alert color="light" class="border small">{$_('teilnehmer.entry_hint')}</Alert>
				{#if !tournament || federations.length === 0}
					<div class="text-center py-4"><Spinner /></div>
				{:else if step === 'archer'}
					<ArcherForm
						{federations}
						initial={archer}
						{saving}
						submitLabel={$_('teilnehmer.entry_next')}
						onsave={archerDone}
						oncancel={onClose}
					/>
				{:else if archer}
					<form onsubmit={submit}>
						<p class="fw-semibold">
							{archer.last_name}, {archer.first_name} ({archer.birth_year})
						</p>
						<FormGroup>
							<Label for="le-discipline">{$_('anmeldung.discipline')} *</Label>
							<Input id="le-discipline" type="select" bind:value={disciplineId}>
								{#each preview as p (p.discipline_id)}
									<option value={p.discipline_id} disabled={!selectable(p)}>
										{disciplineLabel(p)}
									</option>
								{/each}
							</Input>
						</FormGroup>
						{#if selected}
							<Alert color="light" class="border">
								<div class="small text-muted">
									{$_('anmeldung.class_for', { values: { year: tournament.sport_year } })}
								</div>
								<div class="fw-semibold">
									{selected.competition_class_number}
									{selected.competition_class_name}
									{#if selected.is_promoted}
										<Badge color="info" class="ms-1">{$_('anmeldung.promoted')}</Badge>
									{/if}
								</div>
							</Alert>
							{#if options.length > 1 || options[0].custom_class_id !== null}
								<FormGroup>
									<Label for="le-class">{$_('anmeldung.class_choice')} *</Label>
									<Input
										id="le-class"
										type="select"
										value={option ? optionKey(option) : ''}
										onchange={(e) => (classChoice = (e.target as HTMLSelectElement).value)}
									>
										{#each options as o (optionKey(o))}
											<option value={optionKey(o)}>
												{o.label}{o.setup_label ? ` (${o.setup_label})` : ''}
											</option>
										{/each}
									</Input>
								</FormGroup>
							{/if}
						{:else}
							<Alert color="warning">{$_('teilnehmer.entry_no_class')}</Alert>
						{/if}
						{#if needsAffiliation}
							<FormGroup>
								<Label for="le-aff">{$_('turniere.affiliation')} *</Label>
								<Input id="le-aff" type="select" bind:value={affiliationId}>
									<option value={null}>–</option>
									{#each tournament.affiliations as a (a.id)}
										<option value={a.id}>{a.name}</option>
									{/each}
								</Input>
							</FormGroup>
						{/if}
						{#if feeAmount !== null}
							<p class="small">
								<Icon name="cash-coin" class="me-1" />{$_('anmeldung.fee')}:
								<strong>{fmtEuro(feeAmount, $locale)}</strong>
							</p>
						{/if}
						<FormGroup>
							<Label for="le-email">{$_('teilnehmer.entry_email')}</Label>
							<Input id="le-email" type="email" maxlength={254} bind:value={email} />
							<div class="form-text">{$_('teilnehmer.entry_email_hint')}</div>
						</FormGroup>
						{#if tournament.forwarding_enabled && option?.forwarding_allowed}
							<FormGroup check>
								<Input
									id="le-forwarding"
									type="checkbox"
									bind:checked={forwarding}
									label={tournament.forwarding_target
										? $_('anmeldung.forwarding_to', {
												values: { target: tournament.forwarding_target }
											})
										: $_('anmeldung.forwarding')}
								/>
							</FormGroup>
						{/if}
						<FormGroup check>
							<Input
								id="le-consent"
								type="checkbox"
								bind:checked={consent}
								label={$_('teilnehmer.entry_consent')}
							/>
						</FormGroup>
						<div class="d-flex justify-content-end gap-2">
							<Button
								type="button"
								color="secondary"
								outline
								disabled={saving}
								onclick={() => (step = 'archer')}>{$_('teilnehmer.entry_back')}</Button
							>
							<Button type="submit" color="primary" disabled={!canSubmit}>
								{#if saving}<Spinner size="sm" class="me-1" />{/if}{$_('teilnehmer.entry_submit')}
							</Button>
						</div>
					</form>
				{/if}
			</div>
		</Row>
	</ModalBody>
</Modal>
