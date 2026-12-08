# This script prepares the comparisons behind the People and
# Access page. It brings planting and local area information
# together so the dashboard can show how delivery varies by area.

import csv
import json
from math import isfinite
from pathlib import Path

import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/people_access'
LAYERS = ROOT / 'data/processed/app/layers'


def numeric(value):
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (TypeError, ValueError):
        return None


def main():
    areas_path = LAYERS / 'cornwall_lsoa_context.geojson'
    projects_path = ROOT / 'data/processed/app/projects_for_map.geojson'
    areas_doc = json.loads(areas_path.read_text(encoding='utf-8'))
    project_doc = json.loads(projects_path.read_text(encoding='utf-8'))
    areas = gpd.GeoDataFrame.from_features(areas_doc['features'], crs='EPSG:4326').to_crs('EPSG:27700')
    projects = gpd.GeoDataFrame.from_features(project_doc['features'], crs='EPSG:4326').to_crs('EPSG:27700')
    if areas.lsoa_name.duplicated().any() or projects.planting_number.duplicated().any():
        raise ValueError('Duplicate area or project IDs; stopped.')
    pop_field = next((field for field in ['population_2024','population','total_population','population_total'] if field in areas.columns), None)
    if pop_field is None:
        raise ValueError('Population total field not recognised. Available fields: '+', '.join(str(c) for c in areas.columns if c != 'geometry'))
    populations = [numeric(value) for value in areas[pop_field]]
    if any(value is None or value < 0 for value in populations):
        raise ValueError('Missing or negative population totals. No population estimates produced.')
    if any(projects.geometry.is_empty | projects.geometry.isna()):
        raise ValueError('Missing project geometry.')
    areas.geometry = areas.geometry.make_valid()
    if any(areas.geometry.is_empty | areas.geometry.isna()) or any(areas.area.le(0)):
        raise ValueError('Area geometry missing or zero area.')
    OUT.mkdir(parents=True, exist_ok=True)
    LAYERS.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = []
    buffers = []
    total_pop = sum(populations)
    if total_pop <= 0:
        raise ValueError('Total resident population must be positive.')
    previous = 0
    for distance in [100,500,1000]:
        print(f'Estimating population within {distance} m...')
        merged = projects.geometry.buffer(distance).union_all()
        overlaps = areas.geometry.intersection(merged).area
        fractions = (overlaps / areas.area).clip(0,1)
        estimates = [population*fraction for population,fraction in zip(populations,fractions)]
        estimate = sum(estimates)
        if estimate + 0.001 < previous or estimate > total_pop + 0.001:
            raise ValueError('Population monotonicity or total check failed.')
        previous = estimate
        for (_,area), population, fraction, estimate_area in zip(areas.iterrows(),populations,fractions,estimates):
            rows.append({'lsoa_name':area['lsoa_name'],'distance_m':distance,'resident_population':population,
                         'area_fraction_within_distance':float(fraction),'estimated_residents_near_project_points':estimate_area})
        summary.append({'distance_m':distance,'estimated_residents':estimate,'percent_of_cornwall_population':100*estimate/total_pop})
        buffers.append({'distance_m':distance,'geometry':merged})
    with (OUT/'population_near_planting_by_lsoa.csv').open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    gpd.GeoDataFrame(buffers,crs='EPSG:27700').to_crs('EPSG:4326').to_file(LAYERS/'project_proximity_buffers.geojson',driver='GeoJSON',engine='pyogrio')
    report = {'stage':28,'mappable_projects':len(projects),'cornwall_lsoas':len(areas),'population_field':pop_field,
              'resident_population_total':total_pop,'population_summary':summary,
              'boundary_basis':'Simplified Stage 22 map boundaries; estimates are exploratory.',
              'method':'Uniform population allocation within each LSOA, using the area intersecting the union of project-point buffers. No double counting of overlapping project buffers.',
              'interpretation':'Estimated residential proximity, not public access, participation, measured benefit or site-footprint proximity.',
              'checks':{'all_area_populations_valid':True,'overlapping_buffers_merged':True,'estimates_increase_with_distance':True,'estimates_do_not_exceed_population':True}}
    # Inspect the downloaded File 7 for the exact health decile field.
    candidates = [path for path in (ROOT/'data/raw').rglob('*.csv') if 'file_7' in path.name.lower() and 'iod2025' in path.name.lower()]
    health_status = 'IoD2025 File 7 CSV not found uniquely'
    if len(candidates)==1:
        lookup_path = ROOT/'data/processed/app/lsoa_display_names.csv'
        if lookup_path.is_file():
            with lookup_path.open(encoding='utf-8-sig',newline='') as handle:
                lookup = {row['lsoa_code']:row['lsoa_name'] for row in csv.DictReader(handle)}
            with candidates[0].open(encoding='utf-8-sig',newline='') as handle:
                reader=csv.DictReader(handle)
                fields=reader.fieldnames or []
                code_fields=[field for field in fields if 'lsoa' in field.lower() and 'code' in field.lower() and '2021' in field]
                health_fields=[field for field in fields if 'health deprivation and disability' in field.lower() and 'decile' in field.lower()]
                report['iod_fields']=fields
                if len(code_fields)==1 and len(health_fields)==1:
                    by_name={}
                    for row in reader:
                        code=(row.get(code_fields[0]) or '').strip()
                        if code in lookup:
                            value=numeric(row.get(health_fields[0]))
                            if value is None or not value.is_integer() or not 1 <= value <= 10:
                                raise ValueError('Invalid health deprivation decile for '+code)
                            name=lookup[code]
                            if name in by_name:
                                raise ValueError('Duplicate IoD area: '+name)
                            by_name[name]=int(value)
                    if any(name not in by_name for name in areas.lsoa_name):
                        raise ValueError('Health decile join is incomplete.')
                    health=areas.copy()
                    health['health_deprivation_decile']=[by_name[name] for name in areas.lsoa_name]
                    health=health[['lsoa_name','project_count',pop_field,'health_deprivation_decile','geometry']]
                    health.to_crs('EPSG:4326').to_file(LAYERS/'cornwall_health_context.geojson',driver='GeoJSON',engine='pyogrio')
                    health_status='Complete verified code join'
                    report['health_source']=str(candidates[0].relative_to(ROOT))
                    report['health_decile_field']=health_fields[0]
                else:
                    health_status='Exact code or health-decile field needs inspection; no health values invented'
        else:
            health_status='Run Stage 27 first for the verified LSOA code lookup'
    report['health_status']=health_status
    readiness={}
    for name,folder in [('public_rights_of_way','public_rights_of_way'),('greenspace','greenspace'),('trees_outside_woodland','trees_outside_woodland')]:
        parent=ROOT/'data/raw'/folder
        files=[str(p.relative_to(ROOT)) for p in parent.rglob('*') if p.is_file() and p.suffix.lower() in ['.gpkg','.shp','.geojson','.tif','.zip']] if parent.exists() else []
        readiness[name]={'files':files,'status':'Candidate files need validation' if files else 'Spatial input not found in expected folder'}
    report['remaining_inputs']=readiness
    (OUT/'people_access_analysis_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({key:value for key,value in report.items() if key!='iod_fields'},indent=2))
    print('Saved:',OUT/'people_access_analysis_report.json')


if __name__=='__main__':
    main()
