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
		type ClassPreview,
		type MyArcher,
		type MyRegistration,
		type PublicTournament
	} from '$lib/api/registrations';
	import { APIError } from '$lib/api/client';
	import { registrant } from '$lib/stores/registrant.svelte';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import { fmtDateTime, fmtRange } from '$lib/format';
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

	const selectedPreview = $derived(preview.find((p) => p.discipline_id === Number(disciplineId)));
	const tournamentRegistrations = $derived(
		registrations.filter((r) => r.tournament_id === tournamentId && r.status === 'AKTIV')
	);
	const canSubmit = $derived(
		!!archerId &&
			!!selectedPreview?.competition_class_id &&
			!selectedPreview.already_registered &&
			consent &&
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
		sessionStorage.setItem('registrant_redirect', page.url.pathname);
		goto('/melder/login');
	}

	async function selectArcher(id: number | null) {
		archerId = id;
		preview = [];
		disciplineId = null;
		if (!id) return;
		previewLoading = true;
		try {
			preview = await registrantApi.classPreview(tournamentId, id, registrant.token!);
			const first = preview.find((p) => p.competition_class_id && !p.already_registered);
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
					forwarding_requested: tournament.forwarding_enabled && forwarding,
					publication_consent: consent
				},
				registrant.token!
			);
			registrations = [r, ...registrations];
			toasts.success(
				$_('anmeldung.registered', { values: { name: `${r.first_name} ${r.last_name}` } })
			);
			forwarding = false;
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
			{$_('turniere.registration_deadline')}: {fmtDateTime(
				tournament.registration_deadline,
				$locale
			)}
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
														disabled={!p.competition_class_id || p.already_registered}
													>
														{disciplineName(p.discipline_id)}{p.already_registered
															? ` (${$_('anmeldung.already_registered')})`
															: !p.competition_class_id
																? ` (${$_('anmeldung.no_class')})`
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
												{#if selectedPreview.promotion_obsolete}
													<div class="small text-warning-emphasis mt-1">
														<Icon name="info-circle" class="me-1" />{$_(
															'anmeldung.promotion_obsolete'
														)}
													</div>
												{/if}
											</Alert>
										{/if}

										{#if tournament.forwarding_enabled}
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
										<li class="list-group-item d-flex justify-content-between">
											<span>{r.last_name}, {r.first_name}</span>
											<span class="text-muted small">
												{r.competition_class_number}
												{r.competition_class_name} · #{r.id}
											</span>
										</li>
									{/each}
								</ul>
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
