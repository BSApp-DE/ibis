<script lang="ts">
	import { _ } from 'svelte-i18n';
	import {
		Badge,
		Button,
		Dropdown,
		DropdownItem,
		DropdownMenu,
		DropdownToggle,
		FormGroup,
		Icon,
		Input,
		Label,
		Modal,
		ModalBody,
		ModalFooter,
		ModalHeader,
		Table
	} from '@sveltestrap/sveltestrap';
	import type { CompetitionClass } from '$lib/api/masterdata';
	import type { ClassTemplate, CustomClass } from '$lib/api/tournaments';

	// Wettkampfklassen eines Turniers (01, 3.2.1): alle WSV-Klassen vorbelegt, einzelne abwählbar;
	// eigene Klassen = Wahlklassen auf Basis von WSV-Klassen, aus den Vorlagen des Vereins übernehmbar.
	interface Props {
		/** WSV-Klassen mit Jahrgängen (Sportjahr des Turniers) und Entfernung/Auflage (Wettkampf) */
		classes: CompetitionClass[];
		excluded: number[];
		customs: CustomClass[];
		templates: ClassTemplate[];
		/** Feld/3D: Pflock statt Auflage */
		usesPeg: boolean;
		forwardingEnabled: boolean;
		onDeleteTemplate: (t: ClassTemplate) => void;
	}
	let {
		classes,
		excluded = $bindable(),
		customs = $bindable(),
		templates,
		usesPeg,
		forwardingEnabled,
		onDeleteTemplate
	}: Props = $props();

	const byId = $derived(new Map(classes.map((c) => [c.id, c])));
	const disciplines = $derived.by(() => {
		const out: { code: string; name: string; classes: CompetitionClass[] }[] = [];
		for (const c of classes) {
			let d = out.find((x) => x.code === c.discipline_code);
			if (!d) out.push((d = { code: c.discipline_code, name: c.discipline_name, classes: [] }));
			d.classes.push(c);
		}
		return out;
	});
	const allowedCount = $derived(classes.filter((c) => !excluded.includes(c.id)).length);

	let showList = $state(false);

	function setAllowed(ids: number[], allowed: boolean) {
		const rest = excluded.filter((id) => !ids.includes(id));
		excluded = allowed ? rest : [...rest, ...ids];
	}

	const classLabel = (c: CompetitionClass) => `${c.number} ${c.name}`;
	function baseSummary(ids: number[]) {
		const numbers = ids
			.map((id) => byId.get(id)?.number)
			.filter((n): n is number => n !== undefined)
			.sort((a, b) => a - b);
		return numbers.length > 6
			? `${numbers.slice(0, 6).join(', ')} … (${numbers.length})`
			: numbers.join(', ');
	}
	const setupLabel = (c: { distance_label: string; face: string; peg: string }) =>
		[c.distance_label, c.face, c.peg].filter(Boolean).join(' · ');

	// ── Eigene Klasse bearbeiten ─────────────────────────────────────────────
	let editIndex = $state<number | null>(null); // -1 = neu
	let draft = $state<CustomClass>(emptyDraft());
	let draftDiscipline = $state('');

	function emptyDraft(): CustomClass {
		return {
			name: '',
			base_class_ids: [],
			distance_label: '',
			face: '',
			peg: '',
			forwarding_allowed: false
		};
	}

	function openEditor(index: number, source?: CustomClass | ClassTemplate) {
		editIndex = index;
		const s = source ?? (index >= 0 ? customs[index] : undefined);
		draft = s
			? {
					id: index >= 0 ? customs[index].id : undefined,
					name: s.name,
					base_class_ids: [...s.base_class_ids],
					distance_label: s.distance_label,
					face: s.face,
					peg: s.peg,
					forwarding_allowed: s.forwarding_allowed
				}
			: emptyDraft();
		const first = byId.get(draft.base_class_ids[0]);
		draftDiscipline = first?.discipline_code ?? disciplines[0]?.code ?? '';
	}

	const draftClasses = $derived(disciplines.find((d) => d.code === draftDiscipline)?.classes ?? []);
	const nameTaken = $derived(
		customs.some(
			(c, i) => i !== editIndex && c.name.trim().toLowerCase() === draft.name.trim().toLowerCase()
		)
	);
	const draftValid = $derived(!!draft.name.trim() && draft.base_class_ids.length > 0 && !nameTaken);

	function toggleBase(id: number, on: boolean) {
		const rest = draft.base_class_ids.filter((x) => x !== id);
		draft.base_class_ids = on ? [...rest, id] : rest;
	}

	function saveDraft() {
		if (!draftValid || editIndex === null) return;
		const value = { ...draft, name: draft.name.trim() };
		if (editIndex >= 0) {
			value.registration_count = customs[editIndex].registration_count;
			customs = customs.map((c, i) => (i === editIndex ? value : c));
		} else {
			customs = [...customs, value];
		}
		editIndex = null;
	}

	function removeCustom(index: number) {
		customs = customs.filter((_c, i) => i !== index);
	}

	const unusedTemplates = $derived(
		templates.filter((t) => !customs.some((c) => c.name.toLowerCase() === t.name.toLowerCase()))
	);
