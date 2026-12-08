# This file prepares the access comparisons for the dashboard.
# It brings planting records together with information about access so
# we can see how the local context varies from one area to another.

import csv
import json
from pathlib import Path
import folium
import streamlit as st
from streamlit_folium import st_folium

ROOT = Path(__file__).resolve().parents[1]
LAYERS = ROOT / 'data/processed/app/layers'
OUT = ROOT / 'outputs/people_access'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def base_map():
    return folium.Map(location=[50.3, -4.9], zoom_start=9,
                      tiles='OpenStreetMap', zoom_control='topright', prefer_canvas=True)


def render_access(mapped=None):
    st.subheader('People near planting and access evidence')
    report_path = OUT / 'people_access_analysis_report.json'
    if not report_path.is_file():
        st.info('Run Stage 28 first: python src/28_build_people_access_analysis.py')
        return
    report = read_json(report_path)
    population, health, sources = st.tabs(['Population near planting', 'Health context', 'Access and tree equity'])
    with population:
        st.write('How many residents might live near a recorded planting point?')
        distance = st.select_slider('Straight-line distance', options=[100, 500, 1000], value=500,
                                    format_func=lambda value: '1 km' if value == 1000 else f'{value} m',
                                    key='access_distance')
        summary = next(row for row in report['population_summary'] if row['distance_m'] == distance)
        left, right = st.columns(2)
        left.metric('Estimated residents', f"Approximately {summary['estimated_residents']:,.0f}")
        right.metric('Share of Cornwall population', f"{summary['percent_of_cornwall_population']:.1f}%")
        doc = read_json(LAYERS / 'project_proximity_buffers.geojson')
        selected = {'type': 'FeatureCollection', 'features': [feature for feature in doc['features']
                    if int(feature['properties']['distance_m']) == distance]}
        map_obj = base_map()
        folium.GeoJson(selected, name='Distance around project points',
                       style_function=lambda feature: {'color':'#456c77','weight':1,'fillColor':'#779eaa','fillOpacity':0.3}).add_to(map_obj)
        points = read_json(ROOT / 'data/processed/app/projects_for_map.geojson')
        for feature in points['features']:
            longitude, latitude = feature['geometry']['coordinates'][:2]
            folium.CircleMarker([latitude, longitude], radius=2, color='#244f43', weight=0,
                                fill=True, fill_opacity=0.8).add_to(map_obj)
        st_folium(map_obj, height=460, use_container_width=True, returned_objects=[], key=f'access_buffers_{distance}')
        st.caption('Blue areas show straight-line distance buffers. Green dots are project points. These are not walking routes or accessible-site boundaries.')
        with st.expander('How the estimate works'):
            st.write(report['method'])
            st.write('Population is assumed to be spread evenly across each LSOA. This can overestimate or underestimate residents near projects, particularly in rural areas. The estimates use simplified display boundaries and project points, so they are exploratory rather than precise population counts.')
            st.write(report['interpretation'])
        path = OUT / 'population_near_planting_by_lsoa.csv'
        with path.open(encoding='utf-8', newline='') as handle:
            rows = [row for row in csv.DictReader(handle) if int(row['distance_m']) == distance]
        import io
        handle = io.StringIO(newline='')
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
        st.download_button('Download this distance summary', handle.getvalue(),
                           file_name=f'population_near_planting_{distance}m.csv', mime='text/csv')
    with health:
        st.write('Where do recorded projects sit in the health deprivation context?')
        if report.get('health_status') != 'Complete verified code join':
            st.info(report.get('health_status', 'Health source not checked.'))
        else:
            doc = read_json(LAYERS / 'cornwall_health_context.geojson')
            colours = ['#664178','#805284','#98668e','#ae7d98','#c396a0','#d3afa6','#dfc6ac','#e8d9b8','#eee6cb','#f4efd9']
            map_obj = base_map()
            folium.GeoJson(doc, name='Health deprivation',
                style_function=lambda feature: {'fillColor':colours[int(feature['properties']['health_deprivation_decile'])-1],
                                                 'fillOpacity':0.75,'color':'#ffffff','weight':0.5},
                tooltip=folium.GeoJsonTooltip(fields=['lsoa_name','health_deprivation_decile','project_count'],
                                              aliases=['LSOA','Health deprivation decile','Recorded projects'])).add_to(map_obj)
            st_folium(map_obj, height=460, use_container_width=True, returned_objects=[], key='access_health_map')
            st.caption('Purple: greater health deprivation. Pale cream: lower health deprivation. Deciles run from 1 (most deprived nationally) to 10 (least deprived nationally).')
            st.write('This is an area-level deprivation indicator. It does not measure the health of participants or whether planting has improved wellbeing.')
            st.caption('Source: ' + report['health_source'])
    with sources:
        st.write('These analyses need additional verified spatial evidence before results can be shown.')
        entries = [
            ('Public Rights of Way','public_rights_of_way','https://www.cornwall.gov.uk/environment/countryside/public-rights-of-way-mapping/',
             'A verified route layer allows distance-to-path analysis. It does not establish permission to enter a planting site.'),
            ('Accessible woodland and greenspace','greenspace','https://www.ordnancesurvey.co.uk/products/os-open-greenspace',
             'Greenspace locations, access status and entrances are needed. Walking-distance analysis also requires a route network.'),
            ('Tree equity','trees_outside_woodland','https://www.forestresearch.gov.uk/tools-and-resources/fthr/trees-outside-woodland-tow-projects/trees-outside-woodland-map/',
             'A validated canopy-cover layer must be combined with woodland coverage, population and deprivation. An arbitrary proximity score would not measure tree equity.')]
        for title, key, url, explanation in entries:
            st.markdown(f'**{title}**')
            st.write(explanation)
            entry = report['remaining_inputs'][key]
            st.caption(entry['status'])
            st.markdown(f'[Official source]({url})')
            if entry['files']:
                with st.expander('Files found for validation'):
                    for filename in entry['files']:
                        st.code(filename, language=None)
