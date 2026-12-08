"""
Forest for Cornwall Explorer — People and Access page.

Explore area deprivation, population and recorded project distribution.
All Cornwall LSOAs are retained, including areas with zero projects.
Area context does not establish individual benefit or public access.
"""
import csv
import json
from html import escape
import base64
from math import isfinite
from pathlib import Path

import folium
import streamlit as st
from streamlit_folium import st_folium

ROOT = Path(__file__).resolve().parents[1]
CSS = '''<style>
.pa-kicker{color:#a18045;font-size:12px;letter-spacing:.12em;font-weight:700;text-transform:uppercase}
.pa-title{color:#16382C;font-family:Georgia,serif;font-size:clamp(28px,3vw,38px);margin:6px 0 12px}
.pa-text{color:#62756a;font-size:13px;line-height:1.6}
.pa-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin:18px 0 24px}
.pa-stat{padding:20px 18px 17px;border:1px solid #ccd5c8;border-radius:12px;background:#fffefa;box-shadow:0 3px 10px #16382c09;min-height:100px;display:flex;gap:14px;align-items:center}
.pa-stat strong{display:block;color:#16382C;font-family:Georgia,serif;font-size:clamp(26px,2.5vw,35px);line-height:1.2}
.pa-stat span{color:#44594d;font-size:13px;font-weight:600;display:block;margin-top:5px}
.pa-heading{color:#16382C;font-size:18px;font-weight:650;margin:8px 0 12px}
.pa-profile{padding:18px;background:#e9eadd;border-radius:8px;margin-bottom:20px}
.pa-row{display:flex;justify-content:space-between;gap:15px;margin:12px 0;color:#44594d;font-size:13px}
.pa-row strong{text-align:right}
.pa-bar-label{display:flex;justify-content:space-between;gap:14px;margin:10px 0 5px;font-size:12px;color:#44594d}
.pa-track{height:10px;border-radius:4px;background:#e1e5d9;overflow:hidden}
.pa-note{padding:12px 15px;border-left:3px solid #397A57;background:#e6ede2;color:#53695b;font-size:13px;line-height:1.6;margin:15px 0}
.pa-icon{width:48px;height:48px;border-radius:50%;background:#cfdfd3;color:#16382C;display:grid;place-items:center;flex-shrink:0}
.pa-icon svg{width:23px;height:23px}
[class*="st-key-pa_nav_"] button{border:0!important;background:transparent!important;box-shadow:none!important;color:#16382C!important;text-align:left!important;min-height:48px!important;border-radius:5px!important}
[class*="st-key-pa_nav_"] button[kind="primary"]{background:#dfece2!important;border-left:3px solid #397A57!important}
[class*="st-key-pa_nav_"] button p{font-size:14px!important}
.st-key-pa_menu{border:1px solid #c8d1c5;border-radius:8px;padding:15px}
</style>'''


def html(value):
    st.markdown(value, unsafe_allow_html=True)


def number(value):
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (ValueError, TypeError):
        return None


def display(value, decimals=0):
    value = number(value)
    return f'{value:,.{decimals}f}' if value is not None else 'Not recorded'


def population_field(features):
    # These explicit names must describe the population total, not density.
    candidates = ['population_2024', 'population', 'total_population', 'population_total']
    for field in candidates:
        if all(field in feature['properties'] for feature in features):
            return field
    return None


def rates():
    path = ROOT / 'outputs/landscape_communities/landscape_context_by_imd_decile.csv'
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if not {'imd_decile', 'projects_per_10k_residents'}.issubset(reader.fieldnames or []):
            return []
        result = []
        for row in reader:
            decile = number(row['imd_decile'])
            value = number(row['projects_per_10k_residents'])
            if decile is not None and decile.is_integer() and 1 <= decile <= 10 and value is not None and value >= 0:
                result.append((int(decile), value))
        if len({decile for decile, _ in result}) != len(result):
            raise ValueError('Duplicate deprivation deciles in the Stage 18 rate summary.')
        return sorted(result)


