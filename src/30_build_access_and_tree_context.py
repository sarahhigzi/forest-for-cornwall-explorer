# This script prepares information about access and existing trees
# around the areas I am studying. It adds context for interpreting
# where planting has taken place.

import argparse
import csv
import json
from math import isnan
from pathlib import Path
import geopandas as gpd
import pyogrio
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/people_access'
LAYERS = ROOT / 'data/processed/app/layers'
CONFIG = ROOT / 'data/raw/access_sources.json'


def inventory():
    rows = []
    for path in sorted((ROOT / 'data/raw').rglob('*')):
        if path.suffix.lower() not in ['.gpkg', '.shp', '.geojson'] or not path.is_file():
            continue
        try:
            for layer, geometry in pyogrio.list_layers(path):
                info = pyogrio.read_info(path, layer=layer)
                rows.append({'path':str(path.relative_to(ROOT)), 'layer':str(layer),
                             'geometry_type':str(geometry), 'fields':', '.join(info['fields'])})
        except Exception as error:
            rows.append({'path':str(path.relative_to(ROOT)), 'layer':'Unreadable',
                         'geometry_type':'', 'fields':str(error)})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'access_spatial_inventory.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=['path','layer','geometry_type','fields'])
        writer.writeheader(); writer.writerows(rows)
    if not CONFIG.exists():
        CONFIG.write_text(json.dumps({key:{'path':'','layer':'','source_url':''} for key in
                                     ['prow','greenspace_entrances','trees_outside_woodland','woodland']}, indent=2), encoding='utf-8')
    print('Inventory:', OUT / 'access_spatial_inventory.csv')
    print('Source configuration:', CONFIG)
    print('Set the exact path, layer and official source URL for each input. ZIPs must be extracted first.')


