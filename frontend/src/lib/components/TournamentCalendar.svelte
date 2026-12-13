<script lang="ts">
	import { _, locale } from 'svelte-i18n';
	import { Button, ButtonGroup, Icon, Spinner } from '@sveltestrap/sveltestrap';
	import { publicTournamentsApi, type PublicTournament } from '$lib/api/registrations';
	import { toastFromError } from '$lib/stores/toast.svelte';

	// Monatskalender der öffentlichen Turniere (Startseite). Mehrtägige Turniere stehen an jedem Tag.
	// Klick führt zur Anmeldeseite des Turniers bzw. zu den freigegebenen Ergebnissen.

	const pad = (n: number) => String(n).padStart(2, '0');
	const iso = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
	const today = iso(new Date());

	let month = $state(new Date(new Date().getFullYear(), new Date().getMonth(), 1));
	let tournaments = $state<PublicTournament[]>([]);
	let loading = $state(false);

	/** Wochen (Mo–So), die den Monat abdecken */
	const weeks = $derived.by(() => {
		const y = month.getFullYear();
		const m = month.getMonth();
		const offset = (month.getDay() + 6) % 7; // Tage bis zum Montag davor
		const days = offset + new Date(y, m + 1, 0).getDate();
		const out: Date[][] = [];
		for (let w = 0; w < Math.ceil(days / 7); w++) {
			out.push(Array.from({ length: 7 }, (_v, i) => new Date(y, m, 1 - offset + w * 7 + i)));
		}
		return out;
	});

	const weekdays = $derived.by(() => {
		const monday = new Date(2024, 0, 1); // ein Montag
		return Array.from({ length: 7 }, (_v, i) =>
			new Date(monday.getFullYear(), 0, 1 + i).toLocaleDateString($locale ?? 'de', {
				weekday: 'short'
			})
		);
	});
	const title = $derived(
		month.toLocaleDateString($locale ?? 'de', { month: 'long', year: 'numeric' })
	);

	$effect(() => {
		const from = iso(weeks[0][0]);
		const to = iso(weeks[weeks.length - 1][6]);
		loading = true;
		publicTournamentsApi
			.list({ from, to })
			.then((list) => (tournaments = list))
			.catch(toastFromError)
			.finally(() => (loading = false));
	});

	function on(day: Date) {
		const d = iso(day);
		return tournaments.filter((t) => t.date_from <= d && d <= t.date_to);
	}

	function shift(delta: number) {
		month = new Date(month.getFullYear(), month.getMonth() + delta, 1);
	}
</script>

<div class="d-flex align-items-center justify-content-between mb-2">
	<ButtonGroup size="sm">
		<Button color="outline-secondary" onclick={() => shift(-1)} title={$_('home.prev_month')}>
			<Icon name="chevron-left" />
		</Button>
		<Button
			color="outline-secondary"
			onclick={() => (month = new Date(new Date().getFullYear(), new Date().getMonth(), 1))}
		>
			{$_('home.today')}
		</Button>
		<Button color="outline-secondary" onclick={() => shift(1)} title={$_('home.next_month')}>
			<Icon name="chevron-right" />
		</Button>
	</ButtonGroup>
	<h3 class="h6 mb-0 text-capitalize">
		{title}
		{#if loading}<Spinner size="sm" class="ms-2" />{/if}
	</h3>
</div>

<div class="table-responsive">
	<table class="table table-bordered table-sm mb-0 calendar">
		<thead>
			<tr>
				{#each weekdays as w (w)}
					<th class="text-center small fw-semibold">{w}</th>
				{/each}
			</tr>
		</thead>
		<tbody>
			{#each weeks as week (iso(week[0]))}
				<tr>
					{#each week as day (iso(day))}
						{@const items = on(day)}
						<td
							class:text-body-tertiary={day.getMonth() !== month.getMonth()}
							class:bg-primary-subtle={iso(day) === today}
						>
							<div class="small text-end">{day.getDate()}</div>
							{#each items as t (t.id)}
								<a
									href={`/turniere/${t.id}/${t.has_results ? 'ergebnisse' : 'anmelden'}`}
									class="d-block small text-truncate rounded px-1 mb-1 text-decoration-none"
									class:bg-primary={t.registration_open}
									class:text-white={t.registration_open}
									class:bg-secondary-subtle={!t.registration_open}
									class:text-body={!t.registration_open}
									title={`${t.title} · ${t.location}`}
								>
									{t.title}
								</a>
							{/each}
						</td>
					{/each}
				</tr>
			{/each}
		</tbody>
	</table>
</div>

<style>
	/* Gleich breite Tage mit Mindesthöhe; Bootstrap hat dafür keine Utility */
	.calendar {
		table-layout: fixed;
		min-width: 640px;
	}
	.calendar td {
		height: 5.5rem;
		vertical-align: top;
	}
</style>
