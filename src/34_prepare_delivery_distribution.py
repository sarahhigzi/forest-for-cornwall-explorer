# This script prepares the data used to show how planting delivery
# is distributed. It puts the records into a form the dashboard
# can use to compare delivery between areas.

import hashlib
import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
pd.options.future.infer_string=False

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/delivery_distribution'
METRICS=['Number of Trees','Gross Area (Ha)','Hedgerow Planted (m)']


def check_ids(frame,column,label):
    if frame[column].isna().any() or frame[column].astype(str).str.strip().eq('').any() or frame[column].duplicated().any():
        raise ValueError(label+' must have one non-empty unique identifier per row.')


def original_lsoa_areas(areas):
    """Return an explicit status if original boundaries cannot be validated."""
    folder=ROOT/'data/raw/boundaries/lsoa_2021'
    candidates=sorted(folder.rglob('*.gpkg')) if folder.exists() else []
    if len(candidates)!=1:
        return None,{'ready':False,'reason':'Expected one original LSOA GeoPackage in data/raw/boundaries/lsoa_2021.','candidates':[str(p.relative_to(ROOT)) for p in candidates]}
    import geopandas as gpd
    import pyogrio
    path=candidates[0]
    matches=[]
    for layer,geometry in pyogrio.list_layers(path):
        if geometry and 'LSOA21CD' in pyogrio.read_info(path,layer=layer)['fields']:matches.append(layer)
    if len(matches)!=1: return None,{'ready':False,'reason':'Original LSOA layer not identified uniquely.'}
    codes=areas.LSOA21CD.astype(str).tolist()
    if not all(re.fullmatch('[A-Z0-9]+',code) for code in codes):raise ValueError('Unexpected LSOA code.')
    clause=','.join("'"+code+"'" for code in codes)
    polygons=gpd.read_file(path,layer=matches[0],where=f'LSOA21CD IN ({clause})',engine='pyogrio')
    if polygons.crs is None:raise ValueError('LSOA source CRS is missing.')
    check_ids(polygons,'LSOA21CD','Original LSOAs')
    if set(polygons.LSOA21CD)!=set(codes):raise ValueError('Original LSOA boundaries do not match every context area.')
    polygons=polygons.to_crs(27700)
    if polygons.geometry.isna().any() or polygons.geometry.is_empty.any():raise ValueError('Missing LSOA geometry.')
    polygons.geometry=polygons.geometry.make_valid()
    result=polygons[['LSOA21CD']].copy()
    result['land_area_km2']=polygons.geometry.area/1_000_000
    if not np.isfinite(result.land_area_km2).all() or result.land_area_km2.le(0).any():raise ValueError('Invalid LSOA areas.')
    return pd.DataFrame(result),{'ready':True,'source':str(path.relative_to(ROOT)),'layer':str(matches[0]),'calculation_crs':'EPSG:27700','basis':'Original LSOA boundary area; includes the mapped extent of each boundary, not a separate usable-planting-land measure.'}


