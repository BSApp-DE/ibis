<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { goto } from '$app/navigation';
	import { masterdataApi, type Federation } from '$lib/api/masterdata';
	import {
		registrantApi,
		type ArcherInput,
		type MyArcher,
		type MyRegistration
	} from '$lib/api/registrations';
	import { APIError } from '$lib/api/client';
	import { registrant } from '$lib/stores/registrant.svelte';
	import { toasts, toastFromError } from '$lib/stores/toast.svelte';
	import { fmtDate } from '$lib/format';
	import Breadcrumb from '$lib/components/Breadcrumb.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import ConfirmModal from '$lib/components/ConfirmModal.svelte';
	import ArcherForm from '$lib/components/ArcherForm.svelte';
	import DocumentModal from '$lib/components/DocumentModal.svelte';
	import { fmtEuro, registrationState } from '$lib/requirements';
	import { onDestroy } from 'svelte';
	import {
		Container,
		Card,
		CardHeader,
		CardBody,
		Button,
		Badge,
		Spinner,
		Icon,
		Alert,
		Table,
		Modal,
		ModalHeader,
		ModalBody
	} from '@sveltestrap/sveltestrap';

	// „Meine Anmeldungen“ und „Meine Schützen“ des Melders.
	let loading = $state(true);
	let registrations = $state<MyRegistration[]>([]);
	let archers = $state<MyArcher[]>([]);
	let federations = $state<Federation[]>([]);

	let editTarget = $state<MyArcher | null>(null);
	let showArcherModal = $state(false);
	let savingArcher = $state(false);
	let removeTarget = $state<MyArcher | null>(null);
	let cancelTarget = $state<MyRegistration | null>(null);
	let busy = $state(false);

	// Schießzettel hochladen/ansehen
	let uploadTarget = $state<MyRegistration | null>(null);
	let uploadInput = $state<HTMLInputElement | null>(null);
	let uploading = $state<number | null>(null);
	let docView = $state<{ r: MyRegistration; url: string | null } | null>(null);

	function chooseFile(r: MyRegistration) {
		uploadTarget = r;
		uploadInput?.click();
	}

	async function uploadFile(file: File | undefined) {
		const r = uploadTarget;
		if (uploadInput) uploadInput.value = '';
		if (!file || !r) return;
		if (file.size > 10 * 1024 * 1024) {
			toasts.error($_('anmeldung.document_too_large'));
			return;
		}
		uploading = r.id;
		try {
			const updated = await registrantApi.uploadDocument(r.id, file, registrant.token!);
			registrations = registrations.map((x) => (x.id === updated.id ? updated : x));
			toasts.success($_('melder.document_uploaded'));
		} catch (e) {
			toastFromError(e);
		} finally {
			uploading = null;
		}
	}

	async function showDocument(r: MyRegistration) {
		docView = { r, url: null };
		try {
			const blob = await registrantApi.document(r.id, registrant.token!);
			if (docView?.r.id === r.id) docView = { r, url: URL.createObjectURL(blob) };
		} catch (e) {
			docView = null;
			toastFromError(e);
		}
	}

	function closeDocument() {
		if (docView?.url) URL.revokeObjectURL(docView.url);
		docView = null;
	}
	onDestroy(closeDocument);

	const active = $derived(registrations.filter((r) => r.status === 'AKTIV'));
	const cancelled = $derived(registrations.filter((r) => r.status !== 'AKTIV'));
	const docColor: Record<string, string> = {
		OFFEN: 'secondary',
		AKZEPTIERT: 'success',
		ABGELEHNT: 'danger'
	};

	let started = false;
	$effect(() => {
		if (started) return;
		started = true;
		if (!registrant.isLoggedIn) {
			goto('/melder/login');
			return;
		}
		load();
	});

	async function load() {
		loading = true;
		try {
			[registrations, archers, federations] = await Promise.all([
				registrantApi.registrations(registrant.token!),
				registrantApi.archers(registrant.token!),
				masterdataApi.federations()
			]);
		} catch (e) {
			if (e instanceof APIError && e.status === 401) {
				registrant.logout();
				goto('/melder/login');
			} else toastFromError(e);
		} finally {
			loading = false;
		}
	}

	function openArcher(a: MyArcher | null) {
		editTarget = a;
		showArcherModal = true;
	}

	async function saveArcher(data: ArcherInput) {
		savingArcher = true;
		try {
			if (editTarget) {
				const changes: Partial<ArcherInput> = { ...data };
				delete changes.federation_id;
				delete changes.member_no;
				const updated = await registrantApi.updateArcher(editTarget.id, changes, registrant.token!);
				archers = archers.map((a) => (a.id === updated.id ? updated : a));
			} else {
				const created = await registrantApi.addArcher(data, registrant.token!);
				archers = [...archers, created].sort((x, y) => x.last_name.localeCompare(y.last_name));
			}
			showArcherModal = false;
			toasts.success($_('melder.archer_saved'));
		} catch (e) {
			toastFromError(e);
		} finally {
			savingArcher = false;
		}
	}

	async function removeArcher() {
		if (!removeTarget) return;
		busy = true;
		try {
			await registrantApi.removeArcher(removeTarget.id, registrant.token!);
			archers = archers.filter((a) => a.id !== removeTarget!.id);
			removeTarget = null;
		} catch (e) {
			toastFromError(e);
		} finally {
			busy = false;
		}
	}

	async function cancelRegistration() {
		if (!cancelTarget) return;
		busy = true;
		try {
			const updated = await registrantApi.cancel(cancelTarget.id, registrant.token!);
			registrations = registrations.map((r) => (r.id === updated.id ? updated : r));
			cancelTarget = null;
			toasts.success($_('melder.cancelled'));
		} catch (e) {
			toastFromError(e);
		} finally {
			busy = false;
		}
	}

	function logout() {
		registrant.logout();
		goto('/turniere');
	}
