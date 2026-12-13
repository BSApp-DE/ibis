<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { auth } from '$lib/stores/auth.svelte';
	import {
		tournamentsApi,
		COMPETITION_TYPES,
		EDITABLE_STATUS,
		KINDS,
		VALUE_TYPES,
		type ClassTemplate,
		type CompetitionType,
		type CustomClass,
		type Extraction,
		type Fee,
		type Tournament,
		type TournamentData,
		type TournamentKind,
		type TournamentStatus,
		type ValueType
	} from '$lib/api/tournaments';
	import { vereineApi, type Verein } from '$lib/api/vereinsverwaltung';
	import { masterdataApi, type CompetitionClass } from '$lib/api/masterdata';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import FormFooter from '$lib/components/FormFooter.svelte';
	import PdfViewer from '$lib/components/PdfViewer.svelte';
	import RegistrationLink from '$lib/components/RegistrationLink.svelte';
	import TournamentClasses from '$lib/components/TournamentClasses.svelte';
	import { browser } from '$app/environment';
	import {
		Container,
		Row,
		Col,
		Card,
		CardBody,
		CardHeader,
		Form,
		FormGroup,
		Label,
		Input,
		Button,
		Spinner,
		Icon,
		Alert,
		Badge,
		Table
	} from '@sveltestrap/sveltestrap';

	// Turnier anlegen/bearbeiten: links die Ausschreibung (PDF), rechts das Formular (01, 3.2).
	// Beim Anlegen wird die gewählte PDF sofort ausgewertet und das Formular vorbelegt; gespeichert
	// wird erst nach Prüfung durch den Sportleiter.

	const PDF_MAX_BYTES = 10 * 1024 * 1024;

	const routeId = $derived($page.params.id);
	const isNew = $derived(routeId === 'neu');
	const tournamentId = $derived(isNew ? null : Number(routeId));

	const canWrite = $derived(
		!!(
			auth.user?.is_staff ||
			auth.hasPermission(isNew ? 'tournaments.add_tournament' : 'tournaments.change_tournament')
		)
	);

	$effect(() => {
		if (auth.initialized && !canWrite) goto('/verwaltung/turniere');
	});

	// ── Formular ─────────────────────────────────────────────────────────────
	let vereinId = $state<number | null>(null);
	let title = $state('');
	let kind = $state<TournamentKind>('TURNIER');
	let competitionType = $state<CompetitionType | ''>('');
	let dateFrom = $state('');
	/** Sportjahr des Turniers = Referenz für die Klassen der Teilnehmer. Vorbelegt aus dem Termin
	 * (Regel im Backend), abweichend um ±1 Jahr wählbar. */
	let sportYear = $state<number | null>(null);
	let sportYearAuto = $state<number | null>(null);
	let sportYearManual = $state(false);
	let dateTo = $state('');
	let deadline = $state(''); // YYYY-MM-DD, Meldeschluss-Tag zählt ganz mit
	let location = $state('');
	let forwardingEnabled = $state(false);
	let forwardingTarget = $state('');
	let allowMultipleStarts = $state(false);
	let isPublic = $state(true);
	// Eingangsvoraussetzungen (01, 3.3.2)
	let requiresDocument = $state(false);
	let documentHint = $state('');
	let feeEnabled = $state(false);
	let feeOnSite = $state(false);
	let useAffiliations = $state(false);
	interface FeeRow {
		name: string;
		youth: number | null;
		adult: number | null;
	}
	let feeRows = $state<FeeRow[]>([{ name: '', youth: null, adult: null }]);

	// Wettkampfklassen (01, 3.2.1): alle WSV-Klassen vorbelegt, abgewählte gespeichert; eigene Klassen + Vorlagen
	let excludedClassIds = $state<number[]>([]);
	let customClasses = $state<CustomClass[]>([]);
	let classTemplates = $state<ClassTemplate[]>([]);
	let classList = $state<CompetitionClass[]>([]);

	$effect(() => {
		const year = sportYear ?? undefined;
		const type = competitionType || undefined;
		masterdataApi
			.classes(year, type)
			.then((list) => (classList = list))
			.catch(toastFromError);
	});

	$effect(() => {
		const id = vereinId;
		if (!id || !auth.accessToken) return;
		tournamentsApi
			.classTemplates(auth.accessToken, id)
			.then((list) => (classTemplates = list))
			.catch(toastFromError);
	});

	async function deleteTemplate(t: ClassTemplate) {
		try {
			await tournamentsApi.deleteClassTemplate(auth.accessToken!, t.id);
			classTemplates = classTemplates.filter((x) => x.id !== t.id);
			toasts.success($_('turniere.template_deleted'));
		} catch (e) {
			toastFromError(e);
		}
	}

	function toggleAffiliations(on: boolean) {
		useAffiliations = on;
		if (on && feeRows.length === 1 && !feeRows[0].name) {
			feeRows = [
				{
					name: $_('turniere.affiliation_default_member'),
					youth: feeRows[0].youth,
					adult: feeRows[0].adult
				},
				{ name: $_('turniere.affiliation_default_external'), youth: null, adult: null }
			];
		} else if (!on) {
			feeRows = [{ name: '', youth: feeRows[0]?.youth ?? null, adult: feeRows[0]?.adult ?? null }];
		}
	}

	function loadFees(t: Tournament) {
		useAffiliations = t.affiliations.length > 0;
		const names = useAffiliations ? t.affiliations : [''];
		const amount = (group: string, name: string) => {
			const f = t.fees.find((x) => x.class_group === group && (x.affiliation ?? '') === name);
			return f ? Number(f.amount) : null;
		};
		feeRows = names.map((name) => ({
			name,
			youth: amount('JUGEND', name),
			adult: amount('ERWACHSENE', name)
		}));
	}

	function feePayload(): { affiliations: string[]; fees: Fee[] } {
		const fees: Fee[] = [];
		for (const row of feeRows) {
			const affiliation = useAffiliations ? row.name.trim() : null;
			for (const [group, value] of [
				['JUGEND', row.youth],
				['ERWACHSENE', row.adult]
			] as const) {
				if (value !== null && value !== undefined && String(value) !== '') {
					fees.push({ class_group: group, affiliation, amount: Number(value).toFixed(2) });
				}
			}
		}
		return { affiliations: useAffiliations ? feeRows.map((r) => r.name.trim()) : [], fees };
	}
	let value1Label = $state('Ringe');
	let value1Type = $state<ValueType>('POINTS');
	let value2Enabled = $state(false);
	let value2Label = $state('');
	let value2Type = $state<ValueType>('TIME');
	let status = $state<TournamentStatus>('ENTWURF');

	let vereine = $state<Verein[]>([]);
	let vereinName = $state('');
	let loading = $state(true);
	let saving = $state(false);

	// ── Ausschreibung ────────────────────────────────────────────────────────
	let pdfFile = $state<File | null>(null); // nur beim Anlegen: lokal gewählte Datei
	let pdfUrl = $state<string | null>(null);
	let pdfFilename = $state('');
	let reading = $state(false);
	let uploading = $state(false);
	let dragOver = $state(false);
	let fileInput = $state<HTMLInputElement | null>(null);
	let extraction = $state<Extraction | null>(null);
	/** Felder, die aus der PDF vorbelegt wurden (für Markierung und Fundstelle) */
	let prefilled = $state<Set<string>>(new Set());

	function setPdfUrl(url: string | null) {
		if (pdfUrl) URL.revokeObjectURL(pdfUrl);
		pdfUrl = url;
	}

	$effect(() => () => {
		if (pdfUrl) URL.revokeObjectURL(pdfUrl);
	});

	let loadStarted = false;
	$effect(() => {
		if (auth.initialized && canWrite && !loadStarted) {
			loadStarted = true;
			loadData();
		}
	});

	async function loadData() {
		loading = true;
		try {
			if (isNew) {
				vereine = await vereineApi.listVereine(auth.accessToken!);
				vereinId = vereine[0]?.id ?? null;
			} else {
				const t = await tournamentsApi.get(auth.accessToken!, tournamentId!);
				vereinId = t.verein_id;
				vereinName = t.verein_name;
				title = t.title;
				kind = t.kind;
				competitionType = t.competition_type;
				dateFrom = t.date_from;
				dateTo = t.date_to !== t.date_from ? t.date_to : '';
				// gespeicherten Wert behalten, bis der berechnete Wert feststeht
				sportYear = t.sport_year;
				sportYearManual = true;
				deadline = t.registration_deadline;
				location = t.location;
				forwardingEnabled = t.forwarding_enabled;
				forwardingTarget = t.forwarding_target;
				allowMultipleStarts = t.allow_multiple_starts;
				isPublic = t.is_public;
				requiresDocument = t.requires_document;
				documentHint = t.document_hint;
				feeEnabled = t.fee_enabled;
				feeOnSite = t.fee_on_site;
				loadFees(t);
				excludedClassIds = t.excluded_class_ids;
				customClasses = t.custom_classes;
				value1Label = t.value1_label;
				value1Type = t.value1_type;
				value2Enabled = t.value2_enabled;
				value2Label = t.value2_label;
				value2Type = t.value2_type || 'TIME';
				status = savedStatus = t.status;
				extraction = t.extraction;
				pdfFilename = t.announcement_filename;
				if (t.has_announcement) {
					const blob = await tournamentsApi.getAnnouncement(auth.accessToken!, t.id);
					setPdfUrl(URL.createObjectURL(blob));
				}
			}
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	}

	/** Übernimmt die erkannten Werte ins Formular (nur Felder mit Vorschlag). */
	function applySuggestions(ex: Extraction) {
		const filled: string[] = [];
		if (ex.title) {
			title = ex.title.slice(0, 200);
			filled.push('title');
		}
		kind = ex.kind;
		if (ex.sources.kind) filled.push('kind');
		if (ex.competition_type) {
			competitionType = ex.competition_type;
			filled.push('competition_type');
		}
		if (ex.date_from) {
			dateFrom = ex.date_from;
			dateTo = ex.date_to && ex.date_to !== ex.date_from ? ex.date_to : '';
			filled.push('date');
		}
		if (ex.registration_deadline) {
			deadline = ex.registration_deadline;
			filled.push('registration_deadline');
		}
		if (ex.location) {
			location = ex.location;
			filled.push('location');
		}
		if (ex.kind === 'VEREINSMEISTERSCHAFT') {
			forwardingEnabled = true;
			isPublic = false;
		}
		prefilled = new Set(filled);
	}

	function checkFile(file: File): boolean {
		if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
			toasts.error($_('turniere.pdf_error_type'));
			return false;
		}
		if (file.size > PDF_MAX_BYTES) {
			toasts.error($_('turniere.pdf_error_size'));
			return false;
		}
		return true;
	}

	async function handleFile(file: File | undefined) {
		if (fileInput) fileInput.value = '';
		if (!file || !checkFile(file)) return;

		if (isNew) {
			pdfFile = file;
			pdfFilename = file.name;
			setPdfUrl(URL.createObjectURL(file));
			reading = true;
			try {
				extraction = await tournamentsApi.extract(auth.accessToken!, file);
				applySuggestions(extraction);
				if (!extraction.has_text) toasts.warning($_('turniere.pdf_no_text'));
			} catch (e) {
				toastFromError(e);
			} finally {
				reading = false;
			}
		} else {
			// Bestehendes Turnier: PDF sofort speichern; Vorschläge nur auf Wunsch übernehmen.
			uploading = true;
			try {
				const t = await tournamentsApi.uploadAnnouncement(auth.accessToken!, tournamentId!, file);
				extraction = t.extraction;
				pdfFilename = t.announcement_filename;
				setPdfUrl(URL.createObjectURL(file));
				prefilled = new Set();
				toasts.success($_('turniere.pdf_uploaded'));
			} catch (e) {
				toastFromError(e);
			} finally {
				uploading = false;
			}
		}
	}

	async function removePdf() {
		if (!isNew) {
			uploading = true;
			try {
				await tournamentsApi.deleteAnnouncement(auth.accessToken!, tournamentId!);
				toasts.success($_('turniere.pdf_removed'));
			} catch (e) {
				toastFromError(e);
				return;
			} finally {
				uploading = false;
			}
		}
		pdfFile = null;
		pdfFilename = '';
		extraction = null;
		prefilled = new Set();
		setPdfUrl(null);
	}

	function onDrop(e: DragEvent) {
		e.preventDefault();
		dragOver = false;
		handleFile(e.dataTransfer?.files?.[0]);
	}

	// Sportjahr bei jeder Änderung des Termins neu ermitteln
	$effect(() => {
		const day = dateFrom;
		if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) {
			sportYearAuto = null;
			return;
		}
		masterdataApi
			.sportYear(day)
			.then((s) => {
				if (day !== dateFrom) return;
				sportYearAuto = s.sport_year;
				if (!sportYearManual) sportYear = s.sport_year;
				else if (sportYear === s.sport_year) sportYearManual = false;
			})
			.catch(() => (sportYearAuto = null));
	});

	function onKindChange() {
		if (kind === 'VEREINSMEISTERSCHAFT') {
			forwardingEnabled = true;
			// Vereinsmeisterschaften sind meist intern; beim Anlegen nicht öffentlich vorbelegen
			if (isNew) isPublic = false;
		}
	}

	function fmtDate(iso: string): string {
		return new Date(`${iso}T00:00`).toLocaleDateString($locale ?? 'de');
	}

	// ── Speichern ────────────────────────────────────────────────────────────
	const formValid = $derived(
		!!(title.trim() && competitionType && dateFrom && deadline && location.trim() && vereinId) &&
			(!value2Enabled || !!value2Label.trim())
	);

	function formData(): TournamentData {
		return {
			title: title.trim(),
			kind,
			competition_type: competitionType as CompetitionType,
			date_from: dateFrom,
			date_to: dateTo || null,
			sport_year: sportYear,
			registration_deadline: deadline,
			location: location.trim(),
			forwarding_enabled: forwardingEnabled,
			forwarding_target: forwardingEnabled ? forwardingTarget.trim() : '',
			allow_multiple_starts: allowMultipleStarts,
			is_public: isPublic,
			requires_document: requiresDocument,
			document_hint: requiresDocument ? documentHint.trim() : '',
			fee_enabled: feeEnabled,
			fee_on_site: feeEnabled && feeOnSite,
			...feePayload(),
			excluded_class_ids: excludedClassIds,
			custom_classes: customClasses.map((c) => ({
				id: c.id,
				name: c.name,
				base_class_ids: c.base_class_ids,
				distance_label: c.distance_label,
				face: c.face,
				peg: c.peg,
				forwarding_allowed: c.forwarding_allowed
			})),
			value1_label: value1Label.trim(),
			value1_type: value1Type,
			value2_enabled: value2Enabled,
			value2_label: value2Enabled ? value2Label.trim() : '',
			value2_type: value2Enabled ? value2Type : null
		};
	}

	async function save() {
		saving = true;
		try {
			if (isNew) {
				const t = await tournamentsApi.create(auth.accessToken!, {
					...formData(),
					verein_id: vereinId!
				});
				if (pdfFile) {
					try {
						await tournamentsApi.uploadAnnouncement(auth.accessToken!, t.id, pdfFile);
					} catch (e) {
						// Turnier ist angelegt; PDF kann auf der Bearbeiten-Seite erneut hochgeladen werden.
						toastFromError(e);
						goto(`/verwaltung/turniere/${t.id}`);
						return;
					}
				}
				toasts.success($_('turniere.created'));
				goto('/verwaltung/turniere');
			} else {
				const t = await tournamentsApi.update(auth.accessToken!, tournamentId!, {
					...formData(),
					status
				});
				savedStatus = t.status;
				// IDs neuer eigener Klassen übernehmen; Vorlagen wurden dabei aktualisiert
				customClasses = t.custom_classes;
				classTemplates = await tournamentsApi.classTemplates(auth.accessToken!, t.verein_id);
				toasts.success($_('turniere.saved'));
			}
		} catch (e) {
			toastFromError(e);
		} finally {
			saving = false;
		}
	}

	const busy = $derived(reading || uploading);

	const statusColor: Record<string, string> = {
		ENTWURF: 'secondary',
		VEROEFFENTLICHT: 'success',
		ERGEBNISSE_FREIGEGEBEN: 'primary',
		ABGESAGT: 'danger'
	};
	let savedStatus = $state<TournamentStatus>('ENTWURF');
	let changingStatus = $state(false);

	/** Status direkt umschalten (ohne die übrigen Formularänderungen zu speichern). */
	async function setStatus(next: TournamentStatus) {
		changingStatus = true;
		try {
			const t = await tournamentsApi.update(auth.accessToken!, tournamentId!, { status: next });
			status = savedStatus = t.status;
			toasts.success($_(`turniere.status_changed_${next}`));
		} catch (e) {
			toastFromError(e);
		} finally {
			changingStatus = false;
		}
	}
