<script lang="ts">
	import MailTextsEditor from '$lib/components/MailTextsEditor.svelte';
	import { _ } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { auth } from '$lib/stores/auth.svelte';
	import {
		vereineApi,
		type Region,
		type UpdateVereinData,
		type VereinBenutzer,
		type VereinsEinladung
	} from '$lib/api/vereinsverwaltung';
	import { APIError } from '$lib/api/client';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import FormFooter from '$lib/components/FormFooter.svelte';
	import ConfirmModal from '$lib/components/ConfirmModal.svelte';
	import {
		Container,
		Card,
		CardBody,
		CardHeader,
		Form,
		FormGroup,
		Label,
		Input,
		Button,
		Spinner,
		Icon
	} from '@sveltestrap/sveltestrap';

	// Vereinsseite nach Bennu (/verwaltung/vereine/[id]) ohne Liga-Teile (Mannschaften, Druck,
	// Nachrichten). Name, Kennung und Region ändert nur der Admin; der Sportleiter pflegt die
	// übrigen Vereinsdaten, das Logo und die Sportleiter seines Vereins.

	const routeId = $derived($page.params.id);
	const isNew = $derived(routeId === 'neu');
	const vereinId = $derived(isNew ? null : Number(routeId));
	const isAdmin = $derived(!!auth.user?.is_staff);

	const canWrite = $derived(
		isNew ? isAdmin : !!(isAdmin || auth.hasPermission('vereinsverwaltung.change_verein'))
	);

	$effect(() => {
		if (auth.initialized && !canWrite) goto('/verwaltung/vereine');
	});

	// ── Stammdaten ────────────────────────────────────────────────────────────
	let name = $state('');
	let identifier = $state('');
	let identifierSuffix = $state('');
	let regionId = $state<number | null>(null);
	let regionName = $state('');
	let website = $state('');
	let description = $state('');
	let email = $state('');
	let founded = $state<number | null>(null);

	let regionen = $state<Region[]>([]);
	let loading = $state(true);
	let saving = $state(false);

	// Regionskürzel als Präfix der Kennung — live aus der gewählten Region abgeleitet (nur Admin).
	const identifierPrefix = $derived(
		regionen.find((r) => r.id === regionId)?.region_full_abbreviation ?? ''
	);

	let loadStarted = false;
	$effect(() => {
		if (auth.initialized && canWrite && !loadStarted) {
			loadStarted = true;
			loadData();
		}
	});

	async function loadData() {
		loading = true;
		try {
			if (isAdmin) {
				regionen = await vereineApi.listRegionen(auth.accessToken!, { leaf_only: true });
			}
			if (!isNew) {
				const v = await vereineApi.getVerein(auth.accessToken!, Number(routeId));
				name = v.name;
				identifier = v.identifier;
				regionId = v.region_id;
				regionName = v.region_name;
				const prefix = v.region_full_abbreviation;
				identifierSuffix = v.identifier.startsWith(prefix)
					? v.identifier.slice(prefix.length)
					: v.identifier;
				website = v.website;
				description = v.description;
				email = v.email;
				founded = v.founded;
				logoUrl = v.logo_url;
				loadBenutzer();
				loadEinladungen();
			} else {
				regionId = regionen[0]?.id ?? null;
			}
		} catch (e) {
			toastFromError(e);
		} finally {
			loading = false;
		}
	}

	async function save() {
		saving = true;
		try {
			const data: UpdateVereinData = { website, description, email, founded };
			if (isAdmin && regionId) {
				data.name = name;
				data.identifier = identifierPrefix + identifierSuffix;
				data.region_id = regionId;
			}
			if (isNew) {
				await vereineApi.createVerein(auth.accessToken!, {
					...data,
					name,
					identifier: identifierPrefix + identifierSuffix,
					region_id: regionId!
				});
				goto('/verwaltung/vereine');
			} else {
				const v = await vereineApi.updateVerein(auth.accessToken!, Number(routeId), data);
				identifier = v.identifier;
				regionName = v.region_name;
				toasts.success($_('vereine.saved'));
			}
		} catch (e) {
			if (e instanceof APIError && e.status === 409) {
				toasts.error($_('vereine.error_duplicate'));
			} else {
				toastFromError(e);
			}
		} finally {
			saving = false;
		}
	}

	// ── Logo ─────────────────────────────────────────────────────────────────
	let logoUrl = $state<string | null>(null);
	let uploadingLogo = $state(false);
	let deletingLogo = $state(false);
	let fileInput = $state<HTMLInputElement | null>(null);

	async function onLogoFileSelected(e: Event) {
		const file = (e.target as HTMLInputElement).files?.[0];
		if (!file || !vereinId) return;
		if (file.size > 2 * 1024 * 1024) {
			toasts.error($_('vereine.logo_error_size'));
			if (fileInput) fileInput.value = '';
			return;
		}
		uploadingLogo = true;
		try {
			const updated = await vereineApi.uploadLogo(auth.accessToken!, vereinId, file);
			logoUrl = updated.logo_url;
		} catch (e) {
			toastFromError(e);
		} finally {
			uploadingLogo = false;
			if (fileInput) fileInput.value = '';
		}
	}

	let confirmLogo = $state(false);
	async function removeLogo() {
		if (!vereinId) return;
		deletingLogo = true;
		try {
			await vereineApi.deleteLogo(auth.accessToken!, vereinId);
			logoUrl = null;
		} catch (e) {
			toastFromError(e);
		} finally {
			deletingLogo = false;
			confirmLogo = false;
		}
	}

	// ── Sportleiter des Vereins und Einladungen ──────────────────────────────
	let vereinBenutzer = $state<VereinBenutzer[]>([]);
	let benutzerLoading = $state(false);
	let removingBenutzerId = $state<number | null>(null);
	let removeBenutzerTarget = $state<VereinBenutzer | null>(null);

	let vereinEinladungen = $state<VereinsEinladung[]>([]);
	let einladungenLoading = $state(false);
	let widerrufendId = $state<number | null>(null);

	let einladungEmail = $state('');
	let sendingEinladung = $state(false);

	// Gegen den ungetrimmten Wert prüfen: führende/nachfolgende Leerzeichen gelten als ungültig.
	const EMAIL_PATTERN = /^\S+@\S+\.\S+$/;
	const einladungEmailValid = $derived(EMAIL_PATTERN.test(einladungEmail));

	async function loadBenutzer() {
		if (!vereinId) return;
		benutzerLoading = true;
		try {
			vereinBenutzer = await vereineApi.listVereinBenutzer(auth.accessToken!, vereinId);
		} catch (e) {
			toastFromError(e);
		} finally {
			benutzerLoading = false;
		}
	}

	async function loadEinladungen() {
		if (!vereinId) return;
		einladungenLoading = true;
		try {
			vereinEinladungen = await vereineApi.listVereinEinladungen(auth.accessToken!, vereinId);
		} catch (e) {
			toastFromError(e);
		} finally {
			einladungenLoading = false;
		}
	}

	async function sendeEinladung() {
		if (!vereinId || !einladungEmailValid) return;
		sendingEinladung = true;
		try {
			const result = await vereineApi.einladen(auth.accessToken!, vereinId, einladungEmail.trim());
			if (result.status === 'zugeordnet') {
				toasts.success($_('vereine.einladung_success_zugeordnet'));
				await loadBenutzer();
			} else {
				toasts.success($_('vereine.einladung_success_eingeladen'));
				await loadEinladungen();
			}
			einladungEmail = '';
		} catch (e) {
			toastFromError(e);
		} finally {
			sendingEinladung = false;
		}
	}

	async function confirmRemoveBenutzer() {
		const target = removeBenutzerTarget;
		if (!target || !vereinId) return;
		removingBenutzerId = target.id;
		try {
			await vereineApi.removeVereinBenutzer(auth.accessToken!, vereinId, target.id);
			vereinBenutzer = vereinBenutzer.filter((u) => u.id !== target.id);
		} catch (e) {
			toastFromError(e);
		} finally {
			removingBenutzerId = null;
			removeBenutzerTarget = null;
		}
	}

	let einladungTarget = $state<VereinsEinladung | null>(null);
	async function widerrufeEinladung() {
		const einladungId = einladungTarget?.id;
		if (!vereinId || !einladungId) return;
		widerrufendId = einladungId;
		try {
			await vereineApi.widerrufeEinladung(auth.accessToken!, vereinId, einladungId);
			vereinEinladungen = vereinEinladungen.filter((e) => e.id !== einladungId);
			toasts.success($_('vereine.einladung_widerrufen_success'));
		} catch (e) {
			toastFromError(e);
		} finally {
			widerrufendId = null;
			einladungTarget = null;
		}
	}
