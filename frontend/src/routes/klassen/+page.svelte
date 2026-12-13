<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import {
		masterdataApi,
		type ClassTable,
		type ClassTableCell,
		type SportYear
	} from '$lib/api/masterdata';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import { fmtDate } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import { Button, Container, Icon, Input, Label, Spinner } from '@sveltestrap/sveltestrap';

	// Klassentabelle im Aufbau der „WSV-Jahrgangsstufen“ (ersetzt das PDF): je Disziplin die Klassen mit
	// Jahrgängen, je Wettkampf Meisterschaft, Pfeile, Entfernung, Auflage bzw. Pflock und Mannschaft. Öffentlich.

	type CompType = 'WA_FREIEN' | 'HALLE' | 'FELD' | '3D';
	const TYPES: CompType[] = ['WA_FREIEN', 'HALLE', 'FELD', '3D'];
	const isTarget = (t: CompType) => t === 'WA_FREIEN' || t === 'HALLE';
	/** Spalten je Wettkampf: Halle/Freien mit Pfeilen, Auflage, Mannschaft; Feld/3D mit Pflock */
	const columnsOf = (t: CompType) =>
		isTarget(t)
			? (['championship', 'arrows', 'distance_label', 'face', 'team'] as const)
			: (['championship', 'peg', 'distance_label'] as const);

	let current = $state<SportYear | null>(null);
	let table = $state<ClassTable | null>(null);
	let loading = $state(true);

	const yearParam = $derived(Number(page.url.searchParams.get('jahr')) || null);
	let discipline = $state('');
	let competition = $state<'' | CompType>('');

	const yearOptions = $derived(current ? [-1, 0, 1, 2].map((d) => current!.sport_year + d) : []);
	const year = $derived(yearParam ?? current?.sport_year ?? null);
	const shownTypes = $derived(competition ? [competition] : TYPES);
	const shownDisciplines = $derived(
		table ? table.disciplines.filter((d) => !discipline || d.code === discipline) : []
	);

	$effect(() => {
		masterdataApi
			.sportYear()
			.then((s) => (current = s))
			.catch(toastFromError);
	});

	$effect(() => {
		if (!year) return;
		loading = true;
		masterdataApi
			.classTable(year)
			.then((t) => (table = t))
			.catch(toastFromError)
			.finally(() => (loading = false));
	});

	function selectYear(y: number) {
		const url = new URL(page.url);
		if (current && y === current.sport_year) url.searchParams.delete('jahr');
		else url.searchParams.set('jahr', String(y));
		goto(url, { replaceState: true, keepFocus: true, noScroll: true });
	}

	function cellText(cell: ClassTableCell, key: string): string {
		if (key === 'face') return cell.face + (cell.face_option ? ' *' : '');
		if (key === 'distance_label') return cell.distance_label.replace('–', ' – ');
		return (cell as unknown as Record<string, string>)[key] ?? '';
	}
</script>

