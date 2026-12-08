# This file contains the calculations behind the future planting
# comparisons. It turns assumptions about future delivery into
# figures that can be compared.

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

MEASURES = {
    'Trees': ('trees_recorded', 'trees_values_present', 'trees'),
    'Project area': ('area_ha_recorded', 'area_values_present', 'ha'),
    'Hedgerows': ('hedgerow_m_recorded', 'hedgerow_values_present', 'm'),
}
FEATURES = {
    'Trees recorded': 'Number of Trees',
    'Project area (ha)': 'Gross Area (Ha)',
    'Hedgerow length (m)': 'Hedgerow Planted (m)',
    'Distance to woodland (m)': 'nearest_nfi_woodland_m',
    'Distance to priority habitat (m)': 'nearest_priority_habitat_m',
    'Area deprivation decile': 'imd_decile',
    'Area population (2024)': 'population_2024',
}


def project_delivery(annual, start, end, horizon, growth, selected):
    """Mean of explicitly selected annual records; no implicit zero-filled years."""
    if not selected or any(name not in MEASURES for name in selected):
        raise ValueError('Choose at least one valid delivery measure.')
    if not np.isfinite(growth) or start > end or horizon < 1 or growth < -100:
        raise ValueError('Check the baseline, horizon and annual change.')
    baseline = annual[annual['Planting Year'].between(start, end)]
    expected = set(range(start, end + 1))
    if set(baseline['Planting Year']) != expected or baseline['Planting Year'].duplicated().any():
        raise ValueError('Every baseline year needs exactly one annual record; missing years are not assumed to be zero.')
    rows = []
    anchor = int(annual['Planting Year'].max())
    for name in selected:
        column, coverage, unit = MEASURES[name]
        values = pd.to_numeric(baseline[column], errors='coerce')
        if not np.isfinite(values).all() or (values < 0).any() or pd.to_numeric(baseline[coverage], errors='coerce').fillna(0).le(0).any():
            raise ValueError(f'{name}: baseline contains years without valid recorded measurements.')
        rate = float(values.mean())
        total = 0.0
        for step in range(1, horizon + 1):
            delivery = rate * (1 + growth / 100) ** (step - 1)
            total += delivery
            rows.append(dict(year=anchor + step, measure=name, unit=unit,
                             annual_delivery=delivery, additional_delivery=total,
                             baseline_mean=rate, baseline_start=start, baseline_end=end,
                             annual_change_pct=growth))
    return pd.DataFrame(rows)


def spatial_clusters(projects, radius, minimum):
    if radius <= 0 or minimum < 2:
        raise ValueError('Use a positive radius and at least two neighbouring projects.')
    xy = projects[['Eastings', 'Northings']].apply(pd.to_numeric, errors='coerce')
    valid = np.isfinite(xy).all(axis=1)
    if not valid.any():
        raise ValueError('No usable British National Grid coordinates.')
    result = projects.loc[valid].copy()
    labels = DBSCAN(eps=radius, min_samples=minimum).fit_predict(xy.loc[valid])
    result['cluster'] = ['Unclustered' if x == -1 else f'Cluster {x+1}' for x in labels]
    result['radius_m'] = radius
    result['minimum_neighbours_including_self'] = minimum
    return result, int((~valid).sum())


def similar_clusters(projects, fields, k):
    if not fields:
        raise ValueError('Select at least one characteristic.')
    numeric = projects[fields].apply(pd.to_numeric, errors='coerce').replace([np.inf, -np.inf], np.nan)
    valid = numeric.notna().all(axis=1)
    x = numeric.loc[valid]
    varying = x.columns[x.nunique() > 1].tolist()
    if not varying:
        raise ValueError('The selected characteristics have no variation in complete records.')
    if k < 2 or len(x.drop_duplicates(subset=varying)) < k:
        raise ValueError('There are too few distinct complete records for this number of groups.')
    labels = KMeans(n_clusters=k, n_init=20, random_state=42).fit_predict(StandardScaler().fit_transform(x[varying]))
    result = projects.loc[valid].copy()
    result['cluster'] = [f'Group {x+1}' for x in labels]
    return result, int((~valid).sum()), varying


AREA_FEATURES = {
    'Population (2024)': 'population_2024',
    'Overall deprivation decile': 'imd_decile',
    'Income deprivation decile': 'income_decile',
    'Employment deprivation decile': 'employment_decile',
    'Health deprivation decile': 'health_decile',
    'Recorded projects per 10,000 residents': 'projects_per_10k_residents',
    'Median project distance to woodland (m)': 'median_woodland_distance_m',
    'Median project distance to habitat (m)': 'median_habitat_distance_m',
}


def independent_scenario(annual, start, end, horizon, assumptions):
    """Each measure has its own annual rate multiplier and subsequent growth."""
    if not assumptions:
        raise ValueError('Select at least one delivery measure.')
    parts = []
    for name, settings in assumptions.items():
        multiplier = float(settings['multiplier'])
        if not np.isfinite(multiplier) or multiplier < 0:
            raise ValueError('Delivery multipliers must be finite and non-negative.')
        result = project_delivery(annual, start, end, horizon, float(settings['growth_pct']), [name])
        result['baseline_multiplier'] = multiplier
        result['annual_delivery'] *= multiplier
        result['additional_delivery'] *= multiplier
        if not np.isfinite(result['additional_delivery']).all():
            raise ValueError('Scenario overflow: reduce the assumptions.')
        parts.append(result)
    return pd.concat(parts, ignore_index=True)


def grouping_quality(result, fields):
    """Sampled silhouette in the same standardised space as K-means."""
    values = result[fields].apply(pd.to_numeric, errors='raise')
    groups = result['cluster']
    if not 1 < groups.nunique() < len(result):
        return None
    return float(silhouette_score(StandardScaler().fit_transform(values), groups,
                                  sample_size=min(1000, len(result)), random_state=42))