def rate_chart():
    html('<div class="pa-heading">How planting varies with deprivation</div>')
    values = rates()
    if not values:
        st.caption('The Stage 18 rate summary is unavailable.')
        return
    maximum = max(value for _, value in values)
    ceiling = max(10, ((int(maximum) // 10) + 1) * 10)
    left, right, top, height = 62, 388, 50, 235
    pieces = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 430 345" role="img" aria-label="Projects per 10000 residents by national deprivation decile">', '<text x="62" y="20" font-family="Arial" font-size="12" fill="#607166">Projects per 10,000 residents</text>']
    for tick in range(0, ceiling+1, 10):
        y = top + height * (1-tick/ceiling)
        pieces.append(f'<line x1="{left}" y1="{y}" x2="{right}" y2="{y}" stroke="#dce2d6"/><text x="50" y="{y+4}" text-anchor="end" font-family="Arial" font-size="11" fill="#607166">{tick}</text>')
    for decile, value in values:
        x = left + (decile-1)*(right-left)/9
        y = top + height*(1-value/ceiling)
        pieces.append(f'<line x1="{x}" y1="{top+height}" x2="{x}" y2="{y}" stroke="#b3cbb8" stroke-width="3"/><circle cx="{x}" cy="{y}" r="5" fill="#397A57"/><text x="{x}" y="{y-10}" text-anchor="middle" font-family="Arial" font-size="11" fill="#16382C">{value:.1f}</text><text x="{x}" y="307" text-anchor="middle" font-family="Arial" font-size="11" fill="#607166">{decile}</text>')
    pieces.append('<text x="62" y="330" font-family="Arial" font-size="11" fill="#607166">More deprived</text><text x="388" y="330" text-anchor="end" font-family="Arial" font-size="11" fill="#607166">Less deprived</text></svg>')
    encoded = base64.b64encode(''.join(pieces).encode()).decode()
    html(f'<img src="data:image/svg+xml;base64,{encoded}" alt="Projects per 10000 residents by deprivation decile" style="width:100%;height:auto"/>')
    peak = max(values, key=lambda item:item[1])
    html(f'<div class="pa-note">The highest recorded rate is <b>{peak[1]:.1f}</b> projects per 10,000 residents in national deprivation decile <b>{peak[0]}</b>.</div>')
    st.caption('Each point compares project counts with the resident population of Cornwall areas in that decile. Decile 1 is most deprived nationally; 10 is least deprived. Missing deciles are not shown as zero. The chart describes distribution, not access or project size.')


def area_map(features, mapped, theme, selected, pop_field):
    m = folium.Map(location=[50.35,-4.85], zoom_start=9,
                   tiles='OpenStreetMap', zoom_control='topright',
                   control_scale=True, prefer_canvas=True)
    populations = [number(f['properties'].get(pop_field)) for f in features] if pop_field else []
    valid_populations = sorted(v for v in populations if v is not None and v >= 0)
    cuts = [valid_populations[min(len(valid_populations)-1, int(len(valid_populations)*q))] for q in [.25,.5,.75]] if valid_populations else []
    population_colours = ['#e0e8df','#a9c8b7','#62977f','#245b45']
    deprivation_colours = ['#795b80','#aa879f','#c7b2c0','#dce1d2','#b0cbb7','#77a08b','#397A57']

    def style(feature):
        props = feature["properties"]

        field = (
            "imd_decile"
            if theme == "Deprivation"
            else pop_field
            if theme == "Population"
            else "project_count"
        )

        values = [
            number(item["properties"].get(field))
            for item in features
        ]
        valid = [
            value for value in values
            if value is not None and value >= 0
        ]

        minimum = min(valid) if valid else 0
        maximum = max(valid) if valid else 0
        value = number(props.get(field))
        colour = "#c9cec7"

        if value is not None and value >= 0:
            if theme == "Deprivation":
                fraction = (
                    (10 - value) / 9
                    if 1 <= value <= 10
                    else None
                )
            else:
                fraction = (
                    (value - minimum) / (maximum - minimum)
                    if maximum > minimum
                    else 0.5
                )

            if fraction is not None:
                fraction = min(1, max(0, fraction))
                stops = [
                    (244, 224, 157),
                    (210, 153, 160),
                    (97, 63, 120),
                ]
                segment = 0 if fraction <= 0.5 else 1
                weight = fraction * 2 - segment
                channels = [
                    round(a + (b - a) * weight)
                    for a, b in zip(
                        stops[segment], stops[segment + 1]
                    )
                ]
                colour = "#" + "".join(
                    f"{channel:02x}" for channel in channels
                )

        active = (
            selected is not None
            and props["_area_key"] == selected
        )

        return {
            "color": "#26332D" if active else "#7f8179",
            "weight": 2.5 if active else 0.6,
            "fillColor": colour,
            "fillOpacity": 0.86 if active else 0.76,
        }

    document = {'type':'FeatureCollection','features':features}
    folium.GeoJson(document, name=theme, style_function=style,
        tooltip=folium.GeoJsonTooltip(fields=['_area_name','_project_label','_imd_label','_population_label'],
            aliases=['Area','Recorded projects','National IMD decile','Resident population'], sticky=False)).add_to(m)
    points = folium.FeatureGroup(name='Recorded project points').add_to(m)
    for row in mapped.itertuples(index=False):
        folium.CircleMarker([row.latitude,row.longitude], radius=3,
            color='white', weight=.6, fill=True, fill_color='#16382C', fill_opacity=.85,
            tooltip=f'Project {escape(str(row.planting_number))}').add_to(points)
    chosen = next((feature for feature in features if feature['properties']['_area_key'] == selected), None)
    if chosen:
        # Coordinate bounds are calculated from the selected geographic polygon.
        coords=[]
        def collect(value):
            if isinstance(value,list) and len(value)>=2 and isinstance(value[0],(int,float)):
                coords.append(value[:2])
            elif isinstance(value,list):
                for child in value:
                    collect(child)
        collect(chosen['geometry']['coordinates'])
        if coords:
            m.fit_bounds([[min(v[1] for v in coords),min(v[0] for v in coords)],
                          [max(v[1] for v in coords),max(v[0] for v in coords)]],max_zoom=13)

    field = (
        "imd_decile"
        if theme == "Deprivation"
        else pop_field
        if theme == "Population"
        else "project_count"
    )
    values = [
        number(item["properties"].get(field))
        for item in features
    ]
    valid = [
        value for value in values
        if value is not None and value >= 0
    ]

    if theme == "Deprivation":
        low = "Lower deprivation · decile 10"
        high = "Higher deprivation · decile 1"
    else:
        low = "Low · " + display(min(valid) if valid else None)
        high = "High · " + display(max(valid) if valid else None)

    legend = (
        '<div style="position:absolute;bottom:30px;right:12px;'
        'z-index:1000;width:210px;box-sizing:border-box;'
        'background:rgba(255,255,252,.97);padding:13px 15px;'
        'border:1px solid #d8ddd3;border-radius:8px;'
        'box-shadow:0 2px 8px rgba(22,56,44,.08);'
        'font:11px Arial,sans-serif;color:#45554b">'
        f'<div style="font-size:12px;font-weight:600;'
        f'color:#16382C;margin-bottom:10px">{theme}</div>'
        '<div style="height:7px;border-radius:2px;'
        'background:linear-gradient(to right,'
        '#f4e09d,#d299a0,#613f78)"></div>'
        '<div style="display:flex;justify-content:space-between;'
        'gap:12px;margin-top:6px;line-height:1.5">'
        f'<span>{low.replace(" · ", "<br>")}</span>'
        f'<span style="text-align:right">'
        f'{high.replace(" · ", "<br>")}</span></div>'
        '<div style="border-top:1px solid #e3e7df;'
        'margin-top:10px;padding-top:9px;display:flex;'
        'justify-content:space-between;align-items:center">'
        '<span style="display:flex;align-items:center;gap:5px">'
        '<i style="width:8px;height:8px;border-radius:50%;'
        'background:#16382C;display:inline-block"></i>Projects</span>'
        '<span style="display:flex;align-items:center;gap:5px">'
        '<i style="width:8px;height:8px;background:#c9cec7;'
        'display:inline-block"></i>No data</span>'
        '</div></div>'
    )

    m.get_root().html.add_child(folium.Element(legend))

    folium.LayerControl(collapsed=True).add_to(m)
    return m



def people(all_projects, mapped):
    html(CSS)
    path = ROOT / 'data/processed/app/layers/cornwall_lsoa_context.geojson'
    if not path.is_file():
        st.error('Run Stage 22 to prepare the Cornwall LSOA map layer.')
        return
    document = json.loads(path.read_text(encoding='utf-8'))
    features = document.get('features',[])
    if not features:
        st.error('The Cornwall LSOA layer is empty.')
        return
    pop_field = population_field(features)
    readable_names = {}
    names_path = ROOT / 'data/processed/app/lsoa_display_names.csv'
    if names_path.is_file():
        with names_path.open(encoding='utf-8-sig', newline='') as handle:
            for row in csv.DictReader(handle):
                readable_names[row['lsoa_name']] = row['display_name']
    for index, feature in enumerate(features):
        props=feature['properties']
        if 'project_count' not in props or 'imd_decile' not in props:
            st.error('The LSOA layer needs project_count and imd_decile attributes.')
            return
        count=number(props['project_count'])
        if count is None or count<0 or not count.is_integer():
            st.error('An LSOA project count is missing or invalid. Please rerun the Stage 22 checks.')
            return
        props['_area_key']=str(index)
        source_name = str(props.get('lsoa_name') or f'Area {index+1}')
        props['_area_name'] = readable_names.get(source_name, source_name)
        props['_project_label']=display(count)
        props['_imd_label']=display(props.get('imd_decile'))
        props['_population_label']=display(props.get(pop_field)) if pop_field else 'Not available in map layer'
    html('<div class="pa-kicker">People & Access</div><h1 class="pa-title">People, places and planting</h1><p class="pa-text">Explore how recorded projects are distributed across Cornwall communities, population and deprivation.</p>')
    menu,main=st.columns([1,4.3],gap='large')
    with menu:
        with st.container(key='pa_menu'):
            html('<div class="pa-heading">Explore people</div><p class="pa-text">Explore planting across communities, then choose an area to inspect.</p>')
            sections = ['Overview','Deprivation','Population','Access & evidence']
            if st.session_state.get('pa_section') not in sections:
                st.session_state['pa_section'] = 'Overview'
            for index, label in enumerate(sections):
                if st.button(label, key=f'pa_nav_{index}', width='stretch', type='primary' if st.session_state['pa_section']==label else 'secondary'):
                    st.session_state['pa_section'] = label
                    st.rerun()
            section = st.session_state['pa_section']
        st.caption('LSOAs are small statistical areas. National deprivation deciles describe areas, not individual residents.')
    with main:
        counts=[int(feature['properties']['project_count']) for feature in features]
        stats=[(f'{sum(counts):,}','Mapped projects'),
               (f'{sum(count>0 for count in counts):,}','Areas with projects'),
               (f'{sum(count==0 for count in counts):,}','Areas without projects')]
        icons = [
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M12 21s7-7 7-12a7 7 0 1 0-14 0c0 5 7 12 7 12Z"/><circle cx="12" cy="9" r="2.5"/></svg>',
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3Z"/><path d="M9 3v15m6-12v15"/></svg>',
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="12" cy="12" r="8"/><path d="M7 12h10"/></svg>']
        html('<div class="pa-stats">'+''.join(f'<div class="pa-stat"><div class="pa-icon">{icon}</div><div><strong>{value}</strong><span>{label}</span></div></div>' for (value,label),icon in zip(stats,icons))+'</div>')
        if section=='Access & evidence':
            html('<div class="pa-heading">What can we say about access?</div>')
            st.write('We can describe project locations and the characteristics of surrounding areas. We cannot yet establish whether residents can visit those sites.')
            for title, text in [
                ('Public Rights of Way','Next analysis: distance from project points to verified paths. A nearby path does not itself prove entry to the planting site.'),
                ('Accessible woodland and greenspace','Next analysis: combine public-access status, entrances and walking routes. Woodland polygons alone do not identify accessible destinations.'),
                ('Population near planting','Next analysis: estimate residents within a defined distance using population data and a stated allocation method. Overlapping project buffers must be handled to avoid double counting.'),
                ('Tree equity','Next analysis: combine measured tree or canopy cover with deprivation and population. Distance to woodland is not a tree-cover percentage.'),
                ('Health and wellbeing','Health deprivation can describe area context. A change in wellbeing caused by planting requires separate evidence.')]:
                html(f'<div class="pa-profile"><div class="pa-heading">{title}</div><div class="pa-text">{text}</div></div>')
            return
        theme={'Overview':'Project distribution','Deprivation':'Deprivation','Population':'Population'}[section]
        if theme=='Population' and not pop_field:
            st.info('Population totals are not recognised in this map layer. The project distribution map remains available; no population values have been invented.')
            theme='Project distribution'
        options=[None]+[feature['properties']['_area_key'] for feature in sorted(features,key=lambda feature:feature['properties']['_area_name'].casefold())]
        names={feature['properties']['_area_key']:feature['properties']['_area_name'] for feature in features}
        selected=st.selectbox('Find a local area', options, format_func=lambda key:'All Cornwall areas' if key is None else names[key], key='pa_area')
        if readable_names:
            st.caption('Place labels use the official ONS best-fit electoral ward name. The LSOA identifier is retained because ward and LSOA boundaries differ.')
        else:
            st.caption('Run Stage 27 to add verified local ward names to these area labels.')
        left,right=st.columns([2.1,1],gap='large')
        with left:
            html(f'<div class="pa-heading">{theme}</div>')
            st_folium(area_map(features,mapped,theme,selected,pop_field),height=540,
                      use_container_width=True,returned_objects=[],key='pa_area_map_legend_v3')
            st.caption('Select an area to highlight its boundary and zoom in. The map retains surrounding areas and project points for context. The headline totals and deprivation chart describe all Cornwall areas.')
        with right:
            if selected is not None:
                props=features[int(selected)]['properties']
                rows=[('Recorded projects',props['_project_label']),('National IMD decile',props['_imd_label']),('Resident population',props['_population_label'])]
                population=number(props.get(pop_field)) if pop_field else None
                if population is not None and population>0:
                    rate=10000*number(props['project_count'])/population
                    rows.append(('Projects per 10,000 residents',display(rate,1)))
                html('<div class="pa-profile"><div class="pa-heading">'+escape(props['_area_name'])+'</div>'+''.join(f'<div class="pa-row"><span>{label}</span><strong>{escape(value)}</strong></div>' for label,value in rows)+'</div>')
            else:
                percentage=100*sum(count>0 for count in counts)/len(counts)
                html(f'<div class="pa-profile"><div class="pa-heading">Recorded project coverage</div><div style="font-size:34px;color:#16382C;font-weight:700">{percentage:.1f}%</div><p class="pa-text">of Cornwall LSOAs contain at least one assigned project point.</p><p class="pa-text">This is geographic coverage, not the proportion of residents who can access or benefit from planting.</p></div>')
            rate_chart()
        if pop_field:
            st.caption(f'Population attribute used from the checked map layer: {pop_field}. See the source metadata for its reference year.')
        html('<div class="pa-note">A zero project count means no assigned project point in that LSOA. It does not mean no woodland, no tree planting or no benefit. IMD and population describe areas; public access and individual outcomes have not been measured.</div>')
        fields=['_area_name','project_count','imd_decile']+([pop_field] if pop_field else [])
        import io
        buffer=io.StringIO()
        writer=csv.writer(buffer)
        writer.writerow(['Area','Recorded projects','IMD decile']+([pop_field] if pop_field else []))
        for feature in features:
            writer.writerow([feature['properties'].get(field,'') for field in fields])
        st.download_button('Download Cornwall area summary',buffer.getvalue().encode('utf-8'),
                           'cornwall_people_area_summary.csv','text/csv',key='pa_download')