def read_source(config, key, bounds, permitted):
    entry = config.get(key, {})
    if not entry.get('path') or not entry.get('layer') or not entry.get('source_url'):
        raise ValueError(f'{key}: fill path, layer and source_url in data/raw/access_sources.json')
    path = ROOT / entry['path']
    info = pyogrio.read_info(path, layer=entry['layer'])
    if not info.get('crs'):
        raise ValueError(f'{key}: source CRS is missing; stopped.')
    # Transform the search envelope into the source CRS before bounding-box reading.
    envelope = gpd.GeoSeries([box(*bounds)], crs=27700).to_crs(info['crs'])
    source = gpd.read_file(path, layer=entry['layer'], bbox=tuple(envelope.total_bounds), engine='pyogrio').to_crs(27700)
    if source.empty:
        raise ValueError(f'{key}: no features in the Cornwall search area.')
    if source.geometry.isna().any() or source.geometry.is_empty.any():
        raise ValueError(f'{key}: empty source geometries need review.')
    source.geometry = source.geometry.make_valid()
    if not source.geom_type.isin(permitted).all():
        raise ValueError(f'{key}: expected {permitted}; found {source.geom_type.unique().tolist()}')
    return source


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main():
    if not CONFIG.is_file():
        inventory()
        raise SystemExit('Complete the source configuration, then run Stage 30 again.')
    config = json.loads(CONFIG.read_text(encoding='utf-8'))
    areas = gpd.read_file(LAYERS / 'cornwall_lsoa_context.geojson', engine='pyogrio').to_crs(27700)
    points = gpd.read_file(ROOT / 'data/processed/app/projects_for_map.geojson', engine='pyogrio').to_crs(27700)
    if points.planting_number.isna().any() or points.planting_number.duplicated().any():
        raise ValueError('Missing or duplicate project ID.')
    if areas.lsoa_name.isna().any() or areas.lsoa_name.duplicated().any():
        raise ValueError('Missing or duplicate LSOA name.')
    if points.geometry.isna().any() or points.geometry.is_empty.any():
        raise ValueError('Missing project geometry.')
    areas.geometry = areas.geometry.make_valid()
    if (areas.area <= 0).any():
        raise ValueError('Invalid LSOA area.')
    extent = gpd.GeoSeries(list(areas.geometry) + list(points.geometry), crs=27700).total_bounds
    bounds = (extent[0]-20000, extent[1]-20000, extent[2]+20000, extent[3]+20000)
    OUT.mkdir(parents=True, exist_ok=True)
    report = {'stage':30, 'search_limit_m':20000, 'analyses':{}}
    for key, permitted, filename, explanation in [
        ('prow',['LineString','MultiLineString'],'project_prow_distance.csv','Straight-line distance to mapped PROW, not site access or a walking route.'),
        ('greenspace_entrances',['Point','MultiPoint'],'project_greenspace_entrance_distance.csv','Straight-line distance to mapped greenspace entrances, not verified opening hours, site eligibility or a walking route.')]:
        try:
            source = read_source(config, key, bounds, permitted)
            joined = gpd.sjoin_nearest(points[['planting_number','geometry']], source[['geometry']],
                                      how='left', max_distance=20000, distance_col='distance_m')
            # Equal-distance ties do not duplicate projects in the exported results.
            grouped = joined.groupby('planting_number', sort=False)['distance_m'].min()
            rows = []
            for project_id in points.planting_number:
                value = grouped.loc[project_id]
                rows.append({'planting_number':project_id,'distance_m':None if isnan(float(value)) else float(value),
                             'distance_status':'No feature within 20 km search' if isnan(float(value)) else 'Measured',
                             'interpretation':explanation})
            write_csv(OUT / filename, rows)
            display = source[['geometry']].copy()
            if key == 'prow':
                display.geometry = display.geometry.simplify(5, preserve_topology=True)
            display.to_crs(4326).to_file(LAYERS / f'{key}_context.geojson', driver='GeoJSON', engine='pyogrio')
            measured = [row['distance_m'] for row in rows if row['distance_m'] is not None]
            report['analyses'][key] = {'complete':True,'source':config[key],'projects':len(rows),'measured':len(measured),
                                      'within_100m':sum(value <= 100 for value in measured),'within_500m':sum(value <= 500 for value in measured),
                                      'csv':filename,'interpretation':explanation}
        except (ValueError, OSError, RuntimeError) as error:
            report['analyses'][key] = {'complete':False,'action':str(error)}
    try:
        tow = read_source(config, 'trees_outside_woodland', bounds, ['Polygon','MultiPolygon'])
        woodland = read_source(config, 'woodland', bounds, ['Polygon','MultiPolygon'])
        tow_union = tow.geometry.union_all()
        woodland_union = woodland.geometry.union_all()
        union = tow_union.union(woodland_union)
        rows = []
        for _, area in areas.iterrows():
            geom = area.geometry
            rows.append({'lsoa_name':area.lsoa_name,'lsoa_area_ha':geom.area / 10000,
                         'mapped_woodland_percent':100 * geom.intersection(woodland_union).area / geom.area,
                         'mapped_tow_percent':100 * geom.intersection(tow_union).area / geom.area,
                         'mapped_woodland_and_tow_percent':100 * geom.intersection(union).area / geom.area,
                         'imd_decile':area.get('imd_decile')})
        if any(not 0 <= row['mapped_woodland_and_tow_percent'] <= 100.000001 for row in rows):
            raise ValueError('Coverage percentage check failed.')
        write_csv(OUT / 'lsoa_tree_equity_context.csv', rows)
        display = areas[['lsoa_name','geometry']].copy()
        display['mapped_cover_percent'] = [row['mapped_woodland_and_tow_percent'] for row in rows]
        display['imd_decile'] = [row['imd_decile'] for row in rows]
        display.to_crs(4326).to_file(LAYERS / 'tree_equity_context.geojson', driver='GeoJSON', engine='pyogrio')
        report['analyses']['tree_context'] = {'complete':True,'lsoas':len(rows),'sources':{key:config[key] for key in ['woodland','trees_outside_woodland']},
            'interpretation':'Combined mapped woodland extent and TOW canopy extent, with overlap merged. NFI woodland extent is not a canopy measurement. This exploratory area comparison is not an official Tree Equity Score or total canopy percentage.'}
    except (ValueError, OSError, RuntimeError) as error:
        report['analyses']['tree_context'] = {'complete':False,'action':str(error)}
    target = OUT / 'access_and_tree_context_report.json'
    target.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    print('Saved:', target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--inventory', action='store_true')
    args = parser.parse_args()
    inventory() if args.inventory else main()