</script>

<p class="small text-muted mb-2">{$_('turniere.classes_hint')}</p>
<div class="d-flex align-items-center gap-2 mb-3">
	<span>
		{$_('turniere.classes_count', { values: { count: allowedCount, total: classes.length } })}
	</span>
	<Button type="button" size="sm" color="link" class="p-0" onclick={() => (showList = !showList)}>
		<Icon name={showList ? 'chevron-up' : 'chevron-down'} class="me-1" />{showList
			? $_('turniere.classes_hide')
			: $_('turniere.classes_edit')}
	</Button>
</div>

{#if showList}
	<div class="border rounded mb-3 overflow-auto" style="max-height: 420px">
		<Table size="sm" class="mb-0 small align-middle">
			<tbody>
				{#each disciplines as d (d.code)}
					{@const ids = d.classes.map((c) => c.id)}
					<tr class="table-light">
						<th colspan="3">
							{d.name}
							<span class="fw-normal text-muted ms-1">
								({ids.filter((id) => !excluded.includes(id)).length}/{ids.length})
							</span>
						</th>
						<th class="text-end text-nowrap fw-normal">
							<Button
								type="button"
								size="sm"
								color="link"
								class="p-0 me-2"
								onclick={() => setAllowed(ids, true)}
							>
								{$_('turniere.classes_all')}
							</Button>
							<Button
								type="button"
								size="sm"
								color="link"
								class="p-0"
								onclick={() => setAllowed(ids, false)}
							>
								{$_('turniere.classes_none')}
							</Button>
						</th>
					</tr>
					{#each d.classes as c (c.id)}
						<tr class:text-muted={excluded.includes(c.id)}>
							<td style="width: 2rem">
								<Input
									id={`cls-${c.id}`}
									type="checkbox"
									checked={!excluded.includes(c.id)}
									onchange={(e) => setAllowed([c.id], (e.target as HTMLInputElement).checked)}
								/>
							</td>
							<td><label for={`cls-${c.id}`}>{classLabel(c)}</label></td>
							<td class="text-nowrap">{c.birth_years_label}</td>
							<td class="text-nowrap text-end">{c.setup_label}</td>
						</tr>
					{/each}
				{/each}
			</tbody>
		</Table>
	</div>
{/if}

<h6 class="mt-3">{$_('turniere.custom_classes')}</h6>
<p class="small text-muted mb-2">{$_('turniere.custom_hint')}</p>
{#if customs.length > 0}
	<Table size="sm" responsive class="small align-middle">
		<thead>
			<tr>
				<th>{$_('turniere.custom_name')}</th>
				<th>{$_('turniere.custom_base')}</th>
				<th>{usesPeg ? $_('turniere.custom_setup_peg') : $_('turniere.custom_setup')}</th>
				{#if forwardingEnabled}<th>{$_('turniere.custom_forwarding_short')}</th>{/if}
				<th></th>
			</tr>
		</thead>
		<tbody>
			{#each customs as c, i (c.id ?? `new-${i}`)}
				<tr>
					<td>
						{c.name}
						{#if c.registration_count}
							<Badge color="secondary" class="ms-1"
								>{$_('turniere.custom_registrations', {
									values: { count: c.registration_count }
								})}</Badge
							>
						{/if}
					</td>
					<td>{baseSummary(c.base_class_ids)}</td>
					<td>{setupLabel(c)}</td>
					{#if forwardingEnabled}
						<td>
							<Icon
								name={c.forwarding_allowed ? 'check-lg' : 'x-lg'}
								class={c.forwarding_allowed ? 'text-success' : 'text-muted'}
							/>
						</td>
					{/if}
					<td class="text-end text-nowrap">
						<Button
							type="button"
							size="sm"
							color="outline-secondary"
							title={$_('turniere.custom_edit')}
							onclick={() => openEditor(i)}
						>
							<Icon name="pencil" />
						</Button>
						<Button
							type="button"
							size="sm"
							color="outline-danger"
							disabled={!!c.registration_count}
							title={c.registration_count
								? $_('turniere.custom_has_registrations')
								: $_('turniere.custom_delete')}
							onclick={() => removeCustom(i)}
						>
							<Icon name="trash" />
						</Button>
					</td>
				</tr>
			{/each}
		</tbody>
	</Table>
{/if}
<div class="d-flex flex-wrap gap-2">
	<Button type="button" size="sm" color="outline-primary" onclick={() => openEditor(-1)}>
		<Icon name="plus-lg" class="me-1" />{$_('turniere.custom_add')}
	</Button>
	{#if templates.length > 0}
		<Dropdown size="sm">
			<DropdownToggle caret color="outline-secondary" size="sm">
				<Icon name="bookmark" class="me-1" />{$_('turniere.custom_from_template')}
			</DropdownToggle>
			<DropdownMenu>
				{#if unusedTemplates.length === 0}
					<DropdownItem disabled>{$_('turniere.templates_all_used')}</DropdownItem>
				{/if}
				{#each unusedTemplates as t (t.id)}
					<div class="d-flex align-items-center">
						<DropdownItem onclick={() => openEditor(-1, t)}>
							{t.name}
							<span class="text-muted small ms-1">{setupLabel(t)}</span>
						</DropdownItem>
						<Button
							type="button"
							size="sm"
							color="link"
							class="text-danger px-2"
							title={$_('turniere.template_delete')}
							onclick={() => onDeleteTemplate(t)}
						>
							<Icon name="trash" />
						</Button>
					</div>
				{/each}
			</DropdownMenu>
		</Dropdown>
	{/if}
</div>

<Modal isOpen={editIndex !== null} toggle={() => (editIndex = null)} size="lg" scrollable>
	<ModalHeader toggle={() => (editIndex = null)}>
		{editIndex === -1 ? $_('turniere.custom_add') : $_('turniere.custom_edit')}
	</ModalHeader>
	<ModalBody>
		<FormGroup>
			<Label for="cc-name">{$_('turniere.custom_name')} *</Label>
			<Input
				id="cc-name"
				bind:value={draft.name}
				maxlength={100}
				placeholder={$_('turniere.custom_name_placeholder')}
				invalid={nameTaken}
				feedback={nameTaken ? $_('turniere.custom_name_taken') : undefined}
			/>
		</FormGroup>
		<div class="row g-2">
			<FormGroup class="col-sm-4">
				<Label for="cc-distance">{$_('turniere.custom_distance')}</Label>
				<Input
					id="cc-distance"
					bind:value={draft.distance_label}
					maxlength={20}
					placeholder="18 m"
				/>
			</FormGroup>
			{#if usesPeg}
				<FormGroup class="col-sm-4">
					<Label for="cc-peg">{$_('turniere.custom_peg')}</Label>
					<Input id="cc-peg" bind:value={draft.peg} maxlength={10} placeholder="blau" />
				</FormGroup>
			{:else}
				<FormGroup class="col-sm-4">
					<Label for="cc-face">{$_('turniere.custom_face')}</Label>
					<Input id="cc-face" bind:value={draft.face} maxlength={20} placeholder="40 cm" />
				</FormGroup>
			{/if}
		</div>
		<FormGroup check class="mb-3">
			<Input
				id="cc-forwarding"
				type="checkbox"
				bind:checked={draft.forwarding_allowed}
				label={$_('turniere.custom_forwarding')}
			/>
			<div class="form-text">{$_('turniere.custom_forwarding_hint')}</div>
		</FormGroup>

		<Label>{$_('turniere.custom_base')} *</Label>
		<div class="form-text mt-0 mb-2">{$_('turniere.custom_base_hint')}</div>
		<div class="d-flex flex-wrap gap-2 mb-2">
			<Input type="select" bsSize="sm" style="max-width: 220px" bind:value={draftDiscipline}>
				{#each disciplines as d (d.code)}
					{@const n = d.classes.filter((c) => draft.base_class_ids.includes(c.id)).length}
					<option value={d.code}>{d.name}{n ? ` (${n})` : ''}</option>
				{/each}
			</Input>
			<Button
				type="button"
				size="sm"
				color="link"
				onclick={() => draftClasses.forEach((c) => toggleBase(c.id, true))}
			>
				{$_('turniere.classes_all')}
			</Button>
			<Button
				type="button"
				size="sm"
				color="link"
				onclick={() => draftClasses.forEach((c) => toggleBase(c.id, false))}
			>
				{$_('turniere.classes_none')}
			</Button>
		</div>
		<div class="border rounded overflow-auto" style="max-height: 300px">
			<Table size="sm" class="mb-0 small align-middle">
				<tbody>
					{#each draftClasses as c (c.id)}
						<tr>
							<td style="width: 2rem">
								<Input
									id={`base-${c.id}`}
									type="checkbox"
									checked={draft.base_class_ids.includes(c.id)}
									onchange={(e) => toggleBase(c.id, (e.target as HTMLInputElement).checked)}
								/>
							</td>
							<td><label for={`base-${c.id}`}>{classLabel(c)}</label></td>
							<td class="text-nowrap">{c.birth_years_label}</td>
							<td class="text-nowrap text-end text-muted">{c.setup_label}</td>
						</tr>
					{/each}
				</tbody>
			</Table>
		</div>
		<div class="small text-muted mt-1">
			{$_('turniere.custom_base_selected', { values: { count: draft.base_class_ids.length } })}
		</div>
	</ModalBody>
	<ModalFooter>
		<Button type="button" color="secondary" onclick={() => (editIndex = null)}
			>{$_('admin.cancel')}</Button
		>
		<Button type="button" color="primary" disabled={!draftValid} onclick={saveDraft}>
			{$_('turniere.custom_apply')}
		</Button>
	</ModalFooter>
</Modal>
