# This file prepares comparisons between planting and the areas
# where people live. It uses information such as population,
# deprivation and whether an area is rural or urban.

from pathlib import Path
import json
import numpy as np
import pandas as pd

GOLD, ROSE, PURPLE = '#f4e09d', '#d299a0', '#613f78'
NO_DATA = '#c9cec7'
SCALE = [[0, GOLD], [.5, ROSE], [1, PURPLE]]


def colour(fraction):
    if pd.isna(fraction):
        return NO_DATA
    fraction = max(0., min(1., float(fraction)))
    stops = [(244, 224, 157), (210, 153, 160), (97, 63, 120)]
    segment = 0 if fraction <= .5 else 1
    weight = fraction * 2 - segment
    return '#' + ''.join(f'{round(a + (b-a)*weight):02x}' for a,b in zip(stops[segment],stops[segment+1]))


def decile_colour(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return NO_DATA
    return colour((10-value)/9) if np.isfinite(value) and value.is_integer() and 1 <= value <= 10 else NO_DATA


def checked_areas(frame):
    """Normalise explicit fields; missing values remain unknown, never zero."""
    frame = frame.copy()
    aliases = {'LSOA21CD':'lsoa_code','LSOA21NM':'lsoa_name',
               'urban_rural_flag':'urban_rural','health_deprivation_decile':'health_decile'}
    for old,new in aliases.items():
        if new not in frame and old in frame:
            frame = frame.rename(columns={old:new})
    required = {'lsoa_code','lsoa_name','project_count'}
    if not required.issubset(frame):
        raise ValueError('The area summary needs LSOA codes, names and project counts.')
    if frame.lsoa_code.isna().any() or frame.lsoa_code.astype(str).str.strip().eq('').any() or frame.lsoa_code.duplicated().any():
        raise ValueError('Area codes are missing or duplicated; comparisons have been stopped.')
    for field in ['project_count','population_2024','imd_decile','health_decile']:
        frame[field] = pd.to_numeric(frame[field],errors='coerce') if field in frame else np.nan
    c = frame.project_count
    if (c.dropna().lt(0) | c.dropna().mod(1).ne(0)).any():
        raise ValueError('Area project counts must be non-negative whole numbers.')
    frame.loc[~np.isfinite(frame.population_2024) | frame.population_2024.lt(0),'population_2024'] = np.nan
    for field in ['imd_decile','health_decile']:
        v=frame[field]
        frame.loc[~v.between(1,10) | v.mod(1).ne(0),field]=np.nan
    if 'urban_rural' not in frame:
        frame['urban_rural']='Not recorded'
    frame['urban_rural']=frame.urban_rural.fillna('Not recorded').astype(str)
    frame['projects_per_10k']=np.where(frame.population_2024.gt(0),10000*frame.project_count/frame.population_2024,np.nan)
    return frame


def load_areas(root):
    root=Path(root)
    table=root/'outputs/landscape_communities/landscape_context_by_lsoa.csv'
    layer=root/'data/processed/app/layers/cornwall_lsoa_context.geojson'
    doc=json.loads(layer.read_text()) if layer.is_file() else None
    if table.is_file():
        frame=checked_areas(pd.read_csv(table))
    elif doc and doc.get('features'):
        frame=checked_areas(pd.DataFrame([f['properties'] for f in doc['features']]))
    else:
        raise FileNotFoundError('The prepared Cornwall area summary is not available.')
    if doc:
        props=[f['properties'] for f in doc.get('features',[])]
        keys=[str(p.get('lsoa_code','')) for p in props]
        if len(set(keys))!=len(keys) or set(keys)!=set(frame.lsoa_code.astype(str)):
            raise ValueError('Map boundaries and area summary have different LSOA codes. Rebuild them together.')
        expected=frame.set_index('lsoa_code').project_count
        for p in props:
            count=pd.to_numeric(p.get('project_count'),errors='coerce')
            want=expected.loc[p['lsoa_code']]
            if not ((pd.isna(count) and pd.isna(want)) or count==want):
                raise ValueError('Map project counts disagree with the area summary. Rebuild them together.')
    names=root/'data/processed/app/lsoa_display_names.csv'
    frame['display_name']=frame.lsoa_name
    if names.is_file():
        lookup=pd.read_csv(names)
        if {'lsoa_name','display_name'}.issubset(lookup) and not lookup.lsoa_name.duplicated().any():
            frame['display_name']=frame.lsoa_name.map(lookup.set_index('lsoa_name').display_name).fillna(frame.lsoa_name)
    return frame,doc


def summarise(frame, group):
    """Ratios of sums, with the same areas in each numerator and denominator."""
    records=[]
    for label,sub in frame.groupby(group,dropna=True,observed=True,sort=True):
        count=sub.project_count.dropna()
        eligible=sub.loc[sub.project_count.notna() & sub.population_2024.gt(0)]
        population=eligible.population_2024.sum()
        records.append({group:label,'areas':len(sub),'known_counts':len(count),
                        'with_projects':int(count.gt(0).sum()),'zero_projects':int(count.eq(0).sum()),
                        'projects':count.sum(min_count=1),'population':population if len(eligible) else np.nan,
                        'rate_areas':len(eligible),'rate_projects':eligible.project_count.sum() if len(eligible) else np.nan,
                        'projects_per_10k':10000*eligible.project_count.sum()/population if population>0 else np.nan,
                        'coverage_pct':100*count.gt(0).sum()/len(count) if len(count) else np.nan})
    return pd.DataFrame(records)


def proximity_estimates(root, areas, mapped_count=None):
    """Only use complete area-weighted outputs consistent with this area inventory."""
    root=Path(root)
    path=root/'outputs/people_access/population_near_planting_by_lsoa.csv'
    report=root/'outputs/people_access/people_access_analysis_report.json'
    if not path.is_file() or not report.is_file():
        return None,'The prepared population proximity estimates are not available.'
    meta=json.loads(report.read_text())
    checks=meta.get('checks',{})
    if not all(checks.get(k) is True for k in ['all_area_populations_valid','overlapping_buffers_merged','estimates_increase_with_distance','estimates_do_not_exceed_population']):
        return None,'The population proximity output has not passed all preparation checks.'
    if mapped_count is not None and meta.get('mappable_projects')!=mapped_count:
        return None,'The population estimates use a different set of mapped projects. They need updating before comparison.'
    data=pd.read_csv(path)
    fields={'lsoa_name','distance_m','resident_population','area_fraction_within_distance','estimated_residents_near_project_points'}
    if not fields.issubset(data) or data.duplicated(['lsoa_name','distance_m']).any():
        return None,'The population proximity table is incomplete or contains repeated area records.'
    if areas.lsoa_name.duplicated().any():
        return None,'Area names are not unique enough to match the population estimates safely.'
    lookup=areas.set_index('lsoa_name').population_2024
    numeric=list(fields-{'lsoa_name'})
    data[numeric]=data[numeric].apply(pd.to_numeric,errors='coerce')
    if not np.isfinite(data[numeric].to_numpy()).all() or data.distance_m.le(0).any():
        return None,'The population proximity table contains missing or invalid measurements.'
    if not data.area_fraction_within_distance.between(0,1).all() or data.resident_population.lt(0).any():
        return None,'The population proximity table contains invalid population or overlap values.'
    records=[]
    for distance,sub in data.groupby('distance_m',sort=True):
        if set(sub.lsoa_name)!=set(lookup.index) or not np.allclose(sub.resident_population,sub.lsoa_name.map(lookup),atol=.01):
            return None,'The population estimates do not match the current Cornwall area population summary.'
        expected=sub.resident_population*sub.area_fraction_within_distance
        if not np.allclose(expected,sub.estimated_residents_near_project_points,atol=.01):
            return None,'The population estimates do not agree with their recorded area overlaps.'
        total=float(sub.resident_population.sum())
        estimate=float(expected.sum())
        records.append({'distance_m':int(distance),'estimated_residents':estimate,'population':total,'share_pct':100*estimate/total if total>0 else np.nan})
    result=pd.DataFrame(records)
    if result.empty or result.estimated_residents.diff().dropna().lt(-.01).any():
        return None,'The population estimates do not increase consistently with distance.'
    return result,None