</script>

<Container xl class="py-4">
	<Breadcrumb items={[{ label: $_('anmeldung.home'), href: '/' }, { label: $_('melder.title') }]} />
	<PageHeader title={$_('melder.title')}>
		{#snippet actions()}
			<span class="small text-muted">{registrant.email}</span>
			<Button size="sm" color="outline-secondary" onclick={logout}>
				<Icon name="box-arrow-right" class="me-1" />{$_('nav.logout')}
			</Button>
		{/snippet}
	</PageHeader>

	{#if loading}
		<div class="text-center py-5"><Spinner /></div>
	{:else}
		<Card class="mb-4">
			<CardHeader class="fw-semibold d-flex justify-content-between align-items-center">
				<span><Icon name="list-check" class="me-1" />{$_('melder.my_registrations')}</span>
				<Button size="sm" color="success" href="/turniere">
					<Icon name="plus-lg" class="me-1" />{$_('anmeldung.register')}
				</Button>
			</CardHeader>
			<CardBody class="p-0">
				{#if registrations.length === 0}
					<div class="p-3 text-muted">{$_('melder.no_registrations')}</div>
				{:else}
					<Table responsive hover class="mb-0 align-middle">
						<thead>
							<tr>
								<th>{$_('turniere.col_title')}</th>
								<th>{$_('turniere.col_date')}</th>
								<th>{$_('anmeldung.archer')}</th>
								<th>{$_('anmeldung.class')}</th>
								<th>{$_('melder.registration_no')}</th>
								<th>{$_('turniere.col_status')}</th>
								<th></th>
							</tr>
						</thead>
						<tbody>
							{#each [...active, ...cancelled] as r (r.id)}
								<tr class:text-muted={r.status !== 'AKTIV'}>
									<td>
										<a
											href={`/turniere/${r.tournament_id}/${r.has_results ? 'ergebnisse' : 'anmelden'}`}
											class="text-decoration-none"
										>
											{r.tournament_title}
										</a>
										{#if r.has_results}<Badge color="primary" class="ms-1"
												>{$_('ergebnisse.title')}</Badge
											>{/if}
									</td>
									<td class="text-nowrap">{fmtDate(r.tournament_date_from, $locale)}</td>
									<td>{r.last_name}, {r.first_name}</td>
									<td>
										{r.custom_class_name ??
											`${r.competition_class_number} ${r.competition_class_name}`}
										{#if r.is_promoted}<Badge color="info" class="ms-1"
												>{$_('anmeldung.promoted')}</Badge
											>{/if}
										{#if r.forwarding_requested}
											<Badge color="secondary" class="ms-1">{$_('anmeldung.forwarding')}</Badge>
										{/if}
									</td>
									<td class="text-nowrap">{r.reference}</td>
									<td>
										{#if true}
											{@const st = registrationState(r)}
											<Badge color={st.color} class={st.color === 'warning' ? 'text-dark' : ''}
												>{$_(`melder.state_${st.key}`)}</Badge
											>
										{/if}
									</td>
									<td class="text-end">
										{#if r.can_cancel}
											<Button
												size="sm"
												color="outline-danger"
												onclick={() => (cancelTarget = r)}
												title={$_('melder.cancel_registration')}
											>
												<Icon name="x-circle" />
											</Button>
										{/if}
									</td>
								</tr>
								{#if r.status !== 'STORNIERT' && (r.requires_document || r.fee_amount || r.rejection_reason)}
									<tr class="small">
										<td colspan="7" class="border-top-0 pt-0 ps-4 text-body-secondary">
											{#if r.rejection_reason}
												<div class="text-danger">
													<Icon name="x-octagon" class="me-1" />{r.rejection_reason}
												</div>
											{/if}
											{#each r.open_items as item (item)}
												<div>
													<Icon name="hourglass-split" class="me-1" />{$_(`melder.open_${item}`)}
												</div>
											{/each}
											{#if r.document_status === 'ABGELEHNT' && r.document_reject_reason}
												<div class="text-danger">
													{$_('melder.document_rejected_reason')}: {r.document_reject_reason}
												</div>
											{/if}
											{#if r.fee_amount}
												<div>
													<Icon name="cash-coin" class="me-1" />{$_('anmeldung.fee')}:
													<strong>{fmtEuro(r.fee_amount, $locale)}</strong>
													{#if r.affiliation_name}({r.affiliation_name}){/if}
													{#if Number(r.fee_amount) === 0}
														· {$_('melder.fee_free')}
													{:else if r.fee_on_site}
														· {$_('anmeldung.fee_on_site_short')}
													{:else if r.payment_confirmed_at}
														· <span class="text-success">{$_('melder.payment_received')}</span>
													{:else if r.status === 'AKTIV' && r.requires_payment}
														· {$_('melder.payment_purpose')}:
														<strong class="user-select-all">{r.payment_purpose}</strong>
													{/if}
												</div>
											{/if}
											{#if r.requires_document}
												<div class="d-flex flex-wrap align-items-center gap-2 mt-1">
													<span>
														<Icon name="file-earmark-image" class="me-1" />{$_(
															'anmeldung.document'
														)}:
														{#if r.has_document}
															<Badge color={docColor[r.document_status] ?? 'secondary'}
																>{$_(`melder.doc_${r.document_status}`)}</Badge
															>
														{:else}
															{$_('melder.doc_missing')}
														{/if}
													</span>
													{#if r.has_document}
														<Button
															size="sm"
															color="link"
															class="p-0"
															onclick={() => showDocument(r)}
														>
															{$_('melder.doc_show')}
														</Button>
													{/if}
													{#if r.can_upload}
														<Button
															size="sm"
															color="outline-primary"
															disabled={uploading === r.id}
															onclick={() => chooseFile(r)}
														>
															{#if uploading === r.id}<Spinner size="sm" class="me-1" />{:else}<Icon
																	name="upload"
																	class="me-1"
																/>{/if}
															{r.has_document ? $_('melder.doc_replace') : $_('melder.doc_upload')}
														</Button>
													{/if}
												</div>
											{/if}
										</td>
									</tr>
								{/if}
							{/each}
						</tbody>
					</Table>
				{/if}
			</CardBody>
		</Card>

		<Card>
			<CardHeader class="fw-semibold d-flex justify-content-between align-items-center">
				<span><Icon name="people" class="me-1" />{$_('melder.my_archers')}</span>
				<Button size="sm" color="success" onclick={() => openArcher(null)}>
					<Icon name="plus-lg" class="me-1" />{$_('melder.new_archer')}
				</Button>
			</CardHeader>
			<CardBody class="p-0">
				{#if archers.length === 0}
					<div class="p-3 text-muted">{$_('melder.no_archers')}</div>
				{:else}
					<Table responsive hover class="mb-0 align-middle">
						<thead>
							<tr>
								<th>{$_('melder.last_name')}, {$_('melder.first_name')}</th>
								<th>{$_('melder.birth_year')}</th>
								<th>{$_('melder.member_no')}</th>
								<th>{$_('melder.club')}</th>
								<th></th>
							</tr>
						</thead>
						<tbody>
							{#each archers as a (a.id)}
								<tr>
									<td>
										{a.last_name}, {a.first_name}
										{#if a.promotion_target}
											<Badge color="info" class="ms-1">
												{$_(
													a.promotion_target === 'MASTER'
														? 'melder.promotion_master'
														: 'melder.promotion_hd'
												)}
											</Badge>
										{/if}
									</td>
									<td>{a.birth_year}</td>
									<td class="text-nowrap">{a.federation_code} {a.member_no}</td>
									<td>{a.club_name}</td>
									<td class="text-end text-nowrap">
										<Button
											size="sm"
											color="outline-primary"
											class="me-1"
											onclick={() => openArcher(a)}
										>
											<Icon name="pencil" />
										</Button>
										<Button size="sm" color="outline-danger" onclick={() => (removeTarget = a)}>
											<Icon name="trash" />
										</Button>
									</td>
								</tr>
							{/each}
						</tbody>
					</Table>
				{/if}
			</CardBody>
		</Card>
		<input
			bind:this={uploadInput}
			type="file"
			class="d-none"
			accept="image/jpeg,image/png,image/webp,application/pdf,.pdf"
			onchange={(e) => uploadFile((e.target as HTMLInputElement).files?.[0])}
		/>
		<DocumentModal
			open={docView !== null}
			url={docView?.url ?? null}
			contentType={docView?.r.document_content_type ?? ''}
			title={docView
				? `${docView.r.document_filename} – ${docView.r.last_name}, ${docView.r.first_name}`
				: ''}
			onClose={closeDocument}
		/>
		<Alert color="light" class="border small mt-3 mb-0">
			<Icon name="shield-lock" class="me-1" />{$_('melder.privacy_hint')}
		</Alert>
	{/if}
</Container>

<Modal isOpen={showArcherModal} toggle={() => (showArcherModal = false)} size="lg">
	<ModalHeader toggle={() => (showArcherModal = false)}>
		{editTarget ? $_('melder.edit_archer') : $_('melder.new_archer')}
	</ModalHeader>
	<ModalBody>
		{#if showArcherModal}
			{#key editTarget?.id}
				<ArcherForm
					{federations}
					archer={editTarget}
					saving={savingArcher}
					onsave={saveArcher}
					oncancel={() => (showArcherModal = false)}
				/>
			{/key}
		{/if}
	</ModalBody>
</Modal>

<ConfirmModal
	open={removeTarget !== null}
	title={$_('melder.remove_archer')}
	message={$_('melder.remove_archer_confirm', {
		values: { name: removeTarget ? `${removeTarget.first_name} ${removeTarget.last_name}` : '' }
	})}
	loading={busy}
	onConfirm={removeArcher}
	onCancel={() => (removeTarget = null)}
/>

<ConfirmModal
	open={cancelTarget !== null}
	title={$_('melder.cancel_registration')}
	message={$_('melder.cancel_confirm', {
		values: {
			name: cancelTarget ? `${cancelTarget.first_name} ${cancelTarget.last_name}` : '',
			tournament: cancelTarget?.tournament_title ?? ''
		}
	})}
	confirmLabel={$_('melder.cancel_registration')}
	confirmIcon="x-circle"
	loading={busy}
	onConfirm={cancelRegistration}
	onCancel={() => (cancelTarget = null)}
/>
