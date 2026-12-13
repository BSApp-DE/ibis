<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { auth } from '$lib/stores/auth.svelte';
	import { Container, Card, CardBody, Icon } from '@sveltestrap/sveltestrap';

	// Kachel-Übersicht nach Bennu (/verwaltung): Gruppen mit farbiger Linie, je Bereich eine Kachel.
	const canSeeVereine = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('vereinsverwaltung.view_verein'))
	);
	const canSeeBenutzer = $derived(
		!!(
			auth.user?.is_staff ||
			auth.hasPermission('auth.view_user') ||
			auth.hasPermission('auth.view_group')
		)
	);
	const canSeeTurniere = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('tournaments.view_tournament'))
	);
	const canSeeKlassen = $derived(
		!!(auth.user?.is_staff || auth.hasPermission('masterdata.view_competitionclass'))
	);
	const isAdmin = $derived(!!auth.user?.is_staff);

	$effect(() => {
		if (auth.initialized && !(canSeeVereine || canSeeBenutzer || canSeeTurniere || canSeeKlassen))
			goto('/');
	});

	interface Tile {
		title: string;
		desc: string;
		icon: string;
		href: string;
		visible: boolean;
	}

	interface Group {
		label: string;
		/** Bootstrap color token: success | primary | warning | secondary */
		color: string;
		tiles: Tile[];
	}

	const groups = $derived(
		(
			[
				{
					label: $_('verwaltung.group_turniere'),
					color: 'primary',
					tiles: [
						{
							title: $_('verwaltung.turniere_title'),
							desc: $_('verwaltung.turniere_desc'),
							icon: 'trophy',
							href: '/verwaltung/turniere',
							visible: canSeeTurniere
						}
					]
				},
				{
					label: $_('verwaltung.group_vereinsverwaltung'),
					color: 'success',
					tiles: [
						{
							title: $_('verwaltung.vereine_title'),
							desc: isAdmin ? $_('verwaltung.vereine_desc') : $_('verwaltung.vereine_desc_own'),
							icon: 'building',
							href: '/verwaltung/vereine',
							visible: canSeeVereine
						}
					]
				},
				{
					label: $_('verwaltung.group_stammdaten'),
					color: 'secondary',
					tiles: [
						{
							title: $_('verwaltung.klassen_title'),
							desc: $_('verwaltung.klassen_desc'),
							icon: 'list-ol',
							href: '/klassen',
							visible: canSeeKlassen
						}
					]
				},
				{
					label: $_('verwaltung.group_benutzerverwaltung'),
					color: 'warning',
					tiles: [
						{
							title: $_('verwaltung.benutzer_title'),
							desc: $_('verwaltung.benutzer_desc'),
							icon: 'shield-lock',
							href: '/verwaltung/benutzer',
							visible: canSeeBenutzer
						}
					]
				}
			] as Group[]
		)
			.filter((g) => g.tiles.some((t) => t.visible))
			.map((g) => ({ ...g, tiles: g.tiles.filter((t) => t.visible) }))
	);
</script>

<Container xl class="py-4">
	<div class="mb-5">
		<h1 class="h3 mb-1">{$_('verwaltung.title')}</h1>
		<p class="text-muted mb-0">
			{$_('verwaltung.subtitle')} ·
			<a href="/hilfe/verwaltung">{$_('hilfe.nav_management')}</a>
		</p>
	</div>

	{#each groups as group, i (group.label)}
		<div class={i > 0 ? 'mt-5' : ''}>
			<div class="d-flex align-items-center gap-3 mb-3">
				<span
					class="border-start border-3 border-{group.color} ps-2 fw-semibold text-{group.color} text-uppercase small"
				>
					{group.label}
				</span>
				<hr class="flex-grow-1 my-0 opacity-25" />
			</div>

			<div class="row g-3">
				{#each group.tiles as tile (tile.href)}
					<div class="col-sm-6 col-lg-4">
						<a href={tile.href} class="text-decoration-none">
							<Card class="h-100 shadow-sm border-0 verwaltung-card">
								<CardBody class="d-flex align-items-start gap-3 p-4">
									<div
										class="rounded-3 p-3 bg-{group.color} bg-opacity-10 text-{group.color} flex-shrink-0"
									>
										<Icon name={tile.icon} style="font-size:1.5rem" />
									</div>
									<div>
										<h5 class="mb-1">{tile.title}</h5>
										<p class="text-muted small mb-0">{tile.desc}</p>
									</div>
								</CardBody>
							</Card>
						</a>
					</div>
				{/each}
			</div>
		</div>
	{/each}
</Container>

<style>
	:global(.verwaltung-card) {
		transition:
			box-shadow 0.15s ease,
			transform 0.15s ease;
	}
	:global(.verwaltung-card:hover) {
		box-shadow: 0 0.5rem 1rem rgba(0, 0, 0, 0.1) !important;
		transform: translateY(-2px);
	}
</style>
