<script lang="ts">
	import { _ } from 'svelte-i18n';
	import type { TournamentForm } from '$lib/tournamentForm.svelte';
	import FieldError from './FieldError.svelte';
	import {
		Alert,
		Button,
		Card,
		CardBody,
		CardHeader,
		Col,
		FormGroup,
		Icon,
		Input,
		Label,
		Row,
		Table
	} from '@sveltestrap/sveltestrap';

	// Reiter „Anmeldung“: alles, was der Melder sieht oder erfüllen muss (01, 3.3.2).
	let { form }: { form: TournamentForm } = $props();
</script>

<Row class="gx-4">
	<Col lg="6">
		<Card class="mb-4">
			<CardHeader class="fw-semibold"
				><Icon name="person-check" class="me-1" />{$_('turniere.section_access')}</CardHeader
			>
			<CardBody>
				<FormGroup>
					<Input
						id="is_public"
						type="switch"
						bind:checked={form.isPublic}
						label={$_('turniere.is_public')}
					/>
					<div class="form-text">{$_('turniere.is_public_hint')}</div>
				</FormGroup>
				<FormGroup class="mb-0">
					<Input
						id="allow_multiple_starts"
						type="switch"
						bind:checked={form.allowMultipleStarts}
						label={$_('turniere.allow_multiple_starts')}
					/>
				</FormGroup>
			</CardBody>
		</Card>
		<Card class="mb-4">
			<CardHeader class="fw-semibold"
				><Icon name="file-earmark-check" class="me-1" />{$_(
					'turniere.section_document'
				)}</CardHeader
			>
			<CardBody>
				<FormGroup>
					<Input
						id="requires_document"
						type="switch"
						bind:checked={form.requiresDocument}
						label={$_('turniere.requires_document')}
					/>
					<div class="form-text">{$_('turniere.requires_document_hint')}</div>
				</FormGroup>
				{#if form.requiresDocument}
					<FormGroup>
						<Label for="document_hint">{$_('turniere.document_hint')}</Label>
						<Input
							id="document_hint"
							type="text"
							bind:value={form.documentHint}
							maxlength={300}
							placeholder={$_('turniere.document_hint_placeholder')}
						/>
					</FormGroup>
				{/if}
			</CardBody>
		</Card>
	</Col>
	<Col lg="6">
		<Card class="mb-4">
			<CardHeader class="fw-semibold"
				><Icon name="cash-coin" class="me-1" />{$_('turniere.section_fee')}</CardHeader
			>
			<CardBody
				><FormGroup>
					<Input
						id="fee_enabled"
						type="switch"
						bind:checked={form.feeEnabled}
						label={$_('turniere.fee_enabled')}
					/>
				</FormGroup>
				{#if form.feeEnabled}
					<FormGroup>
						<Input
							id="fee_on_site"
							type="checkbox"
							bind:checked={form.feeOnSite}
							label={$_('turniere.fee_on_site')}
						/>
						<div class="form-text">
							{form.feeOnSite ? $_('turniere.fee_on_site_hint') : $_('turniere.fee_transfer_hint')}
						</div>
					</FormGroup>
					<FormGroup>
						<Input
							id="use_affiliations"
							type="checkbox"
							checked={form.useAffiliations}
							onchange={(e) =>
								form.toggleAffiliations(
									(e.target as HTMLInputElement).checked,
									$_('turniere.affiliation_default_member'),
									$_('turniere.affiliation_default_external')
								)}
							label={$_('turniere.use_affiliations')}
						/>
					</FormGroup>
					<Table size="sm" class="align-middle mb-2">
						<thead>
							<tr>
								{#if form.useAffiliations}<th>{$_('turniere.affiliation')}</th>{/if}
								<th>{$_('turniere.fee_youth')} (€)</th>
								<th>{$_('turniere.fee_adult')} (€)</th>
								{#if form.useAffiliations}<th></th>{/if}
							</tr>
						</thead>
						<tbody>
							{#each form.feeRows as row, i (i)}
								<tr>
									{#if form.useAffiliations}
										<td>
											<Input
												bsSize="sm"
												bind:value={row.name}
												id={`fee_name_${i}`}
												invalid={!!form.error(`fee_name_${i}`)}
												maxlength={60}
												required
												aria-label={$_('turniere.affiliation')}
											/><FieldError {form} field={`fee_name_${i}`} />
										</td>
									{/if}
									<td>
										<Input
											bsSize="sm"
											type="number"
											min={0}
											step={0.5}
											bind:value={row.youth}
											id={`fee_youth_${i}`}
											invalid={!!form.error(`fee_youth_${i}`)}
											aria-label={$_('turniere.fee_youth')}
										/><FieldError {form} field={`fee_youth_${i}`} />
									</td>
									<td>
										<Input
											bsSize="sm"
											type="number"
											min={0}
											step={0.5}
											bind:value={row.adult}
											id={`fee_adult_${i}`}
											invalid={!!form.error(`fee_adult_${i}`)}
											aria-label={$_('turniere.fee_adult')}
										/><FieldError {form} field={`fee_adult_${i}`} />
									</td>
									{#if form.useAffiliations}
										<td class="text-end">
											<Button
												type="button"
												size="sm"
												color="outline-danger"
												disabled={form.feeRows.length <= 1}
												onclick={() => (form.feeRows = form.feeRows.filter((_, j) => j !== i))}
												title={$_('turniere.affiliation_remove')}
											>
												<Icon name="trash" />
											</Button>
										</td>
									{/if}
								</tr>
							{/each}
						</tbody>
					</Table>
					{#if form.useAffiliations}
						<Button
							type="button"
							size="sm"
							color="outline-secondary"
							disabled={form.feeRows.length >= 10}
							onclick={() =>
								(form.feeRows = [...form.feeRows, { name: '', youth: null, adult: null }])}
						>
							<Icon name="plus-lg" class="me-1" />{$_('turniere.affiliation_add')}
						</Button>
					{/if}
					<div class="form-text">{$_('turniere.fee_groups_hint')}</div>
				{/if}
			</CardBody>
		</Card>
	</Col>
</Row>
{#if form.requiresDocument || (form.feeEnabled && !form.feeOnSite)}
	<Alert color="light" class="border small">
		<Icon name="info-circle" class="me-1" />{$_('turniere.requirements_hint')}
	</Alert>
{/if}
