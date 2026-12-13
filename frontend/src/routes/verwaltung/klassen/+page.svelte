<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { auth } from '$lib/stores/auth.svelte';
	import { masterdataApi, type CompetitionClass, type SportYear } from '$lib/api/masterdata';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import DataTable, { type Column } from '$lib/components/DataTable.svelte';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import { Container, Spinner, Icon, Alert, Input, Label } from '@sveltestrap/sveltestrap';

	// Wettkampfklassen (nur lesen; Pflege im Django-Admin). Die Jahrgänge werden für das gewählte
	// Sportjahr aus den Altersgrenzen berechnet.

	const canView = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('masterdata.view_competitionclass'))
	);

	$effect(() => {
		if (auth.initialized && !canView) goto('/');
	});

	let current = $state<SportYear | null>(null);
	let sportYear = $state<number | null>(null);
	let classes = $state<CompetitionClass[]>([]);
	let discipline = $state('');
	let loading = $state(true);

	const yearOptions = $derived(current ? [-1, 0, 1, 2].map((d) => current!.sport_year + d) : []);
	const disciplines = $derived([
		...new Map(classes.map((c) => [c.discipline_code, c.discipline_name])).entries()
	]);
	const visible = $derived(
		discipline ? classes.filter((c) => c.discipline_code === discipline) : classes
	);

	const columns: Column[] = $derived([
		{ key: 'number', label: $_('klassen.col_number') },
		{ key: 'name', label: $_('klassen.col_name') },
		{ key: 'discipline_name', label: $_('klassen.col_discipline') },
		{ key: 'age_class_name', label: $_('klassen.col_age_class') },
		{ key: 'gender', label: $_('klassen.col_gender') },
		{ key: 'birth_years_label', label: $_('klassen.col_birth_years') }
	]);

	function fmtDate(iso: string): string {
		return new Date(`${iso}T00:00`).toLocaleDateString($locale ?? 'de');
	}

	let started = false;
	$effect(() => {
		if (auth.initialized && canView && !started) {
			started = true;
			init();
		}
	});

	async function init() {
		try {
			current = await masterdataApi.sportYear();
			sportYear = current.sport_year;
			await load();
		} catch (e) {
			toastFromError(e);
			loading = false;
		}
	}

	async function load() {
		loading = true;
		try {
			classes = await masterdataApi.classes(sportYear ?? undefined);
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	}
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[{ label: $_('verwaltung.title'), href: '/verwaltung' }, { label: $_('klassen.title') }]}
	/>
	<PageHeader title={$_('klassen.title')} />

	<Alert color="info" class="small">
		<Icon name="info-circle" class="me-2" />{$_('klassen.info')}
	</Alert>

	<div class="d-flex flex-wrap gap-3 align-items-end mb-3">
		<div>
			<Label for="sport_year" class="small mb-1">{$_('klassen.sport_year')}</Label>
			<Input id="sport_year" type="select" bind:value={sportYear} onchange={load} bsSize="sm">
				{#each yearOptions as y (y)}
					<option value={y}>{y}</option>
				{/each}
			</Input>
		</div>
		<div>
			<Label for="discipline" class="small mb-1">{$_('klassen.col_discipline')}</Label>
			<Input id="discipline" type="select" bind:value={discipline} bsSize="sm">
				<option value="">{$_('klassen.all_disciplines')}</option>
				{#each disciplines as [code, name] (code)}
					<option value={code}>{name}</option>
				{/each}
			</Input>
		</div>
		{#if current && sportYear === current.sport_year}
			<div class="small text-muted pb-1">
				{$_('klassen.sport_year_range', {
					values: { from: fmtDate(current.starts_on), to: fmtDate(current.ends_on) }
				})}
			</div>
		{/if}
	</div>

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else}
		<DataTable data={visible} {columns} persistKey="klassen" pageSize={50}>
			{#snippet cell(row, key)}
				{#if key === 'gender'}
					{row.gender ? $_(`klassen.gender_${row.gender}`) : $_('klassen.gender_mixed')}
				{:else if key === 'number'}
					<code>{row.number}</code>
				{:else}
					{(row as unknown as Record<string, unknown>)[key] ?? ''}
				{/if}
			{/snippet}
		</DataTable>
	{/if}
</Container>
