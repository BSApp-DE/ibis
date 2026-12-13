<script lang="ts">
	import { onDestroy } from 'svelte';
	import { _, locale } from 'svelte-i18n';
	import { beforeNavigate, goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/stores/auth.svelte';
	import { participantsApi } from '$lib/api/registrations';
	import {
		resultsApi,
		type ResultInput,
		type ResultRow,
		type ResultStatus,
		type Results
	} from '$lib/api/results';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import { formatValue, parseValue } from '$lib/resultValue';
	import { fmtDate, fmtRange } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import ConfirmModal from '$lib/components/ConfirmModal.svelte';
	import DocumentModal from '$lib/components/DocumentModal.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import ResultRanking from '$lib/components/ResultRanking.svelte';
	import SaveBar from '$lib/components/tournament/SaveBar.svelte';
	import {
		Alert,
		Badge,
		Button,
		Container,
		Form,
		Icon,
		Input,
		Nav,
		NavItem,
		NavLink,
		Spinner,
		Table
	} from '@sveltestrap/sveltestrap';

	// Ergebniserfassung (01, 3.5): schnelle Tabelleneingabe, Rangliste als Vorschau, Freigabe, Exporte.
	// Gespeichert werden nur geänderte Zeilen. Nach der Freigabe sind die Ergebnisse gesperrt.
	const tournamentId = $derived(Number(page.params.id));
	const canView = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.view_tournament'))
	);
	const canChange = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.change_tournament'))
	);
	$effect(() => {
		if (auth.initialized && !canView) goto('/');
	});

	let data = $state.raw<Results | null>(null);
	let loading = $state(true);
	let busy = $state(false);
	let saving = $state(false);
	const tab = $derived(page.url.searchParams.get('ansicht') === 'rangliste' ? 'ranking' : 'entry');
	const token = () => auth.accessToken!;

	// ── Eingabe ──────────────────────────────────────────────────────────────
	/** `status` leer = wird gewertet, sobald ein Wert da ist */
	interface Draft {
		status: Exclude<ResultStatus, 'OK'> | '';
		value1: string;
		value2: string;
	}
	let drafts = $state<Record<number, Draft>>({});
	let showErrors = $state(false);

	function toDraft(r: ResultRow): Draft {
		return {
			status: r.status === 'OK' ? '' : r.status,
			value1: formatValue(r.value_1, data!.value1_type),
			value2: formatValue(r.value_2, data!.value2_type)
		};
	}

	/** Server-Stand übernehmen; noch nicht gespeicherte Eingaben gehen dabei verloren */
	function apply(next: Results) {
		data = next;
		drafts = Object.fromEntries(next.rows.map((r) => [r.registration_id, toDraft(r)]));
		showErrors = false;
	}

	/** Eingabe → Daten für den Server; undefined = ungültig */
	function toInput(r: ResultRow): ResultInput | undefined {
		const d = drafts[r.registration_id];
		const base = { registration_id: r.registration_id };
		if (d.status) return { ...base, status: d.status, value_1: null, value_2: null };
		const v1 = parseValue(d.value1, data!.value1_type);
		const v2 = data!.value2_enabled ? parseValue(d.value2, data!.value2_type) : null;
		if (v1 === undefined || v2 === undefined || (v1 === null && v2 !== null)) return undefined;
		return { ...base, status: v1 === null ? '' : 'OK', value_1: v1, value_2: v2 };
	}

	function isChanged(r: ResultRow): boolean {
		const input = toInput(r);
		return (
			!input ||
			input.status !== r.status ||
			input.value_1 !== r.value_1 ||
			input.value_2 !== r.value_2
		);
	}

	const changed = $derived(data ? data.rows.filter(isChanged) : []);
	const invalid = $derived(changed.filter((r) => !toInput(r)));
	const dirty = $derived(changed.length > 0);
	const openRows = $derived(data ? data.rows.filter((r) => toInput(r)?.status === '') : []);

	let sortBy = $state<'list' | 'name'>('list');
	let onlyOpen = $state(false);
	let search = $state('');
	const rows = $derived.by(() => {
		if (!data) return [];
		const q = search.trim().toLowerCase();
		const out = data.rows.filter(
			(r) =>
				// beim Filter „offen“ zählt der gespeicherte Stand, sonst verschwände die Zeile beim Tippen
				(!onlyOpen || !r.status) &&
				(!q ||
					[r.last_name, r.first_name, r.reference, r.club_name, r.class_label]
						.join(' ')
						.toLowerCase()
						.includes(q))
		);
		return sortBy === 'name'
			? out.sort((a, b) =>
					`${a.last_name} ${a.first_name}`.localeCompare(`${b.last_name} ${b.first_name}`)
				)
			: out;
	});

	/** Eingabetaste springt in dieselbe Spalte der nächsten Zeile */
	function nextRow(e: KeyboardEvent) {
		if (e.key !== 'Enter') return;
		e.preventDefault();
		const input = e.target as HTMLInputElement;
		const column = [
			...document.querySelectorAll<HTMLInputElement>(
				`input[data-col="${input.dataset.col}"]:not(:disabled)`
			)
		];
		const next = column[column.indexOf(input) + 1];
		next?.focus();
		next?.select();
	}

	function markOpenAsAbsent() {
		for (const r of openRows) drafts[r.registration_id].status = 'NICHT_ANGETRETEN';
	}

	// ── Laden, Speichern, Freigeben ──────────────────────────────────────────
	let loadedFor = 0;
	$effect(() => {
		if (auth.initialized && canView && tournamentId && loadedFor !== tournamentId) {
			loadedFor = tournamentId;
			load();
		}
	});

	async function load() {
		loading = true;
		try {
			apply(await resultsApi.get(token(), tournamentId));
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	}

	async function save() {
		if (!dirty || saving) return;
		if (invalid.length) {
			showErrors = true;
			return;
		}
		saving = true;
		try {
			apply(
				await resultsApi.save(
					token(),
					tournamentId,
					changed.map((r) => toInput(r)!)
				)
			);
			toasts.success($_('ergebnisse.saved'));
		} catch (e) {
			toastFromError(e);
		} finally {
			saving = false;
		}
	}

	// Aktion getrennt von „offen“, damit der Text beim Ausblenden des Dialogs nicht umspringt
	let confirm = $state<'release' | 'withdraw'>('release');
	let confirmOpen = $state(false);
	function ask(action: typeof confirm) {
		confirm = action;
		confirmOpen = true;
	}
	async function changeRelease() {
		const action = confirm;
		busy = true;
		try {
			apply(await resultsApi[action](token(), tournamentId));
			toasts.success(
				$_(action === 'release' ? 'ergebnisse.release_done' : 'ergebnisse.withdraw_done')
			);
		} catch (e) {
			toastFromError(e);
		} finally {
			busy = false;
			confirmOpen = false;
		}
	}

	async function download(kind: 'results' | 'forwarding') {
		busy = true;
		try {
			const url = URL.createObjectURL(await resultsApi.export(token(), tournamentId, kind));
			const a = document.createElement('a');
			a.href = url;
			a.download = `${$_(`ergebnisse.file_${kind}`)} ${data?.title ?? ''}`.trim() + '.xlsx';
			a.click();
			setTimeout(() => URL.revokeObjectURL(url), 10_000);
		} catch (e) {
			toastFromError(e);
		} finally {
			busy = false;
		}
	}

	// ── Schießzettel neben der Eingabe ansehen ───────────────────────────────
	let docView = $state<{ row: ResultRow; url: string | null } | null>(null);
	async function showDocument(row: ResultRow) {
		docView = { row, url: null };
		try {
			const blob = await participantsApi.document(tournamentId, row.registration_id, token());
			if (docView?.row.registration_id === row.registration_id)
				docView = { row, url: URL.createObjectURL(blob) };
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

	// ── Verlassen mit ungespeicherten Eingaben ───────────────────────────────
	let leaving = false;
	let leaveTo = $state<URL | null>(null);
	beforeNavigate((nav) => {
		if (leaving || !dirty || !canView || nav.to?.url.pathname === page.url.pathname) return;
		nav.cancel();
		if (!nav.willUnload && nav.to) leaveTo = nav.to.url;
	});
	async function leave() {
		const target = leaveTo;
		leaveTo = null;
		if (!target) return;
		leaving = true;
		await goto(target);
		leaving = false;
	}

	const editable = $derived(!!data?.editable && canChange);
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('verwaltung.title'), href: '/verwaltung' },
			{ label: $_('turniere.title'), href: '/verwaltung/turniere' },
			{ label: data?.title ?? '…', href: `/verwaltung/turniere/${tournamentId}` },
			{ label: $_('ergebnisse.title') }
		]}
	/>
	<PageHeader title={$_('ergebnisse.title')} />

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if data}
		{@const released = data.tournament_status === 'ERGEBNISSE_FREIGEGEBEN'}
		<div class="text-muted mb-3">
			{data.title} · {fmtRange(data.date_from, data.date_to, $locale)} ·
			<strong>
				{$_('ergebnisse.progress', {
					values: { done: data.rows.length - data.open_count, total: data.rows.length }
				})}
			</strong>
			{#if released}
				<Badge color="success" class="ms-1">{$_('ergebnisse.released')}</Badge>
			{/if}
		</div>

		{#if released}
			<Alert color="success" class="small">
				{$_('ergebnisse.released_hint')}
				<a href={`/turniere/${tournamentId}/ergebnisse`}>{$_('ergebnisse.public_page')}</a>
				{#if data.forwarding_enabled}
					<div class="mt-1">
						{$_('ergebnisse.forwarding_count', { values: { count: data.forwarding_count } })}
					</div>
				{/if}
			</Alert>
		{:else if !data.editable}
			<Alert color="secondary" class="small">{$_('ergebnisse.not_editable')}</Alert>
		{/if}

		<div class="d-flex flex-wrap gap-2 mb-3">
			{#if canChange && data.editable}
				<Button
					color="success"
					size="sm"
					disabled={busy ||
						dirty ||
						data.open_count > 0 ||
						!data.rows.length ||
						!data.deadline_passed}
					onclick={() => ask('release')}
				>
					<Icon name="megaphone" class="me-1" />{$_('ergebnisse.release')}
				</Button>
			{:else if canChange && released}
				<Button color="outline-secondary" size="sm" disabled={busy} onclick={() => ask('withdraw')}>
					<Icon name="arrow-counterclockwise" class="me-1" />{$_('ergebnisse.withdraw')}
				</Button>
			{/if}
			<Button
				color="outline-primary"
				size="sm"
				disabled={busy || !data.rows.length}
				onclick={() => download('results')}
			>
				<Icon name="file-earmark-excel" class="me-1" />{$_('ergebnisse.export_results')}
			</Button>
			{#if data.forwarding_enabled}
				<Button
					color="outline-primary"
					size="sm"
					disabled={busy || !released}
					title={released ? '' : $_('ergebnisse.forwarding_after_release')}
					onclick={() => download('forwarding')}
				>
					<Icon name="forward" class="me-1" />{$_('ergebnisse.export_forwarding')}
				</Button>
			{/if}
		</div>
		{#if canChange && data.editable}
			<!-- Warum die Freigabe (noch) nicht geht -->
			{#if !data.deadline_passed}
				<p class="small text-muted">
					<Icon name="info-circle" class="me-1" />{$_('ergebnisse.release_after_deadline', {
						values: { date: fmtDate(data.registration_deadline, $locale) }
					})}
				</p>
			{:else if data.open_count > 0}
				<p class="small text-muted">
					<Icon name="info-circle" class="me-1" />{$_('ergebnisse.release_missing', {
						values: { count: data.open_count }
					})}
				</p>
			{/if}
		{/if}

		<Nav tabs class="mb-3">
			{#each ['entry', 'ranking'] as const as t (t)}
				<NavItem>
					<NavLink
						href={t === 'ranking' ? '?ansicht=rangliste' : '?'}
						active={tab === t}
						aria-current={tab === t ? 'page' : undefined}
						data-sveltekit-noscroll
						data-sveltekit-keepfocus
					>
						<Icon name={t === 'entry' ? 'pencil-square' : 'trophy'} class="me-1" />{$_(
							`ergebnisse.tab_${t}`
						)}
					</NavLink>
				</NavItem>
			{/each}
		</Nav>

		{#if tab === 'ranking'}
			{#if dirty}
				<Alert color="warning" class="small">{$_('ergebnisse.ranking_unsaved')}</Alert>
			{/if}
			<ResultRanking results={data} />
		{:else if data.rows.length === 0}
			<Alert color="secondary">{$_('teilnehmer.empty')}</Alert>
		{:else}
			<div class="d-flex flex-wrap align-items-center gap-3 mb-2">
				<Input
					type="search"
					bsSize="sm"
					style="max-width: 260px"
					placeholder={$_('teilnehmer.search')}
					bind:value={search}
				/>
				<Input
					type="select"
					bsSize="sm"
					class="w-auto"
					aria-label={$_('ergebnisse.sort')}
					bind:value={sortBy}
				>
					<option value="list">{$_('ergebnisse.sort_list')}</option>
					<option value="name">{$_('ergebnisse.sort_name')}</option>
				</Input>
				<Input
					id="only-open"
					type="checkbox"
					bind:checked={onlyOpen}
					label={$_('ergebnisse.only_open')}
				/>
				{#if editable && openRows.length > 0}
					<Button
						type="button"
						size="sm"
						color="outline-secondary"
						class="ms-auto"
						onclick={markOpenAsAbsent}
					>
						{$_('ergebnisse.mark_absent', { values: { count: openRows.length } })}
					</Button>
				{/if}
			</div>
			<Form
				novalidate
				onsubmit={(e) => {
					e.preventDefault();
					save();
				}}
			>
				<Table responsive hover size="sm" class="align-middle">
					<thead>
						<tr>
							<th>{$_('melder.registration_no')}</th>
							<th>{$_('teilnehmer.col_name')}</th>
							<th>{$_('anmeldung.class')}</th>
							<th>{$_('melder.club')}</th>
							<th style="width: 8rem">{data.value1_label}</th>
							{#if data.value2_enabled}<th style="width: 8rem">{data.value2_label}</th>{/if}
							<th style="width: 12rem">{$_('ergebnisse.status')}</th>
							<th class="text-end">{$_('ergebnisse.rank')}</th>
						</tr>
					</thead>
					<tbody>
						{#each rows as r (r.registration_id)}
							{@const d = drafts[r.registration_id]}
							{@const name = `${r.last_name}, ${r.first_name}`}
							{@const bad = showErrors && !toInput(r)}
							<tr class:table-warning={editable && isChanged(r)}>
								<td class="text-nowrap">{r.reference}</td>
								<td>
									{name}
									{#if r.has_document}
										<Button
											type="button"
											size="sm"
											color="link"
											class="p-0 ms-1"
											tabindex={-1}
											title={$_('teilnehmer.doc_short')}
											aria-label={`${$_('teilnehmer.doc_short')} ${name}`}
											onclick={() => showDocument(r)}
										>
											<Icon name="file-earmark-image" />
										</Button>
									{/if}
								</td>
								<td>
									{r.class_label}
									{#if r.forwarding_requested}
										<Badge color="secondary" class="ms-1">{$_('anmeldung.forwarding')}</Badge>
									{/if}
								</td>
								<td>{r.club_name}</td>
								<td>
									<input
										class="form-control form-control-sm text-end"
										class:is-invalid={bad}
										data-col="1"
										inputmode={data.value1_type === 'TIME' ? 'text' : 'numeric'}
										placeholder={data.value1_type === 'TIME' ? 'mm:ss' : ''}
										autocomplete="off"
										aria-label={`${data.value1_label} ${name}`}
										disabled={!editable || !!d.status}
										bind:value={d.value1}
										onkeydown={nextRow}
									/>
								</td>
								{#if data.value2_enabled}
									<td>
										<input
											class="form-control form-control-sm text-end"
											class:is-invalid={bad}
											data-col="2"
											inputmode={data.value2_type === 'TIME' ? 'text' : 'numeric'}
											placeholder={data.value2_type === 'TIME' ? 'mm:ss' : ''}
											autocomplete="off"
											aria-label={`${data.value2_label} ${name}`}
											disabled={!editable || !!d.status}
											bind:value={d.value2}
											onkeydown={nextRow}
										/>
									</td>
								{/if}
								<td>
									<!-- Tab springt von Wert zu Wert; der Status ist die Ausnahme -->
									<select
										class="form-select form-select-sm"
										tabindex="-1"
										aria-label={`${$_('ergebnisse.status')} ${name}`}
										disabled={!editable}
										bind:value={d.status}
									>
										<option value="">
											{d.value1.trim() ? $_('ergebnisse.status_OK') : $_('ergebnisse.status_open')}
										</option>
										<option value="NICHT_ANGETRETEN">
											{$_('ergebnisse.status_NICHT_ANGETRETEN')}
										</option>
										<option value="DISQUALIFIZIERT">
											{$_('ergebnisse.status_DISQUALIFIZIERT')}
										</option>
									</select>
								</td>
								<td class="text-end fw-semibold" title={r.group_title}>
									{isChanged(r) ? '…' : (r.rank ?? '')}
								</td>
							</tr>
						{/each}
					</tbody>
				</Table>
				{#if showErrors && invalid.length}
					<Alert color="danger" class="small">
						{$_('ergebnisse.invalid')}
						{invalid.map((r) => `${r.last_name}, ${r.first_name}`).join('; ')}
					</Alert>
				{/if}
				{#if editable}
					<p class="form-text">{$_('ergebnisse.entry_hint')}</p>
					<SaveBar
						isNew={false}
						{dirty}
						{saving}
						disabled={busy}
						errorCount={showErrors ? invalid.length : 0}
						onDiscard={() => data && apply(data)}
					/>
				{/if}
			</Form>
		{/if}
	{/if}
</Container>

<ConfirmModal
	open={confirmOpen}
	title={confirm === 'withdraw' ? $_('ergebnisse.withdraw') : $_('ergebnisse.release')}
	message={confirm === 'withdraw'
		? $_('ergebnisse.withdraw_confirm')
		: $_('ergebnisse.release_confirm')}
	confirmLabel={confirm === 'withdraw' ? $_('ergebnisse.withdraw') : $_('ergebnisse.release')}
	confirmColor={confirm === 'withdraw' ? 'danger' : 'success'}
	confirmIcon={confirm === 'withdraw' ? 'arrow-counterclockwise' : 'megaphone'}
	loading={busy}
	onConfirm={changeRelease}
	onCancel={() => (confirmOpen = false)}
/>

<ConfirmModal
	open={leaveTo !== null}
	title={$_('turniere.leave_title')}
	message={$_('ergebnisse.leave_message')}
	confirmLabel={$_('turniere.leave_confirm')}
	confirmIcon="box-arrow-right"
	onConfirm={leave}
	onCancel={() => (leaveTo = null)}
/>

<DocumentModal
	open={docView !== null}
	url={docView?.url ?? null}
	contentType={docView?.row.document_content_type ?? ''}
	title={docView
		? `${docView.row.last_name}, ${docView.row.first_name} · ${docView.row.reference}`
		: ''}
	onClose={closeDocument}
/>
