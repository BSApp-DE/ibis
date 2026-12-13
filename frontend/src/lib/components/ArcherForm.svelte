<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { Button, Col, FormGroup, Input, Label, Row, Spinner } from '@sveltestrap/sveltestrap';
	import type { Federation } from '$lib/api/masterdata';
	import type { ArcherInput, MyArcher, PromotionTarget } from '$lib/api/registrations';

	// Schütze anlegen/bearbeiten („Meine Schützen“). Verband und Mitgliedsnummer sind nach dem
	// Anlegen fest, weil sie den Schützen eindeutig bestimmen.
	interface Props {
		federations: Federation[];
		archer?: MyArcher | null;
		saving?: boolean;
		onsave: (data: ArcherInput) => void;
		oncancel?: () => void;
	}
	let { federations, archer = null, saving = false, onsave, oncancel }: Props = $props();

	const thisYear = new Date().getFullYear();
	// svelte-ignore state_referenced_locally
	let federationId = $state(
		archer?.federation_id ?? federations.find((f) => f.is_default)?.id ?? federations[0]?.id ?? 0
	);
	// svelte-ignore state_referenced_locally
	let memberNo = $state(archer?.member_no ?? '');
	// svelte-ignore state_referenced_locally
	let lastName = $state(archer?.last_name ?? '');
	// svelte-ignore state_referenced_locally
	let firstName = $state(archer?.first_name ?? '');
	// svelte-ignore state_referenced_locally
	let birthYear = $state<number | null>(archer?.birth_year ?? null);
	// svelte-ignore state_referenced_locally
	let gender = $state<'M' | 'W'>(archer?.gender ?? 'M');
	// svelte-ignore state_referenced_locally
	let clubName = $state(archer?.club_name ?? '');
	// svelte-ignore state_referenced_locally
	let promotionTarget = $state<PromotionTarget>(archer?.promotion_target ?? '');

	const federation = $derived(federations.find((f) => f.id === Number(federationId)));
	const memberNoValid = $derived.by(() => {
		if (!federation || !memberNo.trim()) return true;
		const normalized = memberNo.replace(/[\s./-]/g, '');
		try {
			return new RegExp(federation.member_no_pattern).test(normalized);
		} catch {
			return true;
		}
	});

	function submit(e: SubmitEvent) {
		e.preventDefault();
		if (!birthYear || !memberNoValid) return;
		onsave({
			federation_id: Number(federationId),
			member_no: memberNo.trim(),
			last_name: lastName.trim(),
			first_name: firstName.trim(),
			birth_year: Number(birthYear),
			gender,
			club_name: clubName.trim(),
			promotion_target: promotionTarget
		});
	}
</script>

<form onsubmit={submit}>
	<Row>
		<Col sm="5">
			<FormGroup>
				<Label for="af-fed">{$_('melder.federation')} *</Label>
				<Input id="af-fed" type="select" bind:value={federationId} disabled={!!archer}>
					{#each federations as f (f.id)}
						<option value={f.id}>{f.code} – {f.name}</option>
					{/each}
				</Input>
			</FormGroup>
		</Col>
		<Col sm="7">
			<FormGroup>
				<Label for="af-no">{$_('melder.member_no')} *</Label>
				<Input
					id="af-no"
					bind:value={memberNo}
					required
					disabled={!!archer}
					invalid={!memberNoValid}
					autocomplete="off"
				/>
				{#if federation?.member_no_hint}
					<div class="form-text">{federation.member_no_hint}</div>
				{/if}
			</FormGroup>
		</Col>
	</Row>
	<Row>
		<Col sm="6">
			<FormGroup>
				<Label for="af-first">{$_('melder.first_name')} *</Label>
				<Input id="af-first" bind:value={firstName} required maxlength={100} />
			</FormGroup>
		</Col>
		<Col sm="6">
			<FormGroup>
				<Label for="af-last">{$_('melder.last_name')} *</Label>
				<Input id="af-last" bind:value={lastName} required maxlength={100} />
			</FormGroup>
		</Col>
	</Row>
	<Row>
		<Col sm="4">
			<FormGroup>
				<Label for="af-year">{$_('melder.birth_year')} *</Label>
				<Input
					id="af-year"
					type="number"
					min={1900}
					max={thisYear}
					bind:value={birthYear}
					required
				/>
			</FormGroup>
		</Col>
		<Col sm="4">
			<FormGroup>
				<Label for="af-gender">{$_('melder.gender')} *</Label>
				<Input id="af-gender" type="select" bind:value={gender}>
					<option value="M">{$_('melder.gender_m')}</option>
					<option value="W">{$_('melder.gender_w')}</option>
				</Input>
			</FormGroup>
		</Col>
		<Col sm="4">
			<FormGroup>
				<Label for="af-promo">{$_('melder.promotion')}</Label>
				<Input id="af-promo" type="select" bind:value={promotionTarget}>
					<option value="">{$_('melder.promotion_none')}</option>
					<option value="MASTER">{$_('melder.promotion_master')}</option>
					<option value="HERREN_DAMEN">{$_('melder.promotion_hd')}</option>
				</Input>
			</FormGroup>
		</Col>
	</Row>
	<FormGroup>
		<Label for="af-club">{$_('melder.club')}</Label>
		<Input id="af-club" bind:value={clubName} maxlength={200} />
	</FormGroup>
	<div class="form-text mb-3">{$_('melder.promotion_hint')}</div>
	<div class="d-flex gap-2 justify-content-end">
		{#if oncancel}
			<Button type="button" color="secondary" outline onclick={oncancel}
				>{$_('melder.cancel')}</Button
			>
		{/if}
		<Button type="submit" color="primary" disabled={saving || !memberNoValid}>
			{#if saving}<Spinner size="sm" class="me-1" />{/if}{$_('melder.save_archer')}
		</Button>
	</div>
</form>
