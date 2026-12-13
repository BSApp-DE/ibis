<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { onDestroy } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { masterdataApi, type Discipline, type Federation } from '$lib/api/masterdata';
	import {
		publicTournamentsApi,
		registrantApi,
		type ArcherInput,
		type ClassOption,
		type ClassPreview,
		type MyArcher,
		type MyRegistration,
		type PublicTournament
	} from '$lib/api/registrations';
	import { APIError } from '$lib/api/client';
	import { registrant } from '$lib/stores/registrant.svelte';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import { fmtDate, fmtRange } from '$lib/format';
	import { fmtEuro, registrationState } from '$lib/requirements';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PdfViewer from '$lib/components/PdfViewer.svelte';
	import ArcherForm from '$lib/components/ArcherForm.svelte';
	import {
		Container,
		Row,
		Col,
		Card,
		CardHeader,
		CardBody,
		FormGroup,
		Label,
		Input,
		Button,
		Spinner,
		Icon,
		Alert,
		Badge
	} from '@sveltestrap/sveltestrap';

	// Anmeldung eines Schützen (01, 3.3): links die Ausschreibung, rechts das Formular.
	const tournamentId = $derived(Number(page.params.id));

	let tournament = $state<PublicTournament | null>(null);
	let pdfUrl = $state<string | null>(null);
	let loading = $state(true);
	let federations = $state<Federation[]>([]);
	let disciplines = $state<Discipline[]>([]);
	let archers = $state<MyArcher[]>([]);
	let registrations = $state<MyRegistration[]>([]);

	let archerId = $state<number | null>(null);
	let showNewArcher = $state(false);
	let savingArcher = $state(false);
	let preview = $state<ClassPreview[]>([]);
	let previewLoading = $state(false);
	let disciplineId = $state<number | null>(null);
	let forwarding = $state(false);
	let consent = $state(false);
	let submitting = $state(false);
	let affiliationId = $state<number | null>(null);
	let documentFile = $state<File | null>(null);
	let fileInput = $state<HTMLInputElement | null>(null);

	const needsAffiliation = $derived(
		!!tournament?.fee_enabled && (tournament?.affiliations.length ?? 0) > 0
	);
	/** Gebühr für den gewählten Start (Klassengruppe aus der Wettkampfklasse × Zugehörigkeit). */
	const feeAmount = $derived.by(() => {
		if (!tournament?.fee_enabled || !selectedPreview?.class_group) return null;
		const aff = needsAffiliation ? Number(affiliationId) || null : null;
		if (needsAffiliation && !aff) return null;
		return (
			tournament.fees.find(
				(f) => f.class_group === selectedPreview.class_group && f.affiliation_id === aff
			)?.amount ?? null
		);
	});

	function pickFile(file: File | undefined) {
		if (!file) return;
		if (file.size > 10 * 1024 * 1024) {
			toasts.error($_('anmeldung.document_too_large'));
			return;
		}
		documentFile = file;
	}

	const selectedPreview = $derived(preview.find((p) => p.discipline_id === Number(disciplineId)));
	// Klassenwahl: WSV-Klasse oder eigene Klasse des Turniers (Wahlklasse); vorausgewählt ist die erste Option
	const optionKey = (o: ClassOption) => String(o.custom_class_id ?? 'wsv');
	let classChoice = $state('');
	const options = $derived(selectedPreview?.options ?? []);
	const selectedOption = $derived(options.find((o) => optionKey(o) === classChoice));
	$effect(() => {
		if (!options.some((o) => optionKey(o) === classChoice))
			classChoice = options[0] ? optionKey(options[0]) : '';
	});
	const canForward = $derived(
		!!tournament?.forwarding_enabled && !!selectedOption?.forwarding_allowed
	);
	const tournamentRegistrations = $derived(
		registrations.filter((r) => r.tournament_id === tournamentId && r.status === 'AKTIV')
	);
	const feeSum = $derived(
		tournamentRegistrations.reduce((s, r) => s + (r.fee_amount ? Number(r.fee_amount) : 0), 0)
	);
	const canSubmit = $derived(
		!!archerId &&
			!!selectedPreview?.competition_class_id &&
			!selectedPreview.already_registered &&
			!!selectedOption &&
			consent &&
			(!needsAffiliation || !!affiliationId) &&
			!submitting
	);

	let loadedFor = 0;
	$effect(() => {
		if (tournamentId && loadedFor !== tournamentId) {
			loadedFor = tournamentId;
			load();
		}
	});

	onDestroy(() => {
		if (pdfUrl) URL.revokeObjectURL(pdfUrl);
	});

	async function load() {
		loading = true;
		try {
			[tournament, federations, disciplines] = await Promise.all([
				publicTournamentsApi.get(tournamentId),
				masterdataApi.federations(),
				masterdataApi.disciplines()
			]);
			if (tournament.has_announcement) {
				const blob = await publicTournamentsApi.announcement(tournamentId);
				pdfUrl = URL.createObjectURL(blob);
			}
			if (registrant.isLoggedIn) await loadRegistrant();
		} catch (e) {
			if (e instanceof APIError && e.status === 401) {
				registrant.logout();
			} else {
				toastFromError(e);
			}
		} finally {
			loading = false;
		}
	}

	async function loadRegistrant() {
		[archers, registrations] = await Promise.all([
			registrantApi.archers(registrant.token!),
			registrantApi.registrations(registrant.token!)
		]);
		if (archers.length === 0) showNewArcher = true;
	}

	function login() {
		goto(`/melder/login?next=${encodeURIComponent(page.url.pathname)}`);
	}

	async function selectArcher(id: number | null) {
		archerId = id;
		preview = [];
		disciplineId = null;
		if (!id) return;
		previewLoading = true;
		try {
			preview = await registrantApi.classPreview(tournamentId, id, registrant.token!);
			const first = preview.find(
				(p) => p.competition_class_id && p.options.length > 0 && !p.already_registered
			);
			disciplineId = first?.discipline_id ?? null;
		} catch (e) {
			toastFromError(e);
		} finally {
			previewLoading = false;
		}
	}

	async function addArcher(data: ArcherInput) {
		savingArcher = true;
		try {
			const a = await registrantApi.addArcher(data, registrant.token!);
			archers = [...archers, a].sort((x, y) => x.last_name.localeCompare(y.last_name));
			showNewArcher = false;
			await selectArcher(a.id);
		} catch (e) {
			toastFromError(e);
		} finally {
			savingArcher = false;
		}
	}

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		if (!canSubmit || !tournament) return;
		submitting = true;
		try {
			const r = await registrantApi.register(
				tournamentId,
				{
					archer_id: archerId!,
					discipline_id: Number(disciplineId),
					forwarding_requested: canForward && forwarding,
					publication_consent: consent,
					affiliation_id: needsAffiliation ? Number(affiliationId) : null,
					custom_class_id: selectedOption?.custom_class_id ?? null
				},
				registrant.token!
			);
			let saved = r;
			if (documentFile && r.can_upload) {
				try {
					saved = await registrantApi.uploadDocument(r.id, documentFile, registrant.token!);
				} catch (err) {
					// Anmeldung ist gespeichert; das Dokument kann unter „Meine Anmeldungen“ nachgereicht werden
					toastFromError(err);
				}
			}
			registrations = [saved, ...registrations];
			toasts.success(
				$_(saved.confirmed_at ? 'anmeldung.registered' : 'anmeldung.registered_provisional', {
					values: { name: `${r.first_name} ${r.last_name}` }
				})
			);
			forwarding = false;
			documentFile = null;
			if (fileInput) fileInput.value = '';
			await selectArcher(archerId);
		} catch (err) {
			toastFromError(err);
		} finally {
			submitting = false;
		}
	}

	function disciplineName(id: number) {
		return disciplines.find((d) => d.id === id)?.name ?? '';
	}
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('anmeldung.tournaments'), href: '/turniere' },
			{ label: tournament?.title ?? '…' }
		]}
	/>

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if tournament}
		<h1 class="h3 mb-1">{tournament.title}</h1>
		<div class="text-muted mb-3">
			{fmtRange(tournament.date_from, tournament.date_to, $locale)} · {tournament.location} ·
			{$_('turniere.registration_deadline')}: {fmtDate(tournament.registration_deadline, $locale)}
		</div>

		<Row class="g-4">
			<Col lg="6">
				<div class="sticky-lg-top pt-lg-2">
					<Card>
						<CardHeader class="fw-semibold">
							<Icon name="file-earmark-pdf" class="me-1" />{$_('turniere.section_announcement')}
						</CardHeader>
						<CardBody>
							{#if pdfUrl}
								<PdfViewer url={pdfUrl} title={tournament.title} />
							{:else}
								<div class="text-muted small">{$_('turniere.pdf_none')}</div>
							{/if}
						</CardBody>
					</Card>
				</div>
			</Col>

			<Col lg="6">
				{#if !tournament.registration_open}
					<Alert color="warning">{$_('anmeldung.closed_hint')}</Alert>
				{:else if !registrant.isLoggedIn}
					<Card>
						<CardBody>
							<p>{$_('anmeldung.login_required')}</p>
							<Button color="primary" onclick={login}>
								<Icon name="envelope" class="me-1" />{$_('melder.request_link')}
							</Button>
						</CardBody>
					</Card>
				{:else}
					{#if tournament.kind === 'LIGA'}
						<Alert color="info" class="small">{$_('turniere.kind_hint_liga')}</Alert>
					{/if}
					{#if tournament.requires_document || tournament.fee_enabled}
						<Alert color="light" class="border small">
							<div class="fw-semibold mb-1">
								<Icon name="clipboard-check" class="me-1" />{$_('anmeldung.requirements_title')}
							</div>
							<ul class="mb-1 ps-3">
								{#if tournament.requires_document}
									<li>
										{$_('anmeldung.req_document')}{#if tournament.document_hint}: {tournament.document_hint}{/if}
									</li>
								{/if}
								{#if tournament.fee_enabled}
									<li>
										{tournament.fee_on_site
											? $_('anmeldung.req_fee_on_site')
											: $_('anmeldung.req_fee_transfer')}
									</li>
								{/if}
							</ul>
							{#if tournament.requires_document || !tournament.fee_on_site}
								<div class="text-muted">{$_('anmeldung.req_provisional')}</div>
							{/if}
						</Alert>
					{/if}
					<Card class="mb-3">
						<CardHeader class="fw-semibold d-flex justify-content-between align-items-center">
							<span><Icon name="person" class="me-1" />{$_('anmeldung.archer')}</span>
							{#if !showNewArcher}
								<Button size="sm" color="outline-success" onclick={() => (showNewArcher = true)}>
									<Icon name="plus-lg" class="me-1" />{$_('melder.new_archer')}
								</Button>
							{/if}
						</CardHeader>
						<CardBody>
							{#if showNewArcher}
								<ArcherForm
									{federations}
									saving={savingArcher}
									onsave={addArcher}
									oncancel={archers.length ? () => (showNewArcher = false) : undefined}
								/>
							{:else}
								<FormGroup class="mb-0">
									<Label for="archer">{$_('anmeldung.choose_archer')}</Label>
									<Input
										id="archer"
										type="select"
										value={archerId ?? ''}
										onchange={(e) =>
											selectArcher(Number((e.target as HTMLSelectElement).value) || null)}
									>
										<option value="">–</option>
										{#each archers as a (a.id)}
											<option value={a.id}>
												{a.last_name}, {a.first_name} ({a.birth_year}) – {a.federation_code}
												{a.member_no}
											</option>
										{/each}
									</Input>
								</FormGroup>
							{/if}
						</CardBody>
					</Card>

					{#if archerId && !showNewArcher}
						<Card class="mb-3">
							<CardHeader class="fw-semibold">
								<Icon name="bullseye" class="me-1" />{$_('anmeldung.start')}
							</CardHeader>
							<CardBody>
								{#if previewLoading}
									<Spinner size="sm" />
								{:else}
									<form onsubmit={submit}>
										<FormGroup>
											<Label for="discipline">{$_('anmeldung.discipline')} *</Label>
											<Input id="discipline" type="select" bind:value={disciplineId}>
												{#each preview as p (p.discipline_id)}
													<option
														value={p.discipline_id}
														disabled={!p.competition_class_id ||
															p.options.length === 0 ||
															p.already_registered}
													>
														{disciplineName(p.discipline_id)}{p.already_registered
															? ` (${$_('anmeldung.already_registered')})`
															: !p.competition_class_id
																? ` (${$_('anmeldung.no_class')})`
																: p.options.length === 0
																	? ` (${$_('anmeldung.class_not_offered')})`
																	: ''}
													</option>
												{/each}
											</Input>
										</FormGroup>

										{#if selectedPreview?.competition_class_id}
											<Alert color="light" class="border">
												<div class="small text-muted">
													{$_('anmeldung.class_for', { values: { year: tournament.sport_year } })}
												</div>
												<div class="fw-semibold">
													{selectedPreview.competition_class_number}
													{selectedPreview.competition_class_name}
													{#if selectedPreview.is_promoted}
														<Badge color="info" class="ms-1">{$_('anmeldung.promoted')}</Badge>
													{/if}
												</div>
												{#if options.length === 1 && options[0].custom_class_id === null && options[0].setup_label}
													<div class="small text-muted">{options[0].setup_label}</div>
												{/if}
												{#if selectedPreview.promotion_obsolete}
													<div class="small text-warning-emphasis mt-1">
														<Icon name="info-circle" class="me-1" />{$_(
															'anmeldung.promotion_obsolete'
														)}
													</div>
												{/if}
												{#if options.length === 0}
													<div class="small text-danger mt-1">
														<Icon name="x-circle" class="me-1" />{$_(
															'anmeldung.class_not_offered_hint'
														)}
													</div>
												{/if}
											</Alert>
											{#if options.length > 1 || (options.length === 1 && options[0].custom_class_id !== null)}
												<FormGroup tag="fieldset">
													<Label>{$_('anmeldung.class_choice')} *</Label>
													{#each options as o (optionKey(o))}
														<Input
															id={`class-${optionKey(o)}`}
															type="radio"
															name="class-choice"
															value={optionKey(o)}
															bind:group={classChoice}
															label={`${o.label}${o.setup_label ? ` (${o.setup_label})` : ''}${
																tournament.forwarding_enabled && !o.forwarding_allowed
																	? ` – ${$_('anmeldung.no_forwarding')}`
																	: ''
															}`}
														/>
													{/each}
													<div class="form-text">{$_('anmeldung.class_choice_hint')}</div>
												</FormGroup>
											{/if}
										{/if}

										{#if needsAffiliation}
											<FormGroup>
												<Label for="affiliation">{$_('turniere.affiliation')} *</Label>
												<Input id="affiliation" type="select" bind:value={affiliationId}>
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
												{#if tournament.fee_on_site}({$_('anmeldung.fee_on_site_short')}){/if}
											</p>
										{/if}
										{#if tournament.requires_document}
											<FormGroup>
												<Label for="document">{$_('anmeldung.document')}</Label>
												<input
													bind:this={fileInput}
													id="document"
													type="file"
													class="form-control"
													accept="image/jpeg,image/png,image/webp,application/pdf,.pdf"
													onchange={(e) => pickFile((e.target as HTMLInputElement).files?.[0])}
												/>
												<div class="form-text">{$_('anmeldung.document_hint')}</div>
											</FormGroup>
										{/if}

										{#if canForward}
											<FormGroup check>
												<Input
													id="forwarding"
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
												id="consent"
												type="checkbox"
												bind:checked={consent}
												label={$_('anmeldung.consent')}
											/>
										</FormGroup>

										<div class="d-flex justify-content-end">
											<Button type="submit" color="primary" disabled={!canSubmit}>
												{#if submitting}<Spinner size="sm" class="me-1" />{/if}
												{$_('anmeldung.submit')}
											</Button>
										</div>
									</form>
								{/if}
							</CardBody>
						</Card>
					{/if}

					{#if tournamentRegistrations.length}
						<Card>
							<CardHeader class="fw-semibold">
								<Icon name="list-check" class="me-1" />{$_('anmeldung.my_for_tournament')}
							</CardHeader>
							<CardBody class="p-0">
								<ul class="list-group list-group-flush">
									{#each tournamentRegistrations as r (r.id)}
										{@const st = registrationState(r)}
										<li class="list-group-item d-flex justify-content-between gap-2">
											<span>
												{r.last_name}, {r.first_name}
												<Badge
													color={st.color}
													class={st.color === 'warning' ? 'text-dark ms-1' : 'ms-1'}
													>{$_(`melder.state_${st.key}`)}</Badge
												>
											</span>
											<span class="text-muted small text-end">
												{r.custom_class_name ??
													`${r.competition_class_number} ${r.competition_class_name}`} · {r.reference}
												{#if r.fee_amount}· {fmtEuro(r.fee_amount, $locale)}{/if}
											</span>
										</li>
									{/each}
								</ul>
								{#if feeSum > 0 && tournamentRegistrations.length > 1}
									<div class="px-3 py-2 small border-top">
										{$_('anmeldung.fee_sum', { values: { sum: fmtEuro(feeSum, $locale) } })}
									</div>
								{/if}
							</CardBody>
						</Card>
						<div class="small mt-2">
							<a href="/melder" class="text-decoration-none">{$_('melder.my_registrations')} →</a>
						</div>
					{/if}
				{/if}
			</Col>
		</Row>
	{/if}
</Container>
