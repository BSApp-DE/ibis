<script lang="ts">
	import { tick, untrack } from 'svelte';
	import { _, locale } from 'svelte-i18n';
	import { beforeNavigate, goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/stores/auth.svelte';
	import {
		tournamentsApi,
		type ClassTemplate,
		type Tournament,
		type TournamentStatus
	} from '$lib/api/tournaments';
	import { vereineApi, type Verein } from '$lib/api/vereinsverwaltung';
	import { masterdataApi, type CompetitionClass } from '$lib/api/masterdata';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import { TABS, TournamentForm, type Tab } from '$lib/tournamentForm.svelte';
	import { fmtDate, fmtRange } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import ConfirmModal from '$lib/components/ConfirmModal.svelte';
	import OverviewTab from '$lib/components/tournament/OverviewTab.svelte';
	import BasicsTab from '$lib/components/tournament/BasicsTab.svelte';
	import ClassesTab from '$lib/components/tournament/ClassesTab.svelte';
	import RegistrationTab from '$lib/components/tournament/RegistrationTab.svelte';
	import SaveBar from '$lib/components/tournament/SaveBar.svelte';
	import {
		Badge,
		Button,
		Container,
		Form,
		Icon,
		Nav,
		NavItem,
		NavLink,
		Spinner
	} from '@sveltestrap/sveltestrap';

	// Turnier anlegen/bearbeiten (01, 3.2), gegliedert nach Aufgaben: Übersicht, Grunddaten (mit Ausschreibung),
	// Klassen & Wertung, Anmeldung. Der Reiter steht in der Adresse (`?bereich=`), der Zustand aller Reiter in
	// `TournamentForm`; gespeichert wird immer das ganze Formular.

	const PDF_MAX_BYTES = 10 * 1024 * 1024;

	const routeId = $derived(page.params.id ?? 'neu');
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

	let form = $state.raw<TournamentForm | null>(null);
	let vereine = $state<Verein[]>([]);
	let saving = $state(false);
	let changingStatus = $state(false);

	// ── Reiter ───────────────────────────────────────────────────────────────
	const tabs = $derived<Tab[]>(isNew ? TABS.filter((t) => t !== 'uebersicht') : [...TABS]);
	const tab = $derived<Tab>(
		tabs.find((t) => t === page.url.searchParams.get('bereich')) ?? tabs[0]
	);
	const tabIcons: Record<Tab, string> = {
		uebersicht: 'speedometer2',
		grunddaten: 'trophy',
		klassen: 'list-check',
		anmeldung: 'person-check'
	};
	const tabHasError = (t: Tab) => !!form?.showErrors && form.issues.some((i) => i.tab === t);

	async function showIssue() {
		const first = form?.issues[0];
		if (!form || !first) return;
		form.showErrors = true;
		if (tab !== first.tab) await goto(`?bereich=${first.tab}`, { noScroll: true });
		await tick();
		document.getElementById(first.field)?.focus();
	}

	// ── Laden ────────────────────────────────────────────────────────────────
	// An die Adresse gekoppelt: Nach dem Anlegen wechselt sie von „neu“ auf die ID, die Seite bleibt dieselbe.
	let loadedFor = '';
	$effect(() => {
		if (auth.initialized && canWrite && loadedFor !== routeId) {
			loadedFor = routeId;
			untrack(() => load(routeId));
		}
	});

	async function load(id: string) {
		form = null;
		clearPdf();
		try {
			if (id === 'neu') {
				vereine = await vereineApi.listVereine(auth.accessToken!);
				if (loadedFor === id) form = new TournamentForm({ vereinId: vereine[0]?.id ?? null });
				return;
			}
			const t = await tournamentsApi.get(auth.accessToken!, Number(id));
			if (loadedFor !== id) return;
			form = new TournamentForm(t);
			pdfFilename = t.announcement_filename;
			if (t.has_announcement) {
				const blob = await tournamentsApi.getAnnouncement(auth.accessToken!, t.id);
				if (loadedFor === id) setPdfUrl(URL.createObjectURL(blob));
			}
		} catch (e) {
			toastFromError(e);
		}
	}

	let classList = $state<CompetitionClass[]>([]);
	$effect(() => {
		const year = form?.sportYear ?? undefined;
		const type = form?.competitionType || undefined;
		masterdataApi
			.classes(year, type)
			.then((list) => (classList = list))
			.catch(toastFromError);
	});

	let classTemplates = $state<ClassTemplate[]>([]);
	$effect(() => {
		const id = form?.vereinId;
		if (id && auth.accessToken) loadTemplates(id);
	});
	function loadTemplates(vereinId: number) {
		tournamentsApi
			.classTemplates(auth.accessToken!, vereinId)
			.then((list) => (classTemplates = list))
			.catch(toastFromError);
	}
	let templateTarget = $state<ClassTemplate | null>(null);
	let deletingTemplate = $state(false);
	async function deleteTemplate() {
		const t = templateTarget;
		if (!t) return;
		deletingTemplate = true;
		try {
			await tournamentsApi.deleteClassTemplate(auth.accessToken!, t.id);
			classTemplates = classTemplates.filter((x) => x.id !== t.id);
			toasts.success($_('turniere.template_deleted'));
		} catch (e) {
			toastFromError(e);
		} finally {
			templateTarget = null;
			deletingTemplate = false;
		}
	}

	// Sportjahr bei jeder Änderung des Termins neu ermitteln
	$effect(() => {
		const f = form;
		const day = f?.dateFrom ?? '';
		if (!f) return;
		if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) {
			f.setSportYearAuto(null);
			return;
		}
		masterdataApi
			.sportYear(day)
			.then((s) => {
				if (day === f.dateFrom) f.setSportYearAuto(s.sport_year);
			})
			.catch(() => f.setSportYearAuto(null));
	});

	// ── Ausschreibung ────────────────────────────────────────────────────────
	let pdfFile = $state.raw<File | null>(null); // nur beim Anlegen: lokal gewählte Datei
	let pdfUrl = $state<string | null>(null);
	let pdfFilename = $state('');
	let busy = $state(false);

	function setPdfUrl(url: string | null) {
		if (pdfUrl) URL.revokeObjectURL(pdfUrl);
		pdfUrl = url;
	}
	function clearPdf() {
		pdfFile = null;
		pdfFilename = '';
		setPdfUrl(null);
	}
	$effect(() => () => {
		const url = untrack(() => pdfUrl);
		if (url) URL.revokeObjectURL(url);
	});

	async function handleFile(file: File) {
		if (!form) return;
		if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
			toasts.error($_('turniere.pdf_error_type'));
			return;
		}
		if (file.size > PDF_MAX_BYTES) {
			toasts.error($_('turniere.pdf_error_size'));
			return;
		}
		busy = true;
		try {
			if (isNew) {
				pdfFile = file;
				pdfFilename = file.name;
				setPdfUrl(URL.createObjectURL(file));
				const ex = await tournamentsApi.extract(auth.accessToken!, file);
				form.extraction = ex;
				form.applySuggestions(ex);
				if (!ex.has_text) toasts.warning($_('turniere.pdf_no_text'));
			} else {
				// Bestehendes Turnier: PDF sofort speichern; Vorschläge nur auf Wunsch übernehmen.
				const t = await tournamentsApi.uploadAnnouncement(auth.accessToken!, tournamentId!, file);
				applyAnnouncement(t);
				setPdfUrl(URL.createObjectURL(file));
				toasts.success($_('turniere.pdf_uploaded'));
			}
		} catch (e) {
			toastFromError(e);
		} finally {
			busy = false;
		}
	}

	function applyAnnouncement(
		t: Pick<Tournament, 'has_announcement' | 'announcement_filename' | 'extraction'>
	) {
		if (!form) return;
		form.patchSaved({
			has_announcement: t.has_announcement,
			announcement_filename: t.announcement_filename,
			extraction: t.extraction
		});
		form.extraction = t.extraction;
		form.prefilled.clear();
		pdfFilename = t.announcement_filename;
	}

	// Gespeicherte Ausschreibung erst nach Rückfrage löschen; beim Anlegen ist die Datei nur lokal gewählt
	let confirmPdf = $state(false);
	async function removePdf() {
		if (!isNew) {
			busy = true;
			try {
				await tournamentsApi.deleteAnnouncement(auth.accessToken!, tournamentId!);
				toasts.success($_('turniere.pdf_removed'));
			} catch (e) {
				toastFromError(e);
				return;
			} finally {
				busy = false;
				confirmPdf = false;
			}
		}
		applyAnnouncement({ has_announcement: false, announcement_filename: '', extraction: null });
		clearPdf();
	}

	// ── Speichern ────────────────────────────────────────────────────────────
	async function save() {
		if (!form || saving || busy || (!isNew && !form.dirty)) return;
		if (form.issues.length) return showIssue();
		saving = true;
		try {
			if (isNew) await create(form);
			else {
				form.load(await tournamentsApi.update(auth.accessToken!, tournamentId!, form.payload()));
				loadTemplates(form.vereinId!); // eigene Klassen werden als Vorlage gemerkt
				toasts.success($_('turniere.saved'));
			}
		} catch (e) {
			toastFromError(e);
		} finally {
			saving = false;
		}
	}

	async function create(f: TournamentForm) {
		const t = await tournamentsApi.create(auth.accessToken!, {
			...f.payload(),
			verein_id: f.vereinId!
		});
		if (pdfFile) {
			try {
				await tournamentsApi.uploadAnnouncement(auth.accessToken!, t.id, pdfFile);
			} catch (e) {
				// Turnier ist angelegt; die PDF kann unter „Grunddaten“ erneut hochgeladen werden.
				toastFromError(e);
			}
		}
		toasts.success($_('turniere.created'));
		leaving = true;
		await goto(`/verwaltung/turniere/${t.id}`, { replaceState: true });
		leaving = false;
	}

	/** Status ändern. Beim Veröffentlichen werden offene Änderungen mitgespeichert, damit genau das
	 * veröffentlicht wird, was in der Maske steht; sonst bleiben sie als ungespeichert erhalten. */
	async function setStatus(next: TournamentStatus) {
		if (!form || changingStatus) return;
		const withForm = next === 'VEROEFFENTLICHT' && form.dirty;
		if (withForm && form.issues.length) return showIssue();
		changingStatus = true;
		try {
			const t = await tournamentsApi.update(auth.accessToken!, tournamentId!, {
				...(withForm ? form.payload() : {}),
				status: next
			});
			if (withForm) form.load(t);
			else form.patchSaved({ status: t.status });
			toasts.success($_(`turniere.status_changed_${next}`));
		} catch (e) {
			toastFromError(e);
		} finally {
			changingStatus = false;
		}
	}

	// ── Verlassen mit ungespeicherten Änderungen ─────────────────────────────
	let leaving = false;
	let leaveTo = $state<URL | null>(null);
	const unsaved = $derived(!!form && canWrite && (form.dirty || (isNew && !!pdfFile)));

	beforeNavigate((nav) => {
		if (leaving || !unsaved || nav.to?.url.pathname === page.url.pathname) return;
		nav.cancel(); // beim Schließen des Tabs fragt dadurch der Browser selbst nach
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

	function discard() {
		if (isNew) goto('/verwaltung/turniere');
		else form?.reset();
	}

	const statusColor: Record<TournamentStatus, string> = {
		ENTWURF: 'secondary',
		VEROEFFENTLICHT: 'success',
		ERGEBNISSE_FREIGEGEBEN: 'primary',
		ABGESAGT: 'danger'
	};
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[
			{ label: $_('verwaltung.title'), href: '/verwaltung' },
			{ label: $_('turniere.title'), href: '/verwaltung/turniere' },
			{ label: isNew ? $_('turniere.new') : (form?.saved?.title ?? '…') }
		]}
	/>

	{#if !form}
		<div class="text-center py-5"><Spinner /></div>
	{:else}
		<div class="d-flex flex-wrap align-items-start gap-2 mb-3">
			<div class="me-auto">
				<h1 class="h3 mb-1 text-break">
					{form.saved?.title ?? $_('turniere.new')}
					{#if form.saved}
						<Badge color={statusColor[form.saved.status]} class="fs-6 align-middle ms-1">
							{$_(`turniere.statuses.${form.saved.status}`)}
						</Badge>
					{/if}
				</h1>
				{#if form.saved}
					<div class="text-muted small">
						{fmtRange(form.saved.date_from, form.saved.date_to, $locale)} ·
						{$_('turniere.registration_deadline')}
						{fmtDate(form.saved.registration_deadline, $locale)}
					</div>
				{/if}
			</div>
			{#if form.saved}
				<Button
					color="outline-secondary"
					size="sm"
					href="/verwaltung/turniere/{form.saved.id}/teilnehmer"
				>
					<Icon name="people" class="me-1" />{$_('teilnehmer.title')} ({form.saved
						.registration_count})
				</Button>
				{#if form.saved.kind !== 'LIGA'}
					<Button
						color="outline-secondary"
						size="sm"
						href="/verwaltung/turniere/{form.saved.id}/ergebnisse"
					>
						<Icon name="trophy" class="me-1" />{$_('ergebnisse.title')}
					</Button>
				{/if}
				<Button
					color="outline-secondary"
					size="sm"
					href="/verwaltung/turniere/{form.saved.id}/mailtexte"
				>
					<Icon name="envelope" class="me-1" />{$_('mailtexte.title')}
				</Button>
			{/if}
		</div>

		<Nav tabs class="mb-4 flex-nowrap overflow-x-auto overflow-y-hidden">
			{#each tabs as t (t)}
				<NavItem>
					<NavLink
						href="?bereich={t}"
						active={t === tab}
						aria-current={t === tab ? 'page' : undefined}
						class="text-nowrap"
						data-sveltekit-noscroll
						data-sveltekit-keepfocus
					>
						<Icon name={tabIcons[t]} class="me-1" />{$_(`turniere.tab_${t}`)}
						{#if tabHasError(t)}
							<span class="text-danger ms-1" title={$_('turniere.tab_error')}>
								<Icon name="exclamation-circle-fill" />
								<span class="visually-hidden">{$_('turniere.tab_error')}</span>
							</span>
						{/if}
					</NavLink>
				</NavItem>
			{/each}
		</Nav>

		<!-- Knöpfe in den Reitern brauchen type="button", sonst lösen sie das Speichern aus. -->
		<!-- novalidate: Der Browser kann Pflichtfelder auf ausgeblendeten Reitern nicht melden (siehe `issues`) -->
		<Form
			novalidate
			onsubmit={(e) => {
				e.preventDefault();
				save();
			}}
		>
			{#if tab === 'uebersicht'}
				<OverviewTab {form} classes={classList} {changingStatus} onStatus={setStatus} />
			{:else if tab === 'grunddaten'}
				<BasicsTab
					{form}
					{vereine}
					{pdfUrl}
					{pdfFilename}
					{busy}
					onFile={handleFile}
					onRemovePdf={() => (isNew ? removePdf() : (confirmPdf = true))}
				/>
			{:else if tab === 'klassen'}
				<ClassesTab
					{form}
					classes={classList}
					templates={classTemplates}
					onDeleteTemplate={(t) => (templateTarget = t)}
				/>
			{:else}
				<RegistrationTab {form} />
			{/if}

			{#if tab !== 'uebersicht' || form.dirty}
				<SaveBar
					{isNew}
					dirty={form.dirty}
					{saving}
					disabled={busy || changingStatus}
					errorCount={form.showErrors ? form.issues.length : 0}
					onDiscard={discard}
				/>
			{/if}
		</Form>
	{/if}
</Container>

<ConfirmModal
	open={confirmPdf}
	title={$_('turniere.pdf_remove')}
	message={$_('turniere.pdf_remove_confirm', { values: { name: pdfFilename } })}
	loading={busy}
	onConfirm={removePdf}
	onCancel={() => (confirmPdf = false)}
/>

<ConfirmModal
	open={templateTarget !== null}
	title={$_('turniere.template_delete')}
	message={$_('turniere.template_delete_confirm', {
		values: { name: templateTarget?.name ?? '' }
	})}
	loading={deletingTemplate}
	onConfirm={deleteTemplate}
	onCancel={() => (templateTarget = null)}
/>

<ConfirmModal
	open={leaveTo !== null}
	title={$_('turniere.leave_title')}
	message={$_('turniere.leave_message')}
	confirmLabel={$_('turniere.leave_confirm')}
	confirmIcon="box-arrow-right"
	onConfirm={leave}
	onCancel={() => (leaveTo = null)}
/>
