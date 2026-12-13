<script lang="ts">
	import 'bootstrap/dist/css/bootstrap.min.css';
	import 'bootstrap-icons/font/bootstrap-icons.css';
	import '../app.css';
	import { _, locale } from 'svelte-i18n';
	import { setLocale, languages } from '$lib/i18n';
	import logo from '$lib/assets/ibis-logo.png';
	import { auth } from '$lib/stores/auth.svelte';
	import { registrant } from '$lib/stores/registrant.svelte';
	import { theme, type ThemeMode } from '$lib/stores/theme.svelte';
	import { appConfig } from '$lib/stores/config.svelte';
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';
	import {
		Navbar,
		NavbarBrand,
		NavbarToggler,
		Nav,
		NavItem,
		NavLink,
		Dropdown,
		DropdownToggle,
		DropdownMenu,
		DropdownItem,
		Button,
		Icon
	} from '@sveltestrap/sveltestrap';
	import ToastContainer from '$lib/components/ToastContainer.svelte';

	let { children } = $props();
	let isNavOpen = $state(false);

	// Navbar-Layout nach Bennu: öffentliche Links links, Benutzer-Menü, Theme und Sprache rechts.
	const showVerwaltungLink = $derived(
		!!(
			auth.user?.is_staff ||
			auth.hasPermission('auth.view_user') ||
			auth.hasPermission('auth.view_group') ||
			auth.hasPermission('vereinsverwaltung.view_verein') ||
			auth.hasPermission('tournaments.view_tournament')
		)
	);

	const themeOptions: { mode: ThemeMode; icon: string }[] = [
		{ mode: 'light', icon: 'sun' },
		{ mode: 'dark', icon: 'moon-stars' },
		{ mode: 'system', icon: 'circle-half' }
	];
	const themeIcon = $derived(
		themeOptions.find((o) => o.mode === theme.mode)?.icon ?? 'circle-half'
	);

	onMount(() => {
		theme.init();
		auth.init();
		appConfig.load();
	});

	function logout() {
		isNavOpen = false;
		auth.logout();
		goto('/login');
	}

	function closeNav() {
		isNavOpen = false;
	}
</script>

<Navbar expand="md" class="bg-body border-bottom px-3 px-md-4 sticky-top d-print-none">
	<NavbarBrand href="/" class="d-flex align-items-center gap-2">
		<img src={logo} alt="Ibis Logo" height="38" width="38" class="rounded" />
		<span class="fw-semibold">Ibis</span>
	</NavbarBrand>
	<NavbarToggler onclick={() => (isNavOpen = !isNavOpen)} />
	<div class="collapse navbar-collapse" class:show={isNavOpen}>
		<!-- Öffentliche Links — linke Seite -->
		<Nav class="me-auto align-items-md-center gap-md-1 py-2 py-md-0" navbar>
			<NavItem>
				<NavLink href="/turniere" onclick={closeNav}>{$_('nav.tournaments')}</NavLink>
			</NavItem>
			<NavItem>
				<NavLink href="/ergebnisse" onclick={closeNav}>{$_('nav.results')}</NavLink>
			</NavItem>
			<NavItem>
				<NavLink href="/klassen" onclick={closeNav}>{$_('nav.classes')}</NavLink>
			</NavItem>
			<NavItem>
				<NavLink href="/hilfe" onclick={closeNav}>{$_('nav.help')}</NavLink>
			</NavItem>
			{#if registrant.isLoggedIn}
				<NavItem>
					<NavLink href="/melder" onclick={closeNav}>
						<Icon name="list-check" class="me-1" />{$_('nav.my_registrations')}
					</NavLink>
				</NavItem>
			{/if}
		</Nav>

		<!-- Eingeloggte Links, Theme und Sprache — rechte Seite -->
		<Nav class="align-items-md-center gap-md-2 py-2 py-md-0" navbar>
			{#if auth.isAuthenticated}
				{#if showVerwaltungLink}
					<NavItem>
						<NavLink href="/verwaltung" onclick={closeNav}>{$_('nav.verwaltung')}</NavLink>
					</NavItem>
				{/if}
				<NavItem>
					<Dropdown>
						<DropdownToggle color="outline-secondary" size="sm" caret>
							<Icon name="person-circle" class="me-1" />{auth.user?.username ?? '…'}
						</DropdownToggle>
						<DropdownMenu end>
							<DropdownItem href="/profile" onclick={closeNav}>
								<Icon name="person-gear" class="me-2" />{$_('nav.profile')}
							</DropdownItem>
							{#if showVerwaltungLink}
								<DropdownItem href="/verwaltung" onclick={closeNav}>
									<Icon name="gear" class="me-2" />{$_('nav.verwaltung')}
								</DropdownItem>
							{/if}
							<DropdownItem href="/hilfe/verwaltung" onclick={closeNav}>
								<Icon name="question-circle" class="me-2" />{$_('hilfe.nav_management')}
							</DropdownItem>
							<li><hr class="dropdown-divider" /></li>
							<DropdownItem onclick={logout}>
								<Icon name="box-arrow-right" class="me-2" />{$_('nav.logout')}
							</DropdownItem>
						</DropdownMenu>
					</Dropdown>
				</NavItem>
			{:else}
				<NavItem>
					<NavLink href="/login" onclick={closeNav}>{$_('nav.login')}</NavLink>
				</NavItem>
				{#if appConfig.allowRegistration}
					<NavItem class="mb-1 mb-md-0">
						<!-- Bewusst ein Button statt NavLink: .nav-link setzt background:none und würde
							.btn-primary überschreiben (weißer Text auf weißer Navbar). -->
						<Button
							href="/register"
							color="primary"
							size="sm"
							class="w-100 w-md-auto"
							onclick={closeNav}
						>
							{$_('nav.register')}
						</Button>
					</NavItem>
				{/if}
			{/if}
			<hr class="d-md-none my-2" />
			<NavItem>
				<Dropdown>
					<DropdownToggle
						color="outline-secondary"
						size="sm"
						caret
						aria-label={$_('theme.title')}
						title={$_('theme.title')}
					>
						<Icon name={themeIcon} />
					</DropdownToggle>
					<DropdownMenu end>
						{#each themeOptions as option (option.mode)}
							<DropdownItem
								active={theme.mode === option.mode}
								onclick={() => {
									theme.setMode(option.mode);
									closeNav();
								}}
							>
								<Icon name={option.icon} class="me-2" />{$_(`theme.${option.mode}`)}
							</DropdownItem>
						{/each}
					</DropdownMenu>
				</Dropdown>
			</NavItem>
			<NavItem>
				<Dropdown>
					<DropdownToggle color="outline-secondary" size="sm" caret>
						<Icon name="globe2" class="me-1" />{($locale ?? 'en').toUpperCase().slice(0, 2)}
					</DropdownToggle>
					<DropdownMenu end>
						{#each languages as lang (lang.code)}
							<DropdownItem
								active={$locale === lang.code}
								onclick={() => {
									setLocale(lang.code);
									closeNav();
								}}
							>
								<Icon
									name="check2"
									class="me-2 {$locale === lang.code ? '' : 'invisible'}"
								/>{lang.label}
							</DropdownItem>
						{/each}
					</DropdownMenu>
				</Dropdown>
			</NavItem>
		</Nav>
	</div>
</Navbar>

<main class="flex-grow-1">
	{@render children()}
</main>

<ToastContainer />
