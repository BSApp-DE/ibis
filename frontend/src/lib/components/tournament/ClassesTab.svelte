<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { VALUE_TYPES, type ClassTemplate } from '$lib/api/tournaments';
	import type { CompetitionClass } from '$lib/api/masterdata';
	import type { TournamentForm } from '$lib/tournamentForm.svelte';
	import TournamentClasses from '$lib/components/TournamentClasses.svelte';
	import FieldError from './FieldError.svelte';
	import {
		Card,
		CardBody,
		CardHeader,
		Col,
		FormGroup,
		Icon,
		Input,
		Label,
		Row
	} from '@sveltestrap/sveltestrap';

	// Reiter „Klassen & Wertung“: wer startet, wer weitergemeldet werden kann und was erfasst wird.
	interface Props {
		form: TournamentForm;
		classes: CompetitionClass[];
		templates: ClassTemplate[];
		onDeleteTemplate: (t: ClassTemplate) => void;
	}
	let { form, classes, templates, onDeleteTemplate }: Props = $props();
</script>

<Row class="gx-4">
	<Col lg="8">
		<Card class="mb-4">
			<CardHeader class="fw-semibold"
				><Icon name="list-check" class="me-1" />{$_('turniere.section_classes')}</CardHeader
			>
			<CardBody>
				<TournamentClasses
					{classes}
					bind:excluded={form.excludedClassIds}
					bind:customs={form.customClasses}
					{templates}
					usesPeg={form.competitionType === 'FELD' || form.competitionType === '3D'}
					forwardingEnabled={form.forwardingEnabled}
					{onDeleteTemplate}
				/>
			</CardBody>
		</Card>
	</Col>
	<Col lg="4">
		<Card class="mb-4">
			<CardHeader class="fw-semibold"
				><Icon name="forward" class="me-1" />{$_('turniere.section_forwarding')}</CardHeader
			>
			<CardBody
				><FormGroup>
					<Input
						id="forwarding_enabled"
						type="switch"
						bind:checked={form.forwardingEnabled}
						label={$_('turniere.forwarding_enabled')}
					/>
					<div class="form-text">{$_('turniere.forwarding_enabled_hint')}</div>
				</FormGroup>
				{#if form.forwardingEnabled}
					<FormGroup>
						<Label for="forwarding_target">{$_('turniere.forwarding_target')}</Label>
						<Input
							id="forwarding_target"
							type="text"
							bind:value={form.forwardingTarget}
							maxlength={100}
							placeholder={$_('turniere.forwarding_target_placeholder')}
						/>
					</FormGroup>
				{/if}
			</CardBody>
		</Card>
		{#if form.kind !== 'LIGA'}
			<Card class="mb-4">
				<CardHeader class="fw-semibold">
					<Icon name="123" class="me-1" />{$_('turniere.section_values')}
				</CardHeader>
				<CardBody>
					<Row>
						<Col sm="6" lg="12">
							<FormGroup>
								<Label for="value1_label">{$_('turniere.value1_label')} *</Label>
								<Input
									id="value1_label"
									invalid={!!form.error('value1_label')}
									type="text"
									bind:value={form.value1Label}
									required
									maxlength={30}
								/>
								<FieldError {form} field="value1_label" />
							</FormGroup>
						</Col>
						<Col sm="6" lg="12">
							<FormGroup>
								<Label for="value1_type">{$_('turniere.value_type')}</Label>
								<Input id="value1_type" type="select" bind:value={form.value1Type}>
									{#each VALUE_TYPES as v (v)}
										<option value={v}>{$_(`turniere.value_types.${v}`)}</option>
									{/each}
								</Input>
							</FormGroup>
						</Col>
					</Row>
					<FormGroup>
						<Input
							id="value2_enabled"
							type="switch"
							bind:checked={form.value2Enabled}
							label={$_('turniere.value2_enabled')}
						/>
					</FormGroup>
					{#if form.value2Enabled}
						<Row>
							<Col sm="6" lg="12">
								<FormGroup class="mb-0">
									<Label for="value2_label">{$_('turniere.value2_label')} *</Label>
									<Input
										id="value2_label"
										invalid={!!form.error('value2_label')}
										type="text"
										bind:value={form.value2Label}
										required
										maxlength={30}
									/>
									<FieldError {form} field="value2_label" />
								</FormGroup>
							</Col>
							<Col sm="6" lg="12">
								<FormGroup class="mb-0">
									<Label for="value2_type">{$_('turniere.value_type')}</Label>
									<Input id="value2_type" type="select" bind:value={form.value2Type}>
										{#each VALUE_TYPES as v (v)}
											<option value={v}>{$_(`turniere.value_types.${v}`)}</option>
										{/each}
									</Input>
								</FormGroup>
							</Col>
						</Row>
					{/if}
				</CardBody>
			</Card>
		{/if}
	</Col>
</Row>
