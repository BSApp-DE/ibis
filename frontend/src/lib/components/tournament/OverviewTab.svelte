<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { browser } from '$app/environment';
	import type { CompetitionClass } from '$lib/api/masterdata';
	import type { TournamentStatus } from '$lib/api/tournaments';
	import type { Tab, TournamentForm } from '$lib/tournamentForm.svelte';
	import { fmtDate, fmtRange } from '$lib/format';
	import { fmtEuro } from '$lib/requirements';
	import ConfirmModal from '$lib/components/ConfirmModal.svelte';
	import RegistrationLink from '$lib/components/RegistrationLink.svelte';
	import {
		Alert,
		Button,
		Card,
		CardBody,
		CardHeader,
		Col,
		Icon,
		Row,
		Spinner
	} from '@sveltestrap/sveltestrap';

	// Reiter „Übersicht“: Stand, nächster Schritt, Anmeldelink und Kurzfassung der Einstellungen.
	interface Props {
		form: TournamentForm;
		classes: CompetitionClass[];
		changingStatus: boolean;
		onStatus: (next: TournamentStatus) => Promise<void>;
	}
	let { form, classes, changingStatus, onStatus }: Props = $props();

	const status = $derived(form.saved?.status ?? 'ENTWURF');
	const today = new Date().toLocaleDateString('sv-SE'); // YYYY-MM-DD in Ortszeit

	const allowedCount = $derived(
		classes.filter((c) => !form.excludedClassIds.includes(c.id)).length
	);

	interface Check {
		ok: boolean;
		/** true = verhindert das Veröffentlichen, sonst nur Hinweis */
		required: boolean;
		text: string;
		tab: Tab;
	}
	const checks = $derived.by((): Check[] => {
		const has = (tab: Tab) => form.issues.some((i) => i.tab === tab);
		return [
			{ ok: !has('grunddaten'), required: true, tab: 'grunddaten', text: 'check_basics' },
			{
				// Solange die Klassen laden, nicht fälschlich warnen
				ok:
					!has('klassen') && (!classes.length || allowedCount > 0 || form.customClasses.length > 0),
				required: true,
				tab: 'klassen',
				text: 'check_classes'
			},
			{
				ok: form.feesComplete && !has('anmeldung'),
				required: true,
				tab: 'anmeldung',
				text: form.feeEnabled ? 'check_fees' : 'check_fees_none'
			},
			{
				ok: !!form.saved?.has_announcement,
				required: false,
				tab: 'grunddaten',
				text: 'check_announcement'
			},
			{
				ok: !!form.deadline && form.deadline >= today,
				required: false,
				tab: 'grunddaten',
				text: 'check_deadline'
			}
		];
	});
	const ready = $derived(checks.every((c) => c.ok || !c.required));

	const feeText = $derived.by(() => {
		if (!form.feeEnabled) return $_('turniere.summary_no_fee');
		const rows = form.feeRows
			.map((r) => {
				const amounts = `${fmtEuro(r.youth, $locale) || '–'} / ${fmtEuro(r.adult, $locale) || '–'}`;
				return form.useAffiliations ? `${r.name || '–'}: ${amounts}` : amounts;
			})
			.join('; ');
		return `${$_('turniere.summary_fee', { values: { fees: rows } })}${
			form.feeOnSite ? `, ${$_('anmeldung.fee_on_site_short')}` : ''
		}`;
	});

	const sections = $derived([
		{
			tab: 'grunddaten' as Tab,
			title: $_('turniere.tab_grunddaten'),
			lines: [
				[
					$_(`turniere.kinds.${form.kind}`),
					form.competitionType && $_(`turniere.competition_types.${form.competitionType}`),
					form.sportYear && `${$_('turniere.sport_year')} ${form.sportYear}`
				]
					.filter(Boolean)
					.join(' · '),
				[
					form.dateFrom && fmtRange(form.dateFrom, form.dateTo, $locale),
					form.deadline &&
						`${$_('turniere.registration_deadline')} ${fmtDate(form.deadline, $locale)}`
				]
					.filter(Boolean)
					.join(' · '),
				form.location
			]
		},
		{
			tab: 'klassen' as Tab,
			title: $_('turniere.tab_klassen'),
			lines: [
				$_('turniere.classes_count', {
					values: { count: allowedCount, total: classes.length }
				}),
				form.customClasses.length
					? `${$_('turniere.custom_classes')}: ${form.customClasses.map((c) => c.name).join(', ')}`
					: '',
				form.forwardingEnabled
					? `${$_('anmeldung.forwarding')}${form.forwardingTarget ? `: ${form.forwardingTarget}` : ''}`
					: $_('turniere.summary_no_forwarding'),
				form.kind === 'LIGA'
					? ''
					: `${$_('turniere.section_values')}: ${[form.value1Label, form.value2Enabled && form.value2Label].filter(Boolean).join(', ')}`
			]
		},
		{
			tab: 'anmeldung' as Tab,
			title: $_('turniere.tab_anmeldung'),
			lines: [
				[
					form.isPublic ? $_('turniere.is_public') : $_('turniere.summary_not_public'),
					form.allowMultipleStarts ? $_('turniere.summary_multiple') : $_('turniere.summary_single')
				].join(' · '),
				form.requiresDocument
					? $_('turniere.requires_document')
					: $_('turniere.summary_no_document'),
				feeText
			]
		}
	]);

	let confirmCancel = $state(false);
	async function cancelTournament() {
		await onStatus('ABGESAGT');
		confirmCancel = false;
	}
