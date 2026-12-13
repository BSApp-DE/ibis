<script lang="ts">
	import { _ } from 'svelte-i18n';
	import { Alert, Table } from '@sveltestrap/sveltestrap';
	import type { PublicResults } from '$lib/api/results';
	import { formatValue } from '$lib/resultValue';

	// Rangliste je Wertung, gleich für Sportleiter (Vorschau) und Öffentlichkeit.
	let { results }: { results: PublicResults } = $props();
</script>

{#if results.groups.length === 0}
	<Alert color="secondary">{$_('ergebnisse.empty')}</Alert>
{/if}
{#each results.groups as g (g.title)}
	<section class="mb-4">
		<h2 class="h5">{g.title}</h2>
		<Table responsive size="sm" class="align-middle mb-0">
			<thead>
				<tr>
					<th style="width: 4rem">{$_('ergebnisse.rank')}</th>
					<th>{$_('teilnehmer.col_name')}</th>
					<th style="width: 30%">{$_('melder.club')}</th>
					<th class="text-end" style="width: 14%">{results.value1_label}</th>
					{#if results.value2_enabled}<th class="text-end" style="width: 14%"
							>{results.value2_label}</th
						>{/if}
				</tr>
			</thead>
			<tbody>
				{#each g.rows as r, i (i)}
					<tr class:text-muted={r.status !== 'OK'}>
						<td class="fw-semibold">{r.rank ?? '–'}</td>
						<td>
							{r.last_name}, {r.first_name}
							<!-- eigene Klasse nur nennen, wenn sie von der Wertung abweicht (zusammengelegte Klassen) -->
							{#if !g.title.endsWith(r.class_label) && !g.title.includes(' – ')}
								<span class="small text-muted ms-1">{r.class_label}</span>
							{/if}
						</td>
						<td>{r.club_name}</td>
						{#if r.status === 'OK'}
							<td class="text-end">{formatValue(r.value_1, results.value1_type)}</td>
							{#if results.value2_enabled}
								<td class="text-end">{formatValue(r.value_2, results.value2_type)}</td>
							{/if}
						{:else}
							<td class="text-end small" colspan={results.value2_enabled ? 2 : 1}>
								{$_(`ergebnisse.status_${r.status}`)}
							</td>
						{/if}
					</tr>
				{/each}
			</tbody>
		</Table>
	</section>
{/each}