<Container fluid class="py-4 px-3 px-lg-4">
	<Breadcrumb
		items={[{ label: $_('anmeldung.home'), href: '/' }, { label: $_('klassen.title') }]}
	/>
	<PageHeader title={$_('klassen.title')} />

	<div class="d-flex flex-wrap gap-3 align-items-end mb-3 d-print-none">
		<div>
			<Label for="sport_year" class="small mb-1">{$_('klassen.sport_year')}</Label>
			<Input
				id="sport_year"
				type="select"
				bsSize="sm"
				value={year}
				onchange={(e) => selectYear(Number((e.target as HTMLSelectElement).value))}
			>
				{#each yearOptions as y (y)}
					<option value={y}>{y}</option>
				{/each}
			</Input>
		</div>
		<div>
			<Label for="discipline" class="small mb-1">{$_('klassen.col_discipline')}</Label>
			<Input id="discipline" type="select" bsSize="sm" bind:value={discipline}>
				<option value="">{$_('klassen.all_disciplines')}</option>
				{#each table?.disciplines ?? [] as d (d.code)}
					<option value={d.code}>{d.name} ({d.code})</option>
				{/each}
			</Input>
		</div>
		<div>
			<Label for="competition" class="small mb-1">{$_('klassen.competition')}</Label>
			<Input id="competition" type="select" bsSize="sm" bind:value={competition}>
				<option value="">{$_('klassen.all_competitions')}</option>
				{#each TYPES as t (t)}
					<option value={t}>{$_(`klassen.type_${t}`)}</option>
				{/each}
			</Input>
		</div>
		<Button size="sm" color="outline-secondary" onclick={() => window.print()}>
			<Icon name="printer" class="me-1" />{$_('klassen.print')}
		</Button>
	</div>

	{#if table}
		<p class="mb-3">
			{$_('klassen.table_title', { values: { year: table.sport_year } })}
			<strong
				>{$_('klassen.valid_from', { values: { date: fmtDate(table.starts_on, $locale) } })}</strong
			>
		</p>
	{/if}

	{#if loading && !table}
		<div class="text-center py-5"><Spinner /></div>
	{:else if table}
		<div class="table-responsive">
			<table class="table table-sm table-bordered align-middle small class-table">
				<thead class="text-center align-bottom">
					<tr>
						<th rowspan="2" class="text-start">{$_('klassen.col_number')}</th>
						<th rowspan="2" class="text-start">{$_('klassen.col_name')}</th>
						<th rowspan="2" class="text-start">{$_('klassen.col_birth_years')}</th>
						{#each shownTypes as t (t)}
							<th colspan={columnsOf(t).length} class="group-start">
								<div class="fs-6">{$_(`klassen.type_${t}`)}</div>
								<div class="fw-normal text-muted">{$_(`klassen.end_${t}`)}</div>
							</th>
						{/each}
					</tr>
					<tr>
						{#each shownTypes as t (t)}
							{#each columnsOf(t) as key, i (key)}
								<th class="fw-normal text-muted" class:group-start={i === 0}>
									{$_(`klassen.col_${key}`)}
								</th>
							{/each}
						{/each}
					</tr>
				</thead>
				<tbody>
					{#each shownDisciplines as d (d.code)}
						<tr class="table-light">
							<th colspan="3">{d.name} ({d.code})</th>
							{#each shownTypes as t (t)}
								<th colspan={columnsOf(t).length} class="group-start">{d.rules[t] ?? ''}</th>
							{/each}
						</tr>
						{#each d.rows as r (r.numbers.join('/'))}
							<tr>
								<td class="text-nowrap">{r.numbers.join('/')}</td>
								<td class="text-nowrap">{r.label}</td>
								<td class="text-nowrap">{r.birth_years_label}</td>
								{#each shownTypes as t (t)}
									{@const cell = r.cells[t]}
									{#if !cell}
										<td colspan={columnsOf(t).length} class="group-start"></td>
									{:else if cell.merged_into}
										<td
											colspan={columnsOf(t).length - (isTarget(t) ? 1 : 0)}
											class="group-start text-muted"
											title={$_('klassen.merged_hint', { values: { number: cell.merged_into } })}
										>
											b{cell.merged_into}
										</td>
										{#if isTarget(t)}<td class="text-center">{cell.team}</td>{/if}
									{:else}
										{#each columnsOf(t) as key, i (key)}
											<td class="text-nowrap text-center" class:group-start={i === 0}>
												{cellText(cell, key)}
											</td>
										{/each}
									{/if}
								{/each}
							</tr>
						{/each}
					{/each}
				</tbody>
			</table>
		</div>

		<div class="small">
			<p class="mb-1"><strong>{$_('klassen.legend')}:</strong></p>
			<ul class="list-inline mb-3">
				{#each ['mw_separate', 'mw_joint', 'team_lm', 'vegas', 'merged', 'team_separate', 'gem'] as k (k)}
					<li class="list-inline-item me-3">{$_(`klassen.legend_${k}`)}</li>
				{/each}
			</ul>
			<ul class="text-muted ps-3">
				<li>{$_('klassen.note_age', { values: { year: table.sport_year } })}</li>
				<li>{$_('klassen.note_lm_min')}</li>
				<li>
					{$_('klassen.note_promotion', {
						values: { date: fmtDate(`${table.sport_year - 1}-09-30`, $locale) }
					})}
				</li>
			</ul>
		</div>
	{/if}
</Container>

<style>
	/* Trennlinie zwischen den Wettkampf-Blöcken wie im PDF */
	.class-table .group-start {
		border-left-width: 3px;
	}
	@media print {
		@page {
			size: A4 landscape;
			margin: 8mm;
		}
		.class-table {
			font-size: 7.5pt;
		}
	}
</style>