</script>

<Row class="gx-4">
	<Col lg="6">
		<Card class="mb-4">
			<CardHeader class="fw-semibold">
				<Icon name="flag" class="me-1" />{$_(`turniere.status_title_${status}`)}
			</CardHeader>
			<CardBody>
				<p class="small text-muted">{$_(`turniere.status_text_${status}`)}</p>
				{#if status === 'ENTWURF'}
					<ul class="list-unstyled mb-3">
						{#each checks as c (c.text)}
							<li class="d-flex gap-2 mb-1">
								<Icon
									name={c.ok ? 'check-circle-fill' : c.required ? 'x-circle-fill' : 'info-circle'}
									class={c.ok ? 'text-success' : c.required ? 'text-danger' : 'text-warning'}
								/>
								{#if c.ok}
									<span>{$_(`turniere.${c.text}`)}</span>
								{:else}
									<a href="?bereich={c.tab}" data-sveltekit-noscroll data-sveltekit-keepfocus
										>{$_(`turniere.${c.text}_missing`)}</a
									>
								{/if}
							</li>
						{/each}
					</ul>
				{/if}
				<div class="d-flex flex-wrap gap-2">
					{#if status === 'ENTWURF'}
						<Button
							type="button"
							color="success"
							disabled={changingStatus || !ready}
							onclick={() => onStatus('VEROEFFENTLICHT')}
						>
							{#if changingStatus}<Spinner size="sm" class="me-1" />{:else}<Icon
									name="megaphone"
									class="me-1"
								/>{/if}{form.dirty ? $_('turniere.save_and_publish') : $_('turniere.publish')}
						</Button>
					{:else if status === 'ERGEBNISSE_FREIGEGEBEN'}
						<!-- Status ändert sich nur über die Freigabe auf der Ergebnisseite -->
						<Button
							color="outline-primary"
							size="sm"
							href={`/verwaltung/turniere/${form.saved?.id}/ergebnisse`}
						>
							<Icon name="trophy" class="me-1" />{$_('ergebnisse.title')}
						</Button>
					{:else}
						<Button
							type="button"
							color="outline-secondary"
							size="sm"
							disabled={changingStatus}
							onclick={() => onStatus('ENTWURF')}
						>
							<Icon
								name={status === 'ABGESAGT' ? 'arrow-counterclockwise' : 'eye-slash'}
								class="me-1"
							/>{status === 'ABGESAGT' ? $_('turniere.reopen') : $_('turniere.unpublish')}
						</Button>
					{/if}
					{#if status === 'ENTWURF' || status === 'VEROEFFENTLICHT'}
						<Button
							type="button"
							color="outline-danger"
							size="sm"
							disabled={changingStatus}
							onclick={() => (confirmCancel = true)}
						>
							<Icon name="x-octagon" class="me-1" />{$_('turniere.call_off')}
						</Button>
					{/if}
				</div>
			</CardBody>
		</Card>

		{#if status === 'VEROEFFENTLICHT' && browser}
			<RegistrationLink
				url={`${window.location.origin}/turniere/${form.saved?.id}/anmelden`}
				title={form.saved?.title ?? ''}
			/>
		{/if}
	</Col>

	<Col lg="6">
		<Card class="mb-4">
			<CardHeader class="fw-semibold">
				<Icon name="card-checklist" class="me-1" />{$_('turniere.settings')}
			</CardHeader>
			<CardBody>
				{#if form.dirty}
					<Alert color="warning" class="small py-2">{$_('turniere.summary_unsaved')}</Alert>
				{/if}
				{#each sections as s, i (s.tab)}
					<div class={i ? 'border-top pt-3 mt-3' : ''}>
						<div class="d-flex justify-content-between gap-2">
							<h2 class="h6 mb-1">{s.title}</h2>
							<a
								href="?bereich={s.tab}"
								class="small text-nowrap"
								aria-label={`${s.title}: ${$_('turniere.edit')}`}
								data-sveltekit-noscroll
								data-sveltekit-keepfocus>{$_('turniere.edit')}</a
							>
						</div>
						{#each s.lines.filter(Boolean) as line (line)}
							<div class="small text-break">{line}</div>
						{/each}
					</div>
				{/each}
			</CardBody>
		</Card>
	</Col>
</Row>

<ConfirmModal
	open={confirmCancel}
	title={$_('turniere.call_off')}
	message={$_('turniere.call_off_confirm', {
		values: { count: form.saved?.registration_count ?? 0 }
	})}
	confirmLabel={$_('turniere.call_off')}
	confirmIcon="x-octagon"
	loading={changingStatus}
	onConfirm={cancelTournament}
	onCancel={() => (confirmCancel = false)}
/>