</script>

<Container class="py-4" xl>
	<Breadcrumb
		items={[
			{ label: $_('verwaltung.title'), href: '/verwaltung' },
			{ label: $_('vereine.title'), href: '/verwaltung/vereine' },
			{ label: isNew ? $_('vereine.create_title') : name || '…' }
		]}
	/>

	<Card>
		<CardHeader>
			<h5 class="mb-0">{isNew ? $_('vereine.create_title') : $_('vereine.edit_title')}</h5>
		</CardHeader>
		<CardBody>
			{#if loading}
				<div class="text-center py-4"><Spinner /></div>
			{:else}
				<Form
					onsubmit={(e) => {
						e.preventDefault();
						save();
					}}
				>
					{#if isAdmin}
						<FormGroup>
							<Label for="name">{$_('vereine.name')} *</Label>
							<Input
								id="name"
								type="text"
								bind:value={name}
								placeholder={$_('vereine.name_placeholder')}
								required
								maxlength={50}
							/>
						</FormGroup>

						<FormGroup>
							<Label for="region">{$_('vereine.region')} *</Label>
							<Input id="region" type="select" bind:value={regionId} required>
								{#each regionen as r (r.id)}
									<option value={r.id}>{r.region_name} ({r.region_full_abbreviation})</option>
								{/each}
							</Input>
							{#if regionen.length === 0}
								<div class="form-text text-warning">{$_('vereine.no_regions')}</div>
							{/if}
						</FormGroup>

						<FormGroup>
							<Label for="identifier">{$_('vereine.identifier')} *</Label>
							<div class="input-group">
								<span class="input-group-text font-monospace">{identifierPrefix}</span>
								<Input
									id="identifier"
									type="text"
									bind:value={identifierSuffix}
									placeholder={$_('vereine.identifier_placeholder')}
									required
									pattern={'[A-Z0-9]{1,20}'}
									maxlength={Math.max(1, 20 - identifierPrefix.length)}
									class="font-monospace"
								/>
							</div>
							<div class="form-text text-muted">{$_('vereine.identifier_hint')}</div>
						</FormGroup>
					{:else}
						<!-- Sportleiter: Stammdaten nur lesend (Änderung über den Admin) -->
						<dl class="row mb-3">
							<dt class="col-sm-3">{$_('vereine.name')}</dt>
							<dd class="col-sm-9">{name}</dd>
							<dt class="col-sm-3">{$_('vereine.identifier')}</dt>
							<dd class="col-sm-9"><code>{identifier}</code></dd>
							<dt class="col-sm-3">{$_('vereine.region')}</dt>
							<dd class="col-sm-9">{regionName}</dd>
						</dl>
						<p class="form-text text-muted">{$_('vereine.stammdaten_admin_hint')}</p>
					{/if}

					<FormGroup>
						<Label for="website">{$_('vereine.website')}</Label>
						<Input
							id="website"
							type="url"
							bind:value={website}
							placeholder={$_('vereine.website_placeholder')}
						/>
					</FormGroup>

					<FormGroup>
						<Label for="email">{$_('vereine.email')}</Label>
						<Input
							id="email"
							type="email"
							bind:value={email}
							placeholder={$_('vereine.email_placeholder')}
						/>
					</FormGroup>

					<FormGroup>
						<Label for="founded">{$_('vereine.gegruendet')}</Label>
						<Input
							id="founded"
							type="number"
							bind:value={founded}
							placeholder={$_('vereine.gegruendet_placeholder')}
							min={1000}
							max={2100}
						/>
					</FormGroup>

					<FormGroup>
						<Label for="description">{$_('vereine.description')}</Label>
						<Input id="description" type="textarea" rows={4} bind:value={description} />
					</FormGroup>

					<FormFooter
						{saving}
						disabled={isAdmin && (!name || !identifierSuffix || !regionId)}
						cancelHref="/verwaltung/vereine"
						saveLabel={$_('vereine.save')}
						savingLabel={$_('vereine.saving')}
						cancelLabel={$_('vereine.cancel')}
					/>
				</Form>
			{/if}
		</CardBody>
	</Card>

	{#if !isNew && !loading && vereinId}
		<Card class="mt-4">
			<CardHeader class="fw-semibold">
				<Icon name="envelope" class="me-1" />{$_('mailtexte.title_verein')}
			</CardHeader>
			<CardBody>
				<MailTextsEditor
					scope="vereine"
					ownerId={vereinId}
					canEdit={isAdmin || auth.hasPermission('tournaments.change_tournament')}
				/>
			</CardBody>
		</Card>
	{/if}

	{#if !isNew && !loading}
		<!-- ── Logo ──────────────────────────────────────────────────────────── -->
		<Card class="mt-4">
			<CardHeader class="fw-semibold">
				<Icon name="image" class="me-1" />{$_('vereine.logo_title')}
			</CardHeader>
			<CardBody>
				<div class="d-flex align-items-center gap-4 flex-wrap">
					<div
						class="logo-preview border rounded d-flex align-items-center justify-content-center bg-body-tertiary"
					>
						{#if logoUrl}
							<img src={logoUrl} alt={name} class="logo-img logo-surface" />
						{:else}
							<Icon name="shield" class="text-secondary" style="font-size: 3rem;" />
						{/if}
					</div>
					<div class="d-flex flex-column gap-2">
						<input
							bind:this={fileInput}
							type="file"
							accept="image/jpeg,image/png,image/webp,image/gif"
							class="d-none"
							onchange={onLogoFileSelected}
						/>
						<Button
							color="success"
							size="sm"
							disabled={uploadingLogo}
							onclick={() => fileInput?.click()}
						>
							{#if uploadingLogo}
								<Spinner size="sm" class="me-1" />
							{:else}
								<Icon name="upload" class="me-1" />
							{/if}
							{$_('vereine.logo_upload')}
						</Button>
						{#if logoUrl}
							<Button
								color="outline-danger"
								size="sm"
								disabled={deletingLogo}
								onclick={() => (confirmLogo = true)}
							>
								{#if deletingLogo}
									<Spinner size="sm" class="me-1" />
								{:else}
									<Icon name="trash" class="me-1" />
								{/if}
								{$_('vereine.logo_delete')}
							</Button>
						{/if}
						<p class="text-muted small mb-0">{$_('vereine.logo_hint')}</p>
					</div>
				</div>
			</CardBody>
		</Card>

		<!-- ── Sportleiter und Einladungen ─────────────────────────────────────── -->
		<Card class="mt-4">
			<CardHeader class="fw-semibold">
				<Icon name="person-badge" class="me-1" />{$_('vereine.benutzer_title')}
			</CardHeader>
			<CardBody>
				{#if benutzerLoading}
					<div class="text-center py-3"><Spinner /></div>
				{:else}
					{#if vereinBenutzer.length === 0}
						<p class="text-muted small mb-3">{$_('vereine.benutzer_none')}</p>
					{:else}
						<ul class="list-group list-group-flush mb-3">
							{#each vereinBenutzer as u (u.id)}
								<li class="list-group-item d-flex align-items-center gap-2 px-0">
									<Icon name="person-circle" class="text-secondary flex-shrink-0" />
									<div class="flex-grow-1">
										<span class="fw-semibold">{u.username}</span>
										<span class="text-muted small ms-2">{u.email}</span>
										{#if u.groups.length}
											<div class="d-flex flex-wrap gap-1 mt-1">
												{#each u.groups as g (g)}
													<span class="badge bg-secondary-subtle text-secondary-emphasis">{g}</span>
												{/each}
											</div>
										{/if}
									</div>
									{#if isAdmin || u.id !== auth.user?.id}
										<Button
											id="remove-benutzer-{u.id}"
											color="outline-danger"
											size="sm"
											disabled={removingBenutzerId === u.id}
											onclick={() => (removeBenutzerTarget = u)}
											title={$_('vereine.benutzer_remove')}
										>
											{#if removingBenutzerId === u.id}
												<Spinner size="sm" />
											{:else}
												<Icon name="x-lg" />
											{/if}
										</Button>
									{/if}
								</li>
							{/each}
						</ul>
					{/if}

					<h3 class="h6 mt-4 mb-2">{$_('vereine.einladungen_title')}</h3>
					{#if einladungenLoading}
						<div class="text-center py-3"><Spinner size="sm" /></div>
					{:else if vereinEinladungen.length === 0}
						<p class="text-muted small mb-3">{$_('vereine.einladungen_none')}</p>
					{:else}
						<ul class="list-group list-group-flush mb-3">
							{#each vereinEinladungen as einladung (einladung.id)}
								<li class="list-group-item d-flex align-items-center gap-2 px-0">
									<Icon name="envelope" class="text-secondary flex-shrink-0" />
									<div class="flex-grow-1">
										<span class="fw-semibold">{einladung.email}</span>
										<span class="badge bg-secondary-subtle text-secondary-emphasis ms-2"
											>{einladung.role}</span
										>
										<div class="text-muted small">
											{new Date(einladung.created_at).toLocaleDateString('de-DE')}
										</div>
									</div>
									<Button
										id="widerrufe-einladung-{einladung.id}"
										color="outline-danger"
										size="sm"
										disabled={widerrufendId === einladung.id}
										onclick={() => (einladungTarget = einladung)}
										title={$_('vereine.einladung_widerrufen')}
									>
										{#if widerrufendId === einladung.id}
											<Spinner size="sm" />
										{:else}
											<Icon name="x-lg" />
										{/if}
									</Button>
								</li>
							{/each}
						</ul>
					{/if}

					<div class="d-flex gap-2 align-items-end flex-wrap mt-2">
						<div class="flex-grow-1" style="min-width:200px">
							<label class="form-label small mb-1" for="einladung-email"
								>{$_('vereine.einladung_email')}</label
							>
							<input
								id="einladung-email"
								type="email"
								class="form-control form-control-sm"
								class:is-invalid={einladungEmail.length > 0 && !einladungEmailValid}
								placeholder={$_('vereine.einladung_email_placeholder')}
								bind:value={einladungEmail}
							/>
							{#if einladungEmail.length > 0 && !einladungEmailValid}
								<div class="invalid-feedback d-block">{$_('vereine.einladung_invalid_email')}</div>
							{/if}
						</div>
						<Button
							color="success"
							size="sm"
							disabled={!einladungEmailValid || sendingEinladung}
							onclick={sendeEinladung}
						>
							{#if sendingEinladung}
								<Spinner size="sm" class="me-1" />{$_('vereine.einladung_sending')}
							{:else}
								<Icon name="envelope-plus" class="me-1" />{$_('vereine.einladung_senden')}
							{/if}
						</Button>
					</div>
					<p class="form-text text-muted mt-2 mb-0">{$_('vereine.einladung_hint')}</p>
				{/if}
			</CardBody>
		</Card>
	{/if}
</Container>

<ConfirmModal
	open={removeBenutzerTarget !== null}
	title={$_('vereine.benutzer_remove_confirm_title')}
	message={$_('vereine.benutzer_remove_confirm', {
		values: { username: removeBenutzerTarget?.username ?? '', verein: name }
	})}
	confirmLabel={$_('vereine.benutzer_remove_confirm_label')}
	confirmIcon="person-dash"
	loading={removingBenutzerId !== null}
	onConfirm={confirmRemoveBenutzer}
	onCancel={() => (removeBenutzerTarget = null)}
/>

<ConfirmModal
	open={confirmLogo}
	title={$_('vereine.logo_delete')}
	message={$_('vereine.logo_delete_confirm', { values: { name } })}
	loading={deletingLogo}
	onConfirm={removeLogo}
	onCancel={() => (confirmLogo = false)}
/>

<ConfirmModal
	open={einladungTarget !== null}
	title={$_('vereine.einladung_widerrufen')}
	message={$_('vereine.einladung_widerrufen_confirm', {
		values: { email: einladungTarget?.email ?? '' }
	})}
	confirmLabel={$_('vereine.einladung_widerrufen')}
	confirmIcon="x-lg"
	loading={widerrufendId !== null}
	onConfirm={widerrufeEinladung}
	onCancel={() => (einladungTarget = null)}
/>

<style>
	.logo-preview {
		width: 100px;
		height: 100px;
		flex-shrink: 0;
	}
	.logo-img {
		max-width: 92px;
		max-height: 92px;
		object-fit: contain;
	}
</style>
