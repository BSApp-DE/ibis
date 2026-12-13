<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { auth } from '$lib/stores/auth.svelte';
	import { vereineApi, type Verein } from '$lib/api/vereinsverwaltung';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import DataTable, { type Column } from '$lib/components/DataTable.svelte';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import ConfirmModal from '$lib/components/ConfirmModal.svelte';
	import { Container, Button, Spinner, Icon, Alert } from '@sveltestrap/sveltestrap';

	const canView = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('vereinsverwaltung.view_verein'))
	);
	// Vereine anlegen und löschen darf nur der Admin; Sportleiter legen ihren Verein bei der
	// Registrierung an und pflegen ihn danach.
	const isAdmin = $derived(!!auth.user?.is_staff);

	$effect(() => {
		if (auth.initialized && !canView) goto('/');
	});

	let vereine = $state<Verein[]>([]);
	let loading = $state(true);
	let deleteTarget = $state<Verein | null>(null);
	let deleting = $state(false);

	const columns: Column[] = $derived([
		{ key: 'name', label: $_('vereine.name') },
		{ key: 'identifier', label: $_('vereine.identifier') },
		{ key: 'region_name', label: $_('vereine.region') },
		{ key: 'website', label: $_('vereine.website') }
	]);

	// Einmalig laden, sobald Auth bereit ist — nicht an `length === 0` koppeln, sonst würde eine
	// leere Liste das Laden endlos neu auslösen.
	let loaded = false;
	$effect(() => {
		if (auth.initialized && canView && !loaded) {
			loaded = true;
			load();
		}
	});

	async function load() {
		loading = true;
		try {
			vereine = await vereineApi.listVereine(auth.accessToken!);
			// Sportleiter mit genau einem Verein direkt auf dessen Seite führen.
			if (!isAdmin && vereine.length === 1) goto(`/verwaltung/vereine/${vereine[0].id}`);
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	}

	async function confirmDelete() {
		if (!deleteTarget) return;
		deleting = true;
		try {
			await vereineApi.deleteVerein(auth.accessToken!, deleteTarget.id);
			vereine = vereine.filter((x) => x.id !== deleteTarget!.id);
		} catch (e) {
			toastFromError(e);
		} finally {
			deleteTarget = null;
			deleting = false;
		}
	}
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[{ label: $_('verwaltung.title'), href: '/verwaltung' }, { label: $_('vereine.title') }]}
	/>
	<PageHeader
		title={$_('vereine.title')}
		createHref={isAdmin ? '/verwaltung/vereine/neu' : undefined}
		createLabel={isAdmin ? $_('vereine.new') : undefined}
	/>

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if vereine.length === 0}
		<Alert color="info" class="d-flex align-items-center justify-content-between flex-wrap gap-2">
			<span>
				<Icon name="info-circle" class="me-2" />{isAdmin
					? $_('vereine.empty_hint')
					: $_('vereine.empty_hint_readonly')}
			</span>
			{#if isAdmin}
				<Button id="empty-vereine-new" color="success" size="sm" href="/verwaltung/vereine/neu">
					<Icon name="plus-lg" />
					{$_('vereine.new')}
				</Button>
			{/if}
		</Alert>
	{:else}
		<DataTable data={vereine} {columns} persistKey="vereine">
			{#snippet cell(row, key)}
				{#if key === 'website'}
					{#if row.website}
						<a
							href={row.website}
							target="_blank"
							rel="noreferrer noopener"
							class="text-truncate d-inline-block"
							style="max-width:200px">{row.website}</a
						>
					{/if}
				{:else if key === 'identifier'}
					<code>{row.identifier}</code>
				{:else}
					{(row as unknown as Record<string, unknown>)[key] ?? ''}
				{/if}
			{/snippet}
			{#snippet actions(row)}
				<Button
					id="edit-verein-{row.id}"
					color="outline-primary"
					size="sm"
					href="/verwaltung/vereine/{row.id}"
					class="me-1"
					title={$_('vereine.edit_title')}
				>
					<Icon name="pencil" />
				</Button>
				{#if isAdmin}
					<Button
						id="delete-verein-{row.id}"
						color="outline-danger"
						size="sm"
						onclick={() => (deleteTarget = row)}
						title={$_('vereine.confirm_delete_title')}
					>
						<Icon name="trash" />
					</Button>
				{/if}
			{/snippet}
		</DataTable>
	{/if}
</Container>

<ConfirmModal
	open={deleteTarget !== null}
	title={$_('vereine.confirm_delete_title')}
	message={$_('vereine.confirm_delete', { values: { name: deleteTarget?.name ?? '' } })}
	acknowledge={$_('common.acknowledge_delete')}
	loading={deleting}
	onConfirm={confirmDelete}
	onCancel={() => (deleteTarget = null)}
/>
