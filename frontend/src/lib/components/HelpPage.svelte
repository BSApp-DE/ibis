<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { _ } from 'svelte-i18n';
	import { auth } from '$lib/stores/auth.svelte';
	import { appConfig } from '$lib/stores/config.svelte';
	import type { HelpContent, HelpSection } from '$lib/help';
	import PageHeader from './PageHeader.svelte';
	import { Alert, Button, Card, CardBody, Container, Icon } from '@sveltestrap/sveltestrap';

	// Hilfeseite: Inhaltsverzeichnis links, Abschnitte mit Schritten, Hinweisen und Fragen rechts.
	interface Props {
		content: HelpContent;
		/** Verweis auf die andere Hilfeseite */
		children?: Snippet;
	}
	let { content, children }: Props = $props();

	const canManageUsers = $derived(!!(auth.user?.is_staff || auth.hasPermission('auth.view_user')));
	const visible = (s: HelpSection) =>
		(s.only !== 'registration' || appConfig.allowRegistration) &&
		(s.only !== 'admin' || canManageUsers);
	const sections = $derived(content.sections.filter(visible));

	// Der Abschnitt ist beim ersten Sprung des Browsers evtl. noch nicht da
	onMount(() => {
		const id = window.location.hash.slice(1);
		if (id) document.getElementById(id)?.scrollIntoView();
	});
</script>

<!-- `**fett**` als <strong>, ohne HTML aus den Texten zu übernehmen -->
{#snippet rich(text: string)}
	{#each text.split('**') as part, i (i)}{#if i % 2}<strong>{part}</strong>{:else}{part}{/if}{/each}
{/snippet}

<Container xl class="py-4">
	<PageHeader title={content.title} />
	<p class="lead fs-6">{content.intro}</p>
	{#if children}{@render children()}{/if}

	<div class="row g-4">
		<div class="col-lg-3">
			<nav class="sticky-lg-top toc d-print-none" aria-label={$_('hilfe.contents')}>
				<div class="small text-muted mb-2">{$_('hilfe.contents')}</div>
				<ul class="list-unstyled mb-0">
					{#each sections as s (s.id)}
						<li>
							<a href="#{s.id}" class="d-flex gap-2 py-1 text-decoration-none">
								<Icon name={s.icon} class="text-secondary" />{s.title}
							</a>
						</li>
					{/each}
				</ul>
			</nav>
		</div>

		<div class="col-lg-9">
			{#each sections as s (s.id)}
				<section id={s.id} class="mb-4">
					<Card>
						<CardBody class="p-md-4">
							<h2 class="h5 mb-3">
								<Icon name={s.icon} class="text-primary me-2" />{s.title}
							</h2>
							{#if s.intro}<p>{@render rich(s.intro)}</p>{/if}
							{#if s.steps}
								<ol>
									{#each s.steps as step, i (i)}<li class="mb-2">{@render rich(step)}</li>{/each}
								</ol>
							{/if}
							{#if s.points}
								<ul>
									{#each s.points as point, i (i)}<li class="mb-2">{@render rich(point)}</li>{/each}
								</ul>
							{/if}
							{#if s.faq}
								{#each s.faq as item (item.q)}
									<details class="border-bottom py-2">
										<summary class="fw-semibold">{item.q}</summary>
										<p class="mt-2 mb-1">{@render rich(item.a)}</p>
									</details>
								{/each}
							{/if}
							{#if s.note}
								<Alert color="info" class="mt-3 mb-0">
									<Icon name="info-circle" class="me-2" />{@render rich(s.note)}
								</Alert>
							{/if}
							{#if s.links}
								<div class="d-flex flex-wrap gap-2 mt-3 d-print-none">
									{#each s.links as link (link.href)}
										<Button color="outline-primary" size="sm" href={link.href}>
											{link.label}<Icon name="arrow-right" class="ms-1" />
										</Button>
									{/each}
								</div>
							{/if}
						</CardBody>
					</Card>
				</section>
			{/each}
		</div>
	</div>
</Container>

<style>
	/* Abstand zur fest stehenden Navigationsleiste */
	section {
		scroll-margin-top: 80px;
	}
	.toc {
		top: 80px;
	}
	summary {
		cursor: pointer;
	}
</style>
