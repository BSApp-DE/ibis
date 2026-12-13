<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/stores/auth.svelte';
	import { tournamentsApi, type Tournament } from '$lib/api/tournaments';
	import { participantsApi, type Participant } from '$lib/api/registrations';
	import { toastFromError, toasts } from '$lib/stores/toast.svelte';
	import { fmtEuro, registrationState } from '$lib/requirements';
	import ConfirmModal from '$lib/components/ConfirmModal.svelte';
	import LateRegistrationModal from '$lib/components/LateRegistrationModal.svelte';
	import DocumentModal from '$lib/components/DocumentModal.svelte';
	import { onDestroy } from 'svelte';
	import { fmtDate, fmtDateTime, fmtRange } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import {
		Container,
		Spinner,
		Icon,
		Badge,
		Alert,
		FormGroup,
		Input,
		Table,
		Button,
		ButtonGroup,
		Modal,
		ModalHeader,
		ModalBody,
		ModalFooter
	} from '@sveltestrap/sveltestrap';

	// Teilnehmerliste eines Turniers für den Sportleiter (bis Meldeschluss vorläufig).
	const tournamentId = $derived(Number(page.params.id));
	const canView = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.view_tournament'))
	);

	$effect(() => {
		if (auth.initialized && !canView) goto('/');
	});

	let tournament = $state<Tournament | null>(null);
	let participants = $state<Participant[]>([]);
	let loading = $state(true);
	let showCancelled = $state(false);
	// „zu prüfen“: Schießzettel ungeprüft oder Zahlung offen (Link aus der Erinnerungsmail: ?pruefen=1)
	let onlyReview = $state(page.url.searchParams.get('pruefen') === '1');
	const canChange = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.change_tournament'))
	);

	const rows = $derived(
		participants.filter((p) =>
			onlyReview ? p.needs_review : showCancelled || p.status === 'AKTIV'
		)
	);
	const reviewCount = $derived(participants.filter((p) => p.needs_review).length);
	const hasRequirements = $derived(
		!!tournament && (tournament.requires_document || tournament.fee_enabled)
	);
	const activeCount = $derived(participants.filter((p) => p.status === 'AKTIV').length);
	const mismatchCount = $derived(
		participants.filter((p) => p.status === 'AKTIV' && p.data_mismatch).length
	);

	let search = $state('');
	const filtered = $derived.by(() => {
		const q = search.trim().toLowerCase();
		if (!q) return rows;
		return rows.filter((p) =>
			[
				nameOf(p),
				p.club_name,
				p.member_no,
				p.registrant_email ?? '',
				p.reference,
				p.affiliation_name
			]
				.join(' ')
				.toLowerCase()
				.includes(q)
		);
	});

	// Gruppen in der vom Backend gelieferten Reihenfolge: Entfernung (kurz zuerst) → Auflage bzw. Pflock;
	// innerhalb einer Gruppe nach Altersklasse, Klasse und Name sortiert.
	interface Group {
		key: string;
		distance: string;
		face: string;
		peg: string;
		rows: Participant[];
	}
	const groups = $derived.by(() => {
		const out: Group[] = [];
		for (const p of filtered) {
			const last = out[out.length - 1];
			if (last && last.key === p.group) last.rows.push(p);
			else
				out.push({ key: p.group, distance: p.distance_label, face: p.face, peg: p.peg, rows: [p] });
		}
		return out;
	});
	const COLS = $derived(hasRequirements ? 9 : 8);

	function nameOf(p: Participant) {
		return `${p.last_name}, ${p.first_name}`;
	}

	let loadedFor = 0;
	$effect(() => {
		if (auth.initialized && canView && tournamentId && loadedFor !== tournamentId) {
			loadedFor = tournamentId;
			load();
		}
	});

	// Prüfaktionen: Antwort ersetzt die Zeile (Gruppierung bleibt erhalten)
	let busy = $state<number | null>(null);
	async function act(row: Participant, fn: () => Promise<Participant>, message: string) {
		busy = row.id;
		try {
			const updated = await fn();
			participants = participants.map((p) => (p.id === updated.id ? updated : p));
			if (docView?.row.id === updated.id) docView = { ...docView, row: updated };
			toasts.success(message);
			return true;
		} catch (e) {
			toastFromError(e);
			return false;
		} finally {
			busy = null;
		}
	}
	const token = () => auth.accessToken!;

	const accept = (row: Participant) =>
		act(
			row,
			() => participantsApi.acceptDocument(tournamentId, row.id, token()),
			$_('teilnehmer.doc_accepted')
		);
	const confirmPayment = (row: Participant) =>
		act(
			row,
			() => participantsApi.confirmPayment(tournamentId, row.id, token()),
			$_('teilnehmer.payment_confirmed')
		);
	const revokePayment = (row: Participant) =>
		act(
			row,
			() => participantsApi.revokePayment(tournamentId, row.id, token()),
			$_('teilnehmer.payment_revoked')
		);

	// Storno durch den Sportleiter (auch nach dem Meldeschluss)
	let cancelTarget = $state<Participant | null>(null);
	async function submitCancel() {
		const row = cancelTarget;
		if (!row) return;
		await act(
			row,
			() => participantsApi.cancel(tournamentId, row.id, token()),
			$_('teilnehmer.cancelled')
		);
		cancelTarget = null;
	}

	// Nachmeldung: Liste neu laden, damit die Reihenfolge stimmt
	let entryOpen = $state(false);
	async function entered(p: Participant) {
		entryOpen = false;
		toasts.success(
			$_('teilnehmer.entered', { values: { name: nameOf(p), reference: p.reference } })
		);
		try {
			participants = await participantsApi.list(tournamentId, token());
		} catch (e) {
			toastFromError(e);
		}
	}

	let exporting = $state(false);
	async function exportXlsx() {
		exporting = true;
		try {
			const url = URL.createObjectURL(await participantsApi.exportXlsx(tournamentId, token()));
			const a = document.createElement('a');
			a.href = url;
			a.download = `${$_('teilnehmer.title')} ${tournament?.title ?? ''}`.trim() + '.xlsx';
			a.click();
			setTimeout(() => URL.revokeObjectURL(url), 10_000);
		} catch (e) {
			toastFromError(e);
		} finally {
			exporting = false;
		}
	}

	let rejectTarget = $state<Participant | null>(null);
	let rejectReason = $state('');
	function openReject(row: Participant) {
		rejectTarget = row;
		rejectReason = '';
	}
	async function submitReject() {
		const row = rejectTarget;
		if (!row || rejectReason.trim().length < 3) return;
		const ok = await act(
			row,
			() => participantsApi.rejectDocument(tournamentId, row.id, rejectReason.trim(), token()),
			$_('teilnehmer.doc_rejected')
		);
		if (ok) rejectTarget = null;
	}

	let docView = $state<{ row: Participant; url: string | null } | null>(null);
	async function showDocument(row: Participant) {
		docView = { row, url: null };
		try {
			const blob = await participantsApi.document(tournamentId, row.id, token());
			if (docView?.row.id === row.id)
				docView = { row: docView.row, url: URL.createObjectURL(blob) };
		} catch (e) {
			docView = null;
			toastFromError(e);
		}
	}
	function closeDocument() {
		if (docView?.url) URL.revokeObjectURL(docView.url);
		docView = null;
	}
	onDestroy(closeDocument);

	const docColor: Record<string, string> = {
		OFFEN: 'warning',
		AKZEPTIERT: 'success',
		ABGELEHNT: 'danger'
	};

	async function load() {
		loading = true;
		try {
			[tournament, participants] = await Promise.all([
				tournamentsApi.get(auth.accessToken!, tournamentId),
				participantsApi.list(tournamentId, auth.accessToken!)
			]);
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	}
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('verwaltung.title'), href: '/verwaltung' },
			{ label: $_('turniere.title'), href: '/verwaltung/turniere' },
			{ label: tournament?.title ?? '…', href: `/verwaltung/turniere/${tournamentId}` },
			{ label: $_('teilnehmer.title') }
		]}
	/>
	<PageHeader title={$_('teilnehmer.title')} />

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if tournament}
		<div class="text-muted mb-3">
			{tournament.title} · {fmtRange(tournament.date_from, tournament.date_to, $locale)} ·
			{$_('turniere.registration_deadline')}: {fmtDate(tournament.registration_deadline, $locale)}
			· <strong>{$_('teilnehmer.count', { values: { count: activeCount } })}</strong>
		</div>
		<div class="d-flex flex-wrap gap-2 mb-3">
			{#if canChange && tournament.status === 'VEROEFFENTLICHT'}
				<Button color="primary" size="sm" onclick={() => (entryOpen = true)}>
					<Icon name="person-plus" class="me-1" />{$_('teilnehmer.entry')}
				</Button>
			{/if}
			<Button
				color="outline-primary"
				size="sm"
				disabled={exporting || activeCount === 0}
				onclick={exportXlsx}
			>
				{#if exporting}<Spinner size="sm" class="me-1" />{:else}<Icon
						name="file-earmark-excel"
						class="me-1"
					/>{/if}{$_('teilnehmer.export')}
			</Button>
		</div>
		{#if mismatchCount > 0}
			<Alert color="warning" class="small">
				<Icon name="exclamation-triangle" class="me-1" />{$_('teilnehmer.mismatch_hint', {
					values: { count: mismatchCount }
				})}
			</Alert>
		{/if}
		{#if reviewCount > 0 && !onlyReview}
			<Alert color="info" class="small">
				<Icon name="clipboard-check" class="me-1" />{$_('teilnehmer.review_hint', {
					values: { count: reviewCount }
				})}
			</Alert>
		{/if}
		<div class="d-flex flex-wrap gap-3 mb-2">
			{#if hasRequirements}
				<FormGroup check class="mb-0">
					<Input
						id="only-review"
						type="checkbox"
						bind:checked={onlyReview}
						label={`${$_('teilnehmer.only_review')} (${reviewCount})`}
					/>
				</FormGroup>
			{/if}
			<FormGroup check class="mb-0">
				<Input
					id="show-cancelled"
					type="checkbox"
					disabled={onlyReview}
					bind:checked={showCancelled}
					label={$_('teilnehmer.show_cancelled')}
				/>
			</FormGroup>
		</div>
		{#if rows.length === 0}
			<Alert color="secondary"
				>{onlyReview ? $_('teilnehmer.empty_review') : $_('teilnehmer.empty')}</Alert
			>
		{:else}
			<Input
				type="search"
				bsSize="sm"
				class="mb-2"
				style="max-width: 320px"
				placeholder={$_('teilnehmer.search')}
				bind:value={search}
			/>
			<Table responsive hover size="sm" class="align-middle">
				<thead>
					<tr>
						<th>{$_('teilnehmer.col_name')}</th>
						<th>{$_('melder.birth_year')}</th>
						<th>{$_('anmeldung.class')}</th>
						<th>{$_('melder.club')}</th>
						<th>{$_('melder.member_no')}</th>
						<th>{$_('teilnehmer.col_registrant')}</th>
						<th>{$_('teilnehmer.col_created')}</th>
						<th>{$_('melder.registration_no')}</th>
						{#if hasRequirements}<th>{$_('teilnehmer.col_requirements')}</th>{/if}
					</tr>
				</thead>
				<tbody>
					{#each groups as g, gi (`${g.key}-${gi}`)}
						<tr class="table-light">
							<th colspan={COLS} class="pt-3">
								<Icon name="bullseye" class="me-1" />
								{#if g.distance}
									{g.distance}
									{#if g.face}· {$_('teilnehmer.face')} {g.face}{/if}
									{#if g.peg}· {$_('teilnehmer.peg')} {g.peg}{/if}
								{:else}
									{$_('teilnehmer.no_setup')}
								{/if}
								<span class="text-muted fw-normal ms-2">
									{$_('teilnehmer.group_count', { values: { count: g.rows.length } })}
								</span>
							</th>
						</tr>
						{#each g.rows as row (row.id)}
							<tr class:text-muted={row.status !== 'AKTIV'}>
								<td>
									<span class:text-decoration-line-through={row.status !== 'AKTIV'}>
										{nameOf(row)}
									</span>
									{#if row.data_mismatch}
										<Icon
											name="exclamation-triangle-fill"
											class="text-warning ms-1"
											title={$_('teilnehmer.mismatch')}
										/>
									{/if}
									{#if row.possible_duplicate}
										<Badge
											color="warning"
											class="text-dark ms-1"
											title={$_('teilnehmer.duplicate_hint')}
										>
											{$_('teilnehmer.duplicate')}
										</Badge>
									{/if}
									<span class="text-muted small ms-1">{row.gender}</span>
								</td>
								<td>{row.birth_year}</td>
								<td>
									{#if row.custom_class_name}
										<span class="fw-semibold">{row.custom_class_name}</span>
										<span class="text-muted small d-block">
											{$_('teilnehmer.custom_base', {
												values: {
													cls: `${row.competition_class_number} ${row.competition_class_name}`
												}
											})}
										</span>
									{:else}
										{row.competition_class_number}
										{row.competition_class_name}
									{/if}
									{#if row.merged_into}
										<span class="text-muted small">
											({$_('teilnehmer.merged_into', { values: { number: row.merged_into } })})
										</span>
									{/if}
									{#if row.is_promoted}
										<Badge color="info" class="ms-1">{$_('anmeldung.promoted')}</Badge>
									{/if}
									{#if row.forwarding_requested}
										<Badge color="secondary" class="ms-1">{$_('anmeldung.forwarding')}</Badge>
									{/if}
								</td>
								<td>{row.club_name}</td>
								<td class="text-nowrap">{row.federation_code} {row.member_no}</td>
								<td>{row.registrant_email ?? ''}</td>
								<td class="text-nowrap">{fmtDateTime(row.created_at, $locale)}</td>
								<td class="text-nowrap">
									{row.reference}
									{#if true}
										{@const st = registrationState(row)}
										<Badge
											color={st.color}
											class={`ms-1 ${st.color === 'warning' ? 'text-dark' : ''}`}
											title={row.rejection_reason ?? ''}>{$_(`melder.state_${st.key}`)}</Badge
										>
									{/if}
									{#if canChange && row.status === 'AKTIV' && tournament.status !== 'ERGEBNISSE_FREIGEGEBEN'}
										<Button
											size="sm"
											color="link"
											class="p-0 ms-1 text-danger"
											disabled={busy === row.id}
											title={$_('teilnehmer.cancel')}
											aria-label={$_('teilnehmer.cancel')}
											onclick={() => (cancelTarget = row)}
										>
											<Icon name="x-circle" />
										</Button>
									{/if}
								</td>
								{#if hasRequirements}
									<td class="small">
										{#if row.requires_document && row.status !== 'STORNIERT'}
											<div class="d-flex align-items-center gap-1 flex-wrap mb-1">
												<Icon name="file-earmark-image" />
												{#if row.has_document}
													<Button
														size="sm"
														color="link"
														class="p-0"
														onclick={() => showDocument(row)}
													>
														{$_('teilnehmer.doc_short')}
													</Button>
													<Badge
														color={docColor[row.document_status] ?? 'secondary'}
														class={row.document_status === 'OFFEN' ? 'text-dark' : ''}
														title={row.document_reject_reason ?? ''}
														>{$_(`melder.doc_${row.document_status}`)}</Badge
													>
												{:else}
													<span class="text-danger">{$_('teilnehmer.doc_missing')}</span>
												{/if}
											</div>
										{/if}
										{#if row.fee_amount && row.status !== 'STORNIERT'}
											<div class="d-flex align-items-center gap-1 flex-wrap">
												<Icon name="cash-coin" />
												{fmtEuro(row.fee_amount, $locale)}
												{#if row.affiliation_name}
													<span class="text-muted">({row.affiliation_name})</span>
												{/if}
												{#if Number(row.fee_amount) === 0}
													<Badge color="secondary">{$_('melder.fee_free')}</Badge>
												{:else if row.fee_on_site}
													<Badge color="secondary">{$_('anmeldung.fee_on_site_short')}</Badge>
												{:else if row.payment_confirmed_at}
													<Badge color="success">{$_('teilnehmer.paid')}</Badge>
													{#if canChange && row.status === 'AKTIV'}
														<Button
															size="sm"
															color="link"
															class="p-0 text-muted"
															disabled={busy === row.id}
															title={$_('teilnehmer.payment_revoke')}
															onclick={() => revokePayment(row)}
														>
															<Icon name="arrow-counterclockwise" />
														</Button>
													{/if}
												{:else if canChange && row.status === 'AKTIV'}
													<Button
														size="sm"
														color="outline-success"
														class="py-0"
														disabled={busy === row.id}
														onclick={() => confirmPayment(row)}
													>
														{$_('teilnehmer.payment_confirm')}
													</Button>
												{:else}
													<Badge color="warning" class="text-dark">{$_('teilnehmer.unpaid')}</Badge>
												{/if}
											</div>
										{/if}
									</td>
								{/if}
							</tr>
						{/each}
					{/each}
				</tbody>
			</Table>
		{/if}
	{/if}

	<LateRegistrationModal
		open={entryOpen}
		{tournamentId}
		onClose={() => (entryOpen = false)}
		onEntered={entered}
	/>

	<ConfirmModal
		open={cancelTarget !== null}
		title={$_('teilnehmer.cancel')}
		message={cancelTarget
			? $_('teilnehmer.cancel_message', {
					values: { reference: cancelTarget.reference, name: nameOf(cancelTarget) }
				}) + (cancelTarget.registrant_email ? ` ${$_('teilnehmer.cancel_message_mail')}` : '')
			: ''}
		confirmLabel={$_('teilnehmer.cancel_confirm')}
		confirmIcon="x-circle"
		acknowledge={$_('teilnehmer.cancel_acknowledge')}
		loading={busy !== null}
		onConfirm={submitCancel}
		onCancel={() => (cancelTarget = null)}
	/>

	<DocumentModal
		open={docView !== null}
		url={docView?.url ?? null}
		contentType={docView?.row.document_content_type ?? ''}
		title={docView ? `${nameOf(docView.row)} · ${docView.row.reference}` : ''}
		onClose={closeDocument}
	>
		{#if docView}
			{@const r = docView.row}
			<div class="small text-muted mb-2">
				{r.custom_class_name ?? `${r.competition_class_number} ${r.competition_class_name}`} ·
				{$_('melder.birth_year')}
				{r.birth_year} · {r.club_name} · {r.document_filename}
				<Badge
					color={docColor[r.document_status] ?? 'secondary'}
					class={`ms-1 ${r.document_status === 'OFFEN' ? 'text-dark' : ''}`}
					>{$_(`melder.doc_${r.document_status}`)}</Badge
				>
			</div>
			{#if r.document_reject_reason && r.document_status === 'ABGELEHNT'}
				<Alert color="danger" class="small py-2">
					{$_('melder.document_rejected_reason')}: {r.document_reject_reason}
				</Alert>
			{/if}
		{/if}
		{#snippet footer()}
			{#if docView && canChange && docView.row.status === 'AKTIV'}
				{@const r = docView.row}
				<ButtonGroup>
					{#if r.can_reject_document && r.document_status !== 'ABGELEHNT'}
						<Button color="outline-danger" disabled={busy === r.id} onclick={() => openReject(r)}>
							<Icon name="x-lg" class="me-1" />{$_('teilnehmer.doc_reject')}
						</Button>
					{/if}
					{#if r.document_status !== 'AKZEPTIERT'}
						<Button color="success" disabled={busy === r.id} onclick={() => accept(r)}>
							<Icon name="check-lg" class="me-1" />{$_('teilnehmer.doc_accept')}
						</Button>
					{/if}
				</ButtonGroup>
			{/if}
			<Button color="secondary" onclick={closeDocument}>{$_('common.close')}</Button>
		{/snippet}
	</DocumentModal>

	<Modal isOpen={rejectTarget !== null} toggle={() => (rejectTarget = null)}>
		<ModalHeader toggle={() => (rejectTarget = null)}>{$_('teilnehmer.doc_reject')}</ModalHeader>
		<ModalBody>
			<p class="small text-muted">{$_('teilnehmer.reject_hint')}</p>
			<Input
				type="textarea"
				rows={3}
				maxlength={300}
				bind:value={rejectReason}
				placeholder={$_('teilnehmer.reject_placeholder')}
			/>
		</ModalBody>
		<ModalFooter>
			<Button color="secondary" onclick={() => (rejectTarget = null)}>{$_('admin.cancel')}</Button>
			<Button
				color="danger"
				disabled={rejectReason.trim().length < 3 || busy !== null}
				onclick={submitReject}
			>
				{$_('teilnehmer.doc_reject')}
			</Button>
		</ModalFooter>
	</Modal>
</Container>
