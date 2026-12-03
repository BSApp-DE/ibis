"""Rollen-Scoping für Vereine (aus Bennu übernommen, ohne Ligaleiter/Ausrichter)."""


def compute_volles_kuerzel_map(regions: list) -> dict:
    """Berechnet {region_id: volles_kuerzel} ohne N+1-Queries."""
    id_map = {r.id: r for r in regions}
    cache: dict[int, str] = {}

    def get_kuerzel(rid: int, seen: frozenset = frozenset()) -> str:
        if rid in cache:
            return cache[rid]
        r = id_map.get(rid)
        if r is None or rid in seen:
            return ''
        if r.region_uebergeordnet_id is None:
            result = r.region_kuerzel
        else:
            result = get_kuerzel(r.region_uebergeordnet_id, seen | {rid}) + r.region_kuerzel
        cache[rid] = result
        return result

    return {r.id: get_kuerzel(r.id) for r in regions}


def is_sportleiter(user) -> bool:
    """Sportleiter = Nicht-Staff mit der Diskriminator-Permission `manage_own_verein`."""
    return not user.is_staff and user.has_perm('vereinsverwaltung.manage_own_verein')


def sportleiter_verein_ids(user) -> set[int]:
    """Vereine, denen der User als Mitarbeiter zugeordnet ist."""
    return set(user.zugeordnete_vereine.values_list('id', flat=True))