def main():
    source=ROOT/'data/processed/planting_all_audited.csv'
    spatial_path=ROOT/'outputs/waterbody_classification/planting_with_waterbody_classification.csv'
    area_path=ROOT/'outputs/landscape_communities/landscape_context_by_lsoa.csv'
    projects=pd.read_csv(source,low_memory=False)
    spatial=pd.read_csv(spatial_path,low_memory=False)
    areas=pd.read_csv(area_path,low_memory=False)
    check_ids(projects,'Planting Number','Audited projects')
    check_ids(spatial,'Planting Number','Spatial projects')
    check_ids(areas,'LSOA21CD','Area context')
    if not set(spatial['Planting Number']).issubset(set(projects['Planting Number'])):raise ValueError('A spatial project is absent from the audited source.')
    for field in METRICS+['Planting Year']:
        projects[field]=pd.to_numeric(projects[field],errors='coerce')
        if np.isinf(projects[field]).any():raise ValueError('Nonfinite source measurement: '+field)
    for field in METRICS:
        if projects[field].dropna().lt(0).any():raise ValueError('Negative source measurement needs review: '+field)
    fields=['management_id','management_name','operational_id','operational_name','river_waterbody_id','river_waterbody_name',
            'river_waterbody_status','LSOA21CD','LSOA21NM','urban_rural_flag','population_2024','imd_decile']
    context=spatial[['Planting Number']+[field for field in fields if field in spatial]].copy()
    projects=projects.drop(columns=[field for field in fields if field in projects],errors='ignore').merge(context,on='Planting Number',how='left',validate='one_to_one')
    projects['map_eligible']=projects['Planting Number'].isin(spatial['Planting Number'])
    if len(projects)!=len(pd.read_csv(source)):raise ValueError('Project count changed during context join.')
    OUT.mkdir(parents=True,exist_ok=True)
    labels_path=ROOT/'data/processed/app/waterbody_display_labels.csv'
    water_labels={}
    if labels_path.is_file():
        labels=pd.read_csv(labels_path)
        if {'water_body_id','display_label'}.issubset(labels.columns):
            water_labels=dict(zip(labels.water_body_id.astype(str),labels.display_label))
    for level in ['management','operational','river_waterbody']:
        def label(row):
            identifier=row.get(level+'_id')
            if pd.isna(identifier):return 'No spatial assignment'
            identifier=str(identifier)
            if identifier.endswith('.0'):identifier=identifier[:-2]
            if level=='river_waterbody' and identifier in water_labels:return str(water_labels[identifier])
            name=row.get(level+'_name')
            if pd.notna(name) and str(name).strip() not in ['', 'Not recorded', 'Not supplied']:return str(name)
            return 'Source name unavailable · '+identifier
        projects[level+'_label']=projects.apply(label,axis=1)
    projects.to_csv(OUT/'projects.csv',index=False)
    report={'stage':34,'audited_projects':len(projects),'map_eligible_projects':int(projects.map_eligible.sum()),
            'without_lsoa_assignment':int(projects.LSOA21CD.isna().sum()),'undated_projects':int(projects['Planting Year'].isna().sum()),
            'totals':{field:float(projects[field].sum(min_count=1)) for field in METRICS},
            'missing_measurements':{field:int(projects[field].isna().sum()) for field in METRICS},
            'latest_year':int(projects['Planting Year'].max()),'latest_year_treatment':'Labelled partial/year-to-date by default; never automatically annualised.'}
    for name,field in [('type_links','planting_type'),('funding_links','funding_source')]:
        filename='project_type_links.csv' if name=='type_links' else 'project_funding_links.csv'
        links=pd.read_csv(ROOT/'outputs/progress_analysis'/filename,usecols=['Planting Number',field])
        links[field]=links[field].fillna('Not recorded').astype(str).str.strip().replace('','Not recorded')
        links=links.drop_duplicates(['Planting Number',field])
        if not set(links['Planting Number']).issubset(set(projects['Planting Number'])):raise ValueError('Unknown project in '+filename)
        missing=set(projects['Planting Number'])-set(links['Planting Number'])
        if missing:links=pd.concat([links,pd.DataFrame({'Planting Number':sorted(missing),field:'Not recorded'})],ignore_index=True)
        links.to_csv(OUT/(name+'.csv'),index=False)
        report[name]={'rows':len(links),'projects_with_multiple_labels':int(links.groupby('Planting Number').size().gt(1).sum()),'projects_without_label_in_link_source':len(missing)}
    try:
        measured,status=original_lsoa_areas(areas)
    except (ImportError,OSError,ValueError,RuntimeError) as error:
        measured=None;status={'ready':False,'reason':str(error)}
    if measured is not None:areas=areas.merge(measured,on='LSOA21CD',how='left',validate='one_to_one')
    else:areas['land_area_km2']=np.nan
    areas.to_csv(OUT/'areas.csv',index=False)
    report['area_denominator']=status
    report['checks']={'all_audited_projects_retained':True,'unique_project_ids':True,'context_join_one_to_one':True,'recorded_zeros_retained':True,'numeric_missingness_not_imputed':True}
    report['input_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [source,spatial_path,area_path]}
    (OUT/'readiness_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    print('Saved:',OUT)


if __name__=='__main__':main()
