# This file prepares the figures used to compare planting delivery.
# It turns individual project records into summaries that help show
# how delivery is spread across different areas.

import numpy as np
import pandas as pd

ID='Planting Number'
MEASURES={'Projects':None,'Recorded trees':'Number of Trees','Recorded project area (ha)':'Gross Area (Ha)','Recorded hedgerow (km)':'Hedgerow Planted (m)'}


def summarise(frame,by):
    groups=frame.groupby(by,dropna=False,sort=False)
    result=groups[ID].nunique().rename('Projects').to_frame()
    for label,field in MEASURES.items():
        if field:
            result[label]=groups[field].sum(min_count=1)/(1000 if field=='Hedgerow Planted (m)' else 1)
            result[label+' · records with measurements']=groups[field].count()
    return result.reset_index()


def label_summary(frame,links,field):
    joined=frame.merge(links,on=ID,how='inner',validate='one_to_many')
    return summarise(joined,field)


def annual_summary(frame):
    dated=frame.loc[frame['Planting Year'].notna()].copy()
    dated['Year']=dated['Planting Year'].astype(int)
    return summarise(dated,'Year').sort_values('Year')


def population_comparison(frame,areas,group='urban_rural_flag'):
    """Use all area denominators, including areas with no selected projects."""
    if areas.LSOA21CD.duplicated().any():raise ValueError('Duplicate LSOA denominator.')
    population=pd.to_numeric(areas.population_2024,errors='coerce')
    if population.isna().any() or not np.isfinite(population).all() or population.le(0).any():raise ValueError('Invalid population denominator.')
    counts=frame.loc[frame.LSOA21CD.isin(areas.LSOA21CD)].groupby('LSOA21CD')[ID].nunique()
    context=areas.copy()
    context['Selected projects']=context.LSOA21CD.map(counts).fillna(0).astype(int)
    context['population_2024']=population
    context[group]=context[group].fillna('Not recorded').astype(str)
    groups=context.groupby(group,dropna=False)
    output=groups.agg(projects=('Selected projects','sum'),population=('population_2024','sum'),lsoas=('LSOA21CD','nunique')).reset_index()
    output['Projects per 10,000 residents']=10000*output.projects/output.population
    if 'land_area_km2' in context and context.land_area_km2.notna().all() and context.land_area_km2.gt(0).all():
        denominator=groups.land_area_km2.sum()
        output=output.join(denominator.rename('Boundary area (km²)'),on=group)
        output['Projects per km²']=output.projects/output['Boundary area (km²)']
    return output,context


def funding_type_links(frame,types,funding):
    selected=types.loc[types[ID].isin(frame[ID])].merge(funding,on=ID,how='inner',validate='many_to_many')
    selected=selected.drop_duplicates([ID,'planting_type','funding_source'])
    return selected.groupby(['funding_source','planting_type'])[ID].nunique().rename('Projects listing both labels').reset_index()
