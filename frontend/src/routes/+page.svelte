<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { onMount } from 'svelte';
	import { browser } from '$app/environment';
	import { auth } from '$lib/stores/auth.svelte';
	import { publicTournamentsApi, type PublicTournament } from '$lib/api/registrations';
	import { toastFromError } from '$lib/stores/toast.svelte';
	import { fmtDate, fmtRange } from '$lib/format';
	import TournamentCalendar from '$lib/components/TournamentCalendar.svelte';
	import {
		Alert,
		Badge,
		Button,
		ButtonGroup,
		Card,
		CardBody,
		CardHeader,
		Container,
		Icon,
		ListGroup,
		ListGroupItem,
		Spinner
	} from '@sveltestrap/sveltestrap';

	// Startseite: Begrüßung und die öffentlichen Turniere als Liste oder Kalender (01, 3.8).
	const LIST_LIMIT = 8;
	type View = 'list' | 'calendar';

	let view = $state<View>(
		browser && localStorage.getItem('home_view') === 'calendar' ? 'calendar' : 'list'
	);
	let upcoming = $state<PublicTournament[]>([]);
	let loading = $state(true);

	function setView(v: View) {
		view = v;
		localStorage.setItem('home_view', v);
	}

	onMount(async () => {
		try {
			upcoming = await publicTournamentsApi.list();
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	});
</script>

<div class="bg-body-tertiary border-bottom py-4 mb-4">
	<Container xl>
		{#if auth.isAuthenticated}
			<h1 class="h3 mb-1">
				{$_('home.welcome_user', { values: { username: auth.user?.username } })}
			</h1>
			<p class="text-muted mb-0">{$_('home.logged_in')}</p>
		{:else}
			<h1 class="h3 mb-1">{$_('home.welcome')}</h1>
			<p class="text-muted mb-3">{$_('home.intro')}</p>
			<div class="d-flex flex-wrap gap-2">
				<Button color="primary" href="/turniere">
					<Icon name="calendar-event" class="me-1" />{$_('home.show_tournaments')}
				</Button>
				<Button color="outline-primary" href="/melder">
					<Icon name="person-check" class="me-1" />{$_('home.my_registrations')}
				</Button>
				<Button color="outline-secondary" href="/klassen">
					<Icon name="table" class="me-1" />{$_('home.class_table')}
				</Button>
			</div>
		{/if}
	</Container>
</div>

<Container xl class="pb-4">
	<Card>
		<CardHeader class="d-flex align-items-center justify-content-between flex-wrap gap-2">
			<span class="fw-semibold">
				<Icon name="calendar-event" class="me-1" />{$_('home.upcoming_tournaments')}
			</span>
			<ButtonGroup size="sm">
				<Button
					color={view === 'list' ? 'primary' : 'outline-primary'}
					onclick={() => setView('list')}
				>
					<Icon name="list-ul" class="me-1" />{$_('home.view_list')}
				</Button>
				<Button
					color={view === 'calendar' ? 'primary' : 'outline-primary'}
					onclick={() => setView('calendar')}
				>
					<Icon name="calendar3" class="me-1" />{$_('home.view_calendar')}
				</Button>
			</ButtonGroup>
		</CardHeader>
		<CardBody>
			{#if view === 'calendar'}
				<TournamentCalendar />
			{:else if loading}
				<div class="text-center py-4"><Spinner /></div>
			{:else if upcoming.length === 0}
				<Alert color="secondary" class="mb-0">{$_('anmeldung.no_tournaments')}</Alert>
			{:else}
				<ListGroup flush>
					{#each upcoming.slice(0, LIST_LIMIT) as t (t.id)}
						<ListGroupItem
							class="d-flex flex-wrap align-items-center justify-content-between gap-2 px-0"
						>
							<div>
								<div class="small text-muted">
									{fmtRange(t.date_from, t.date_to, $locale)} ·
									{$_(`turniere.competition_types.${t.competition_type}`)}
								</div>
								<a
									href={`/turniere/${t.id}/${t.has_results ? 'ergebnisse' : 'anmelden'}`}
									class="fw-semibold text-decoration-none">{t.title}</a
								>
								<div class="small text-muted">
									<Icon name="geo-alt" class="me-1" />{t.location} · {t.verein_name}
								</div>
							</div>
							<div class="text-end">
								{#if t.registration_open}
									<div class="small text-muted mb-1">
										{$_('turniere.registration_deadline')}:
										{fmtDate(t.registration_deadline, $locale)}
									</div>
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
						</ListGroupItem>
					{/each}
				</ListGroup>
				{#if upcoming.length > LIST_LIMIT}
					<div class="mt-3">
						<a href="/turniere"
							>{$_('home.all_tournaments', { values: { count: upcoming.length } })}</a
						>
					</div>
				{/if}
			{/if}
		</CardBody>
	</Card>
</Container>
