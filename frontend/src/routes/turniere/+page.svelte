<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { onMount } from 'svelte';
	import { publicTournamentsApi, type PublicTournament } from '$lib/api/registrations';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import { fmtDate, fmtRange } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import {
		Container,
		Card,
		CardBody,
		Button,
		Badge,
		Spinner,
		Icon,
		Alert,
		Row,
		Col
	} from '@sveltestrap/sveltestrap';

	let tournaments = $state<PublicTournament[]>([]);
	let loading = $state(true);

	onMount(async () => {
		try {
			tournaments = await publicTournamentsApi.list();
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	});
</script>

<Container xl class="py-4">
	<Breadcrumb
		items={[{ label: $_('anmeldung.home'), href: '/' }, { label: $_('anmeldung.tournaments') }]}
	/>
	<PageHeader title={$_('anmeldung.tournaments')} />

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else if tournaments.length === 0}
		<Alert color="secondary">{$_('anmeldung.no_tournaments')}</Alert>
	{:else}
		<Row class="g-3">
			{#each tournaments as t (t.id)}
				<Col md="6" xl="4">
					<Card class="h-100">
						<CardBody class="d-flex flex-column">
							<div class="d-flex justify-content-between align-items-start gap-2 mb-1">
								<h2 class="h5 mb-0">{t.title}</h2>
								<Badge color="light" class="text-body border">
									{$_(`turniere.competition_types.${t.competition_type}`)}
								</Badge>
							</div>
							<div class="text-muted small mb-2">
								{$_(`turniere.kinds.${t.kind}`)} · {t.verein_name}
							</div>
							<div class="small">
								<Icon name="calendar-event" class="me-1" />{fmtRange(
									t.date_from,
									t.date_to,
									$locale
								)}
							</div>
							<div class="small">
								<Icon name="geo-alt" class="me-1" />{t.location}
							</div>
							<div class="small mb-3">
								<Icon name="alarm" class="me-1" />{$_('turniere.registration_deadline')}:
								{fmtDate(t.registration_deadline, $locale)}
							</div>
							<div class="mt-auto">
								{#if t.registration_open}
									<Button color="primary" size="sm" href={`/turniere/${t.id}/anmelden`}>
										<Icon name="person-plus" class="me-1" />{$_('anmeldung.register')}
									</Button>
								{:else if t.has_results}
									<Button color="outline-primary" size="sm" href={`/turniere/${t.id}/ergebnisse`}>
										<Icon name="trophy" class="me-1" />{$_('ergebnisse.title')}
									</Button>
								{:else}
									<Badge color="secondary">{$_('anmeldung.closed')}</Badge>
								{/if}
							</div>
						</CardBody>
					</Card>
				</Col>
			{/each}
		</Row>
	{/if}
</Container>