</script>

{#snippet sourceHint(field: string)}
	{#if prefilled.has(field) && extraction?.sources[field]}
		<div class="form-text text-info-emphasis">
			<Icon name="file-earmark-text" class="me-1" />{$_('turniere.source')}: „{extraction.sources[
				field
			]}“
		</div>
	{/if}
{/snippet}

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('verwaltung.title'), href: '/verwaltung' },
			{ label: $_('turniere.title'), href: '/verwaltung/turniere' },
			{ label: isNew ? $_('turniere.new') : title || $_('turniere.edit_title') }
		]}
	/>
	<div class="d-flex flex-wrap align-items-center gap-2 mb-3">
		<h1 class="h3 mb-0 me-auto">{isNew ? $_('turniere.new') : $_('turniere.edit_title')}</h1>
		{#if !isNew && !loading}
			<Badge color={statusColor[savedStatus] ?? 'secondary'} class="fs-6">
				{$_(`turniere.statuses.${savedStatus}`)}
			</Badge>
			<Button
				color="outline-secondary"
				size="sm"
				href="/verwaltung/turniere/{tournamentId}/teilnehmer"
			>
				<Icon name="people" class="me-1" />{$_('teilnehmer.title')}
			</Button>
			<Button
				color="outline-secondary"
				size="sm"
				href="/verwaltung/turniere/{tournamentId}/mailtexte"
			>
				<Icon name="envelope" class="me-1" />{$_('mailtexte.title')}
			</Button>
			{#if savedStatus === 'ENTWURF'}
				<Button
					color="success"
					size="sm"
					disabled={changingStatus}
					onclick={() => setStatus('VEROEFFENTLICHT')}
				>
					<Icon name="megaphone" class="me-1" />{$_('turniere.publish')}
				</Button>
			{:else if savedStatus === 'VEROEFFENTLICHT'}
				<Button
					color="outline-secondary"
					size="sm"
					disabled={changingStatus}
					onclick={() => setStatus('ENTWURF')}
				>
					<Icon name="eye-slash" class="me-1" />{$_('turniere.unpublish')}
				</Button>
			{/if}
		{/if}
	</div>
	{#if !isNew && !loading && savedStatus === 'ENTWURF'}
		<Alert color="secondary" class="small py-2">
			<Icon name="info-circle" class="me-1" />{$_('turniere.draft_hint')}
		</Alert>
	{/if}

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else}
		<Row class="g-4">
			<!-- ── Ausschreibung (PDF) ──────────────────────────────────────── -->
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
										color="outline-secondary"
										size="sm"
										disabled={busy}
										onclick={() => fileInput?.click()}
										title={$_('turniere.pdf_replace')}
									>
										<Icon name="arrow-repeat" />
									</Button>
									<Button
										color="outline-danger"
										size="sm"
										disabled={busy}
										onclick={removePdf}
										title={$_('turniere.pdf_remove')}
									>
										<Icon name="trash" />
									</Button>
								</div>
							{/if}
						</CardHeader>
						<CardBody>
							<input
								bind:this={fileInput}
								type="file"
								accept="application/pdf,.pdf"
								class="d-none"
								onchange={(e) => handleFile((e.target as HTMLInputElement).files?.[0])}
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
								<PdfViewer
									url={pdfUrl}
									title={pdfFilename || $_('turniere.section_announcement')}
								/>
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
										{isNew ? $_('turniere.pdf_drop_hint') : $_('turniere.pdf_none')}
									</div>
								</div>
							{/if}
						</CardBody>
					</Card>
				</div>
			</Col>

			<!-- ── Formular ─────────────────────────────────────────────────── -->
			<Col lg="6">
				{#if !isNew && savedStatus === 'VEROEFFENTLICHT' && browser}
					<RegistrationLink
						url={`${window.location.origin}/turniere/${tournamentId}/anmelden`}
						{title}
					/>
				{/if}
				{#if extraction && (prefilled.size > 0 || extraction.warnings.length > 0)}
					<Alert color="info" class="small">
						{#if prefilled.size > 0}
							<div><Icon name="magic" class="me-1" />{$_('turniere.prefill_info')}</div>
						{/if}
						{#each extraction.warnings as w (w)}
							<div class="mt-1"><Icon name="exclamation-triangle" class="me-1" />{w}</div>
						{/each}
					</Alert>
				{/if}
				{#if !isNew && extraction?.has_text && prefilled.size === 0}
					<Button
						color="outline-info"
						size="sm"
						class="mb-3"
						onclick={() => {
							applySuggestions(extraction!);
							toasts.info($_('turniere.prefill_applied'));
						}}
					>
						<Icon name="magic" class="me-1" />{$_('turniere.prefill_apply')}
					</Button>
				{/if}

				<Form
					onsubmit={(e) => {
						e.preventDefault();
						save();
					}}
				>
					<Card class="mb-4">
						<CardHeader class="fw-semibold">
							<Icon name="trophy" class="me-1" />{$_('turniere.section_data')}
						</CardHeader>
						<CardBody>
							{#if isNew && vereine.length > 1}
								<FormGroup>
									<Label for="verein">{$_('turniere.verein')} *</Label>
									<Input id="verein" type="select" bind:value={vereinId} required>
										{#each vereine as v (v.id)}
											<option value={v.id}>{v.name}</option>
										{/each}
									</Input>
								</FormGroup>
							{:else}
								<p class="small text-muted mb-3">
									{$_('turniere.verein')}: <strong>{isNew ? vereine[0]?.name : vereinName}</strong>
								</p>
							{/if}

							<FormGroup>
								<Label for="title">{$_('turniere.name')} *</Label>
								<Input
									id="title"
									type="text"
									bind:value={title}
									required
									maxlength={200}
									class={prefilled.has('title') ? 'border-info' : ''}
								/>
								{@render sourceHint('title')}
							</FormGroup>

							<Row>
								<Col sm="6">
									<FormGroup>
										<Label for="kind">{$_('turniere.kind')} *</Label>
										<Input
											id="kind"
											type="select"
											bind:value={kind}
											onchange={onKindChange}
											class={prefilled.has('kind') ? 'border-info' : ''}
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
											type="select"
											bind:value={competitionType}
											required
											class={prefilled.has('competition_type') ? 'border-info' : ''}
										>
											<option value="" disabled>–</option>
											{#each COMPETITION_TYPES as c (c)}
												<option value={c}>{$_(`turniere.competition_types.${c}`)}</option>
											{/each}
										</Input>
									</FormGroup>
								</Col>
							</Row>
							{#if kind === 'LIGA'}
								<div class="form-text mt-n2 mb-3">{$_('turniere.kind_hint_liga')}</div>
							{:else if kind === 'VEREINSMEISTERSCHAFT'}
								<div class="form-text mt-n2 mb-3">{$_('turniere.kind_hint_vm')}</div>
							{/if}

							<Row>
								<Col sm="6">
									<FormGroup>
										<Label for="date_from">{$_('turniere.date_from')} *</Label>
										<Input
											id="date_from"
											type="date"
											bind:value={dateFrom}
											required
											class={prefilled.has('date') ? 'border-info' : ''}
										/>
									</FormGroup>
								</Col>
								<Col sm="6">
									<FormGroup>
										<Label for="date_to">{$_('turniere.date_to')}</Label>
										<Input
											id="date_to"
											type="date"
											bind:value={dateTo}
											min={dateFrom}
											class={prefilled.has('date') ? 'border-info' : ''}
										/>
									</FormGroup>
								</Col>
							</Row>
							<div class="mt-n2 mb-3">
								<div class="form-text">{$_('turniere.date_to_hint')}</div>
								{@render sourceHint('date')}
								{#if prefilled.has('date') && extraction?.additional_dates.length}
									<div class="form-text">
										{$_('turniere.additional_dates', {
											values: { dates: extraction.additional_dates.map(fmtDate).join(', ') }
										})}
									</div>
								{/if}
							</div>

							{#if sportYearAuto}
								<FormGroup>
									<Label for="sport_year">{$_('turniere.sport_year')} *</Label>
									<div class="d-flex gap-2 align-items-center">
										<Input
											id="sport_year"
											type="select"
											bind:value={sportYear}
											onchange={() => (sportYearManual = sportYear !== sportYearAuto)}
											class="w-auto"
										>
											{#each [sportYearAuto - 1, sportYearAuto, sportYearAuto + 1] as y (y)}
												<option value={y}>
													{y}{y === sportYearAuto ? ` (${$_('turniere.sport_year_auto')})` : ''}
												</option>
											{/each}
										</Input>
										{#if sportYear !== sportYearAuto}
											<Button
												color="link"
												size="sm"
												onclick={() => {
													sportYear = sportYearAuto;
													sportYearManual = false;
												}}
											>
												{$_('turniere.sport_year_reset', { values: { year: sportYearAuto } })}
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
									type="date"
									bind:value={deadline}
									required
									class={prefilled.has('registration_deadline') ? 'border-info' : ''}
								/>
								<div class="form-text">{$_('turniere.registration_deadline_hint')}</div>
								{@render sourceHint('registration_deadline')}
							</FormGroup>

							<FormGroup>
								<Label for="location">{$_('turniere.location')} *</Label>
								<Input
									id="location"
									type="textarea"
									rows={2}
									bind:value={location}
									required
									maxlength={1000}
									class={prefilled.has('location') ? 'border-info' : ''}
								/>
								{@render sourceHint('location')}
							</FormGroup>

							{#if !isNew}
								<FormGroup class="mb-0">
									<Label for="status">{$_('turniere.status')}</Label>
									<Input id="status" type="select" bind:value={status}>
										{#if !EDITABLE_STATUS.includes(status)}
											<option value={status} disabled>{$_(`turniere.statuses.${status}`)}</option>
										{/if}
										{#each EDITABLE_STATUS as s (s)}
											<option value={s}>{$_(`turniere.statuses.${s}`)}</option>
										{/each}
									</Input>
									<div class="form-text">{$_('turniere.status_hint')}</div>
								</FormGroup>
							{/if}
						</CardBody>
					</Card>

					<Card class="mb-4">
						<CardHeader class="fw-semibold">
							<Icon name="sliders" class="me-1" />{$_('turniere.section_options')}
						</CardHeader>
						<CardBody>
							<FormGroup>
								<Input
									id="is_public"
									type="switch"
									bind:checked={isPublic}
									label={$_('turniere.is_public')}
								/>
								<div class="form-text">{$_('turniere.is_public_hint')}</div>
							</FormGroup>
							<FormGroup>
								<Input
									id="forwarding_enabled"
									type="switch"
									bind:checked={forwardingEnabled}
									label={$_('turniere.forwarding_enabled')}
								/>
								<div class="form-text">{$_('turniere.forwarding_enabled_hint')}</div>
							</FormGroup>
							{#if forwardingEnabled}
								<FormGroup>
									<Label for="forwarding_target">{$_('turniere.forwarding_target')}</Label>
									<Input
										id="forwarding_target"
										type="text"
										bind:value={forwardingTarget}
										maxlength={100}
										placeholder={$_('turniere.forwarding_target_placeholder')}
									/>
								</FormGroup>
							{/if}
							<FormGroup class="mb-0">
								<Input
									id="allow_multiple_starts"
									type="switch"
									bind:checked={allowMultipleStarts}
									label={$_('turniere.allow_multiple_starts')}
								/>
							</FormGroup>
						</CardBody>
					</Card>

					<Card class="mb-4">
						<CardHeader class="fw-semibold">
							<Icon name="list-check" class="me-1" />{$_('turniere.section_classes')}
						</CardHeader>
						<CardBody>
							<TournamentClasses
								classes={classList}
								bind:excluded={excludedClassIds}
								bind:customs={customClasses}
								templates={classTemplates}
								usesPeg={competitionType === 'FELD' || competitionType === '3D'}
								{forwardingEnabled}
								onDeleteTemplate={deleteTemplate}
							/>
						</CardBody>
					</Card>

					<Card class="mb-4">
						<CardHeader class="fw-semibold">
							<Icon name="clipboard-check" class="me-1" />{$_('turniere.section_requirements')}
						</CardHeader>
						<CardBody>
							<div class="form-text mt-0 mb-3">{$_('turniere.requirements_hint')}</div>
							<FormGroup>
								<Input
									id="requires_document"
									type="switch"
									bind:checked={requiresDocument}
									label={$_('turniere.requires_document')}
								/>
								<div class="form-text">{$_('turniere.requires_document_hint')}</div>
							</FormGroup>
							{#if requiresDocument}
								<FormGroup>
									<Label for="document_hint">{$_('turniere.document_hint')}</Label>
									<Input
										id="document_hint"
										type="text"
										bind:value={documentHint}
										maxlength={300}
										placeholder={$_('turniere.document_hint_placeholder')}
									/>
								</FormGroup>
							{/if}
							<FormGroup>
								<Input
									id="fee_enabled"
									type="switch"
									bind:checked={feeEnabled}
									label={$_('turniere.fee_enabled')}
								/>
							</FormGroup>
							{#if feeEnabled}
								<FormGroup>
									<Input
										id="fee_on_site"
										type="checkbox"
										bind:checked={feeOnSite}
										label={$_('turniere.fee_on_site')}
									/>
									<div class="form-text">
										{feeOnSite ? $_('turniere.fee_on_site_hint') : $_('turniere.fee_transfer_hint')}
									</div>
								</FormGroup>
								<FormGroup>
									<Input
										id="use_affiliations"
										type="checkbox"
										checked={useAffiliations}
										onchange={(e) => toggleAffiliations((e.target as HTMLInputElement).checked)}
										label={$_('turniere.use_affiliations')}
									/>
								</FormGroup>
								<Table size="sm" class="align-middle mb-2">
									<thead>
										<tr>
											{#if useAffiliations}<th>{$_('turniere.affiliation')}</th>{/if}
											<th>{$_('turniere.fee_youth')} (€)</th>
											<th>{$_('turniere.fee_adult')} (€)</th>
											{#if useAffiliations}<th></th>{/if}
										</tr>
									</thead>
									<tbody>
										{#each feeRows as row, i (i)}
											<tr>
												{#if useAffiliations}
													<td>
														<Input
															bsSize="sm"
															bind:value={row.name}
															maxlength={60}
															required
															aria-label={$_('turniere.affiliation')}
														/>
													</td>
												{/if}
												<td>
													<Input
														bsSize="sm"
														type="number"
														min={0}
														step={0.5}
														bind:value={row.youth}
														aria-label={$_('turniere.fee_youth')}
													/>
												</td>
												<td>
													<Input
														bsSize="sm"
														type="number"
														min={0}
														step={0.5}
														bind:value={row.adult}
														aria-label={$_('turniere.fee_adult')}
													/>
												</td>
												{#if useAffiliations}
													<td class="text-end">
														<Button
															size="sm"
															color="outline-danger"
															disabled={feeRows.length <= 1}
															onclick={() => (feeRows = feeRows.filter((_, j) => j !== i))}
															title={$_('turniere.affiliation_remove')}
														>
															<Icon name="trash" />
														</Button>
													</td>
												{/if}
											</tr>
										{/each}
									</tbody>
								</Table>
								{#if useAffiliations}
									<Button
										size="sm"
										color="outline-secondary"
										disabled={feeRows.length >= 10}
										onclick={() => (feeRows = [...feeRows, { name: '', youth: null, adult: null }])}
									>
										<Icon name="plus-lg" class="me-1" />{$_('turniere.affiliation_add')}
									</Button>
								{/if}
								<div class="form-text">{$_('turniere.fee_groups_hint')}</div>
							{/if}
						</CardBody>
					</Card>

					{#if kind !== 'LIGA'}
						<Card class="mb-4">
							<CardHeader class="fw-semibold">
								<Icon name="123" class="me-1" />{$_('turniere.section_values')}
							</CardHeader>
							<CardBody>
								<Row>
									<Col sm="6">
										<FormGroup>
											<Label for="value1_label">{$_('turniere.value1_label')} *</Label>
											<Input
												id="value1_label"
												type="text"
												bind:value={value1Label}
												required
												maxlength={30}
											/>
										</FormGroup>
									</Col>
									<Col sm="6">
										<FormGroup>
											<Label for="value1_type">{$_('turniere.value_type')}</Label>
											<Input id="value1_type" type="select" bind:value={value1Type}>
												{#each VALUE_TYPES as v (v)}
													<option value={v}>{$_(`turniere.value_types.${v}`)}</option>
												{/each}
											</Input>
										</FormGroup>
									</Col>
								</Row>
								<FormGroup>
									<Input
										id="value2_enabled"
										type="switch"
										bind:checked={value2Enabled}
										label={$_('turniere.value2_enabled')}
									/>
								</FormGroup>
								{#if value2Enabled}
									<Row>
										<Col sm="6">
											<FormGroup class="mb-0">
												<Label for="value2_label">{$_('turniere.value2_label')} *</Label>
												<Input
													id="value2_label"
													type="text"
													bind:value={value2Label}
													required
													maxlength={30}
												/>
											</FormGroup>
										</Col>
										<Col sm="6">
											<FormGroup class="mb-0">
												<Label for="value2_type">{$_('turniere.value_type')}</Label>
												<Input id="value2_type" type="select" bind:value={value2Type}>
													{#each VALUE_TYPES as v (v)}
														<option value={v}>{$_(`turniere.value_types.${v}`)}</option>
													{/each}
												</Input>
											</FormGroup>
										</Col>
									</Row>
								{/if}
							</CardBody>
						</Card>
					{/if}

					<FormFooter
						{saving}
						disabled={!formValid || busy}
						cancelHref="/verwaltung/turniere"
						saveLabel={$_('turniere.save')}
						savingLabel={$_('turniere.saving')}
						cancelLabel={$_('turniere.cancel')}
					/>
				</Form>
			</Col>
		</Row>
	{/if}
</Container>

<style>
	.dropzone {
		border: 2px dashed;
		cursor: pointer;
	}
</style>
