# Delivery design using Stage 34 evidence.
from pathlib import Path
from html import escape
import csv
import hashlib
import json
import math
import textwrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from home_page import (
    HOME_STYLE, NAVIGATION, page_link, find_image, image_tag
)
from shared_typography import apply_page_typography

pd.options.mode.string_storage = 'python'
pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/delivery_distribution'
ID = 'Planting Number'

MEASURES = {
    'Trees': ('Number of Trees', 1, 'Recorded trees'),
    'Area': ('Gross Area (Ha)', 1, 'Gross project area (ha)'),
    'Hedgerow': (
        'Hedgerow Planted (m)', .001, 'Recorded hedgerow (km)'
    ),
    'Projects': (None, 1, 'Projects'),
}

PALETTE = [
    '#153d32', '#387f78', '#879b54', '#b18b4c',
    '#668d96', '#b77c58', '#8d8780',
]

STYLE = '''<style>
html body [data-testid="stAppViewContainer"] {
    background:#f7f6f0;
}
html body [data-testid="stMainBlockContainer"] {
    max-width:1600px!important;
    padding:28px 32px 40px
        calc(var(--ffc-rail,210px) + 32px)!important;
}
.st-key-delivery_design {
    color:#153d32;
    font-family:Arial,Helvetica,sans-serif;
}
.st-key-delivery_design p,
.st-key-delivery_design label,
.st-key-delivery_design [data-testid="stCaptionContainer"] p,
.dl-copy {
    font:14px/1.65 Arial,Helvetica,sans-serif!important;
    color:#687363!important;
}
.st-key-delivery_design [data-testid="stPlotlyChart"] {
    background:transparent!important;
    border:0!important;
    padding:0!important;
}
.st-key-delivery_design [data-testid="stVerticalBlock"] {
    gap:12px;
}
.dl-crumb {
    font:13px Arial,sans-serif;
    color:#687363;
    border-bottom:1px solid #dadecf;
    padding-bottom:20px;
}
.dl-hero {
    position:relative;
    min-height:370px;
    display:flex;
    align-items:center;
    margin:22px 0 10px;
    overflow:hidden;
}
.dl-art {
    position:absolute;
    inset:0 0 0 36%;
    width:64%;
    height:100%;
    object-fit:contain;
    mask-image:linear-gradient(
        90deg,transparent,#000 30%
    );
}
.dl-intro {
    position:relative;
    z-index:1;
    width:53%;
    padding:28px 0;
}
.dl-intro p {
    max-width:470px;
}
.dl-panel {
    border-top:1px solid #dadecf;
    padding-top:20px;
    margin-top:12px;
}
.dl-number {
    font:700 12px Arial,sans-serif;
    color:#387f78;
    margin-bottom:8px;
}
.dl-stat {
    border-top:2px solid #879b54;
    padding:12px 0;
}
.dl-stat strong {
    display:block;
    font:700 25px Arial,sans-serif;
    color:#153d32;
}
.dl-stat span {
    font:13px Arial,sans-serif;
    color:#687363;
}
.dl-rank {
    display:flex;
    gap:12px;
    padding:8px 0;
    border-bottom:1px solid #e4e6dc;
    align-items:center;
}
.dl-rank b {
    background:#e6ebc9;
    border-radius:50%;
    min-width:25px;
    height:25px;
    text-align:center;
    line-height:25px;
}
.dl-rank span {
    flex:1;
    font:14px/1.5 Arial,sans-serif;
    color:#153d32;
}
.dl-rank small {
    display:block;
    color:#687363;
    font:12px/1.5 Arial,sans-serif;
}
.dl-footer {
    position:relative;
    min-height:220px;
    border-radius:18px;
    overflow:hidden;
    margin:25px 0;
    display:flex;
    align-items:center;
}
.dl-footer img {
    position:absolute;
    width:100%;
    height:100%;
    object-fit:cover;
}
.dl-footer:after {
    content:'';
    position:absolute;
    inset:0;
    background:linear-gradient(
        90deg,rgba(8,36,28,.85),rgba(8,36,28,.05)
    );
}
.dl-footer-copy {
    position:relative;
    z-index:1;
    padding:28px;
    max-width:470px;
}
html body [data-testid="stMainBlockContainer"]
.dl-footer h2 {
    color:white!important;
    -webkit-text-fill-color:white!important;
}
.dl-footer .dl-copy {
    color:white!important;
}
.dl-button {
    display:inline-block;
    background:#cddd79;
    color:#153d32!important;
    padding:10px 18px;
    border-radius:30px;
    text-decoration:none;
    font:700 14px Arial,sans-serif;
    margin-top:12px;
}
@media(max-width:850px) {
    .dl-intro {width:70%;}
    .dl-art {opacity:.5;}
}
@media(max-width:600px) {
    html body [data-testid="stMainBlockContainer"] {
        padding:18px!important;
    }
    .dl-intro {width:100%;}
    .dl-art {opacity:.2;}
    .dl-hero {min-height:320px;}
}
</style>'''


def normalise(value):
    text = str(value or '').strip()
    return text[:-2] if text.endswith('.0') else text


@st.cache_data(show_spinner=False)
def read_rows(path, stamp):
    with Path(path).open(
        encoding='utf-8-sig', newline=''
    ) as handle:
        return list(csv.DictReader(handle))


def table(name):
    path = OUT / name
    if not path.is_file():
        raise ValueError(
            'Missing ' + str(path.relative_to(ROOT))
            + '. Run python '
            'src/34_prepare_delivery_distribution.py first.'
        )
    stat = path.stat()
    rows = read_rows(
        str(path), (stat.st_mtime_ns, stat.st_size)
    )
    return pd.DataFrame(rows, dtype=object)


def load():
    p, t, f, a = [
        table(name) for name in (
            'projects.csv', 'type_links.csv',
            'funding_links.csv', 'areas.csv'
        )
    ]

    for frame in (p, t, f):
        frame[ID] = frame[ID].map(normalise)

    if p[ID].eq('').any() or p[ID].duplicated().any():
        raise ValueError(
            'Stage 34 projects must have unique, '
            'non-empty project references.'
        )

    numeric_fields = [
        'Number of Trees', 'Gross Area (Ha)',
        'Hedgerow Planted (m)', 'Planting Year',
        'Eastings', 'Northings',
    ]
    for field in numeric_fields:
        raw = p[field].fillna('').map(str).str.strip()
        values = pd.to_numeric(
            raw.replace('', np.nan), errors='coerce'
        )
        if (
            (raw.ne('') & values.isna()).any()
            or np.isinf(values).any()
        ):
            raise ValueError(
                'Invalid numeric values in ' + field
                + '. Review Stage 34 outputs.'
            )
        p[field] = values

    for field, _, _ in list(MEASURES.values())[:3]:
        if p[field].dropna().lt(0).any():
            raise ValueError(
                'Negative delivery measurements need review.'
            )

    if p['Planting Year'].dropna().mod(1).ne(0).any():
        raise ValueError(
            'Planting years must be whole years.'
        )

    p['map_eligible'] = p['map_eligible'].map(
        lambda x: str(x).lower() == 'true'
    )

    for frame, label in (
        (t, 'planting_type'), (f, 'funding_source')
    ):
        frame[label] = frame[label].fillna('').map(
            lambda x: str(x).strip() or 'Not recorded'
        )
        if not set(frame[ID]).issubset(set(p[ID])):
            raise ValueError(
                'Unknown project reference in '
                + label + ' links.'
            )
        frame.drop_duplicates([ID, label], inplace=True)
        if set(frame[ID]) != set(p[ID]):
            raise ValueError(
                'Incomplete label links. Rerun Stage 34.'
            )

    a['LSOA21CD'] = a['LSOA21CD'].map(normalise)
    if a['LSOA21CD'].duplicated().any():
        raise ValueError(
            'Area denominators must contain '
            'one row per LSOA.'
        )

    for field in ('population_2024', 'land_area_km2'):
        a[field] = pd.to_numeric(
            a[field], errors='coerce'
        )

    report = json.loads(
        (OUT / 'readiness_report.json').read_text(
            encoding='utf-8'
        )
    )
    return p, t, f, a, report


def copy(text):
    st.markdown(
        '<div class="dl-copy">'
        + escape(text) + '</div>',
        unsafe_allow_html=True,
    )


def title(number, text, description):
    st.markdown(
        '<div class="dl-panel">'
        '<div class="dl-number">' + number + '</div>'
        '<h3>' + escape(text) + '</h3></div>',
        unsafe_allow_html=True,
    )
    copy(description)


def value(frame, measure):
    field, scale, _ = MEASURES[measure]
    if field is None:
        return float(len(frame))
    return frame[field].sum(min_count=1) * scale


def fmt(v):
    if pd.isna(v):
        return 'Not recorded'
    return (
        f'{v:,.0f}' if float(v).is_integer()
        else f'{v:,.2f}'
    )


def finish(fig, ylabel=None, height=340):
    fig.update_layout(
        template='none',
        height=height,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(
            family='Arial, Helvetica, sans-serif',
            size=14, color='#687363',
        ),
        colorway=PALETTE,
        margin=dict(l=25, r=45, t=25, b=65),
        hoverlabel=dict(
            bgcolor='#f7f6f0',
            font=dict(
                family='Arial', size=14,
                color='#153d32',
            ),
        ),
        legend=dict(
            orientation='h', y=-.3,
            font=dict(size=12),
        ),
    )
    fig.update_xaxes(
        automargin=True, zeroline=False,
        ticks='outside', ticklen=8,
        tickcolor='rgba(0,0,0,0)',
        title_standoff=22,
    )
    fig.update_yaxes(
        automargin=True, zeroline=False,
        ticks='outside', ticklen=10,
        tickcolor='rgba(0,0,0,0)',
        gridcolor='#dadecf',
        title_text=ylabel, title_standoff=24,
    )
    return fig


def draw(fig, key):
    st.plotly_chart(
        fig, width='stretch', key=key,
        config={
            'displayModeBar': False,
            'responsive': True,
        },
    )


def grouped(frame, group, measure):
    rows = [
        {
            group: name,
            'value': value(part, measure),
        }
        for name, part in frame.groupby(
            group, sort=False
        )
    ]
    return pd.DataFrame(
        rows, columns=[group, 'value']
    )


def bars(data, label, measure, key, top=7):
    work = (
        data.dropna(subset=['value'])
        .nlargest(top, 'value').iloc[::-1]
    )
    if work.empty:
        copy(
            'No recorded quantities match '
            'this selection.'
        )
        return

    names = [
        '<br>'.join(textwrap.wrap(str(x), 24))
        for x in work[label]
    ]
    fig = go.Figure(
        go.Bar(
            x=work['value'].tolist(),
            y=names,
            orientation='h',
            marker_color=PALETTE[2],
            text=[fmt(x) for x in work['value']],
            textposition='outside',
            cliponaxis=False,
            hovertemplate=(
                '%{y}<br>%{x:,.2f}<extra></extra>'
            ),
        )
    )
    finish(
        fig, height=max(300, len(work)*43+80)
    )
    fig.update_yaxes(showgrid=False)
    fig.update_xaxes(
        title_text=MEASURES[measure][2],
        showgrid=True,
        gridcolor='#dadecf',
        range=[
            0,
            max(float(work['value'].max()), 1)*1.25,
        ],
        nticks=4,
    )
    draw(fig, key)


def project_map(frame, measure, key, catchment=None):
    import folium
    from streamlit_folium import st_folium
    from pyproj import Transformer

    m = folium.Map(
        location=[50.35, -4.8],
        zoom_start=8,
        tiles='OpenStreetMap',
        scrollWheelZoom=False,
        zoom_control='topright',
        prefer_canvas=True,
    )

    if catchment:
        path = (
            ROOT / 'data/processed/app/layers'
            / (catchment+'_catchments.geojson')
        )
        if not path.is_file():
            copy(
                'Catchment map unavailable: '
                + str(path.relative_to(ROOT))
            )
            return

        document = json.loads(
            path.read_text(encoding='utf-8')
        )
        work = frame.copy()
        work['_catch'] = work[
            catchment+'_id'
        ].map(normalise)

        totals = grouped(
            work.loc[work['_catch'].ne('')],
            '_catch', measure,
        ).set_index('_catch')['value'].to_dict()

        maximum = max(
            [
                x for x in totals.values()
                if pd.notna(x)
            ] + [1]
        )

        for feature in document['features']:
            props = feature['properties']
            code = normalise(
                props.get('catchment_id')
            )
            amount = totals.get(code, 0)
            props['Recorded delivery'] = fmt(amount)
            props['Catchment'] = (
                props.get('catchment_name') or code
            )
            props['_amount'] = (
                None if pd.isna(amount)
                else float(amount)
            )

        def style(feature):
            amount = feature[
                'properties'
            ]['_amount']
            fraction = (
                0 if amount is None
                else max(0, min(amount/maximum, 1))
            )
            shades = [
                '#e4e8dc', '#b6cbbc', '#83b0a6',
                '#4b9187', '#155b50',
            ]
            return dict(
                color='#f7f6f0',
                weight=1,
                fillColor=(
                    '#aaaaaa' if amount is None
                    else shades[
                        min(int(fraction*4), 4)
                    ]
                ),
                fillOpacity=.85,
            )

        folium.GeoJson(
            document,
            style_function=style,
            tooltip=folium.GeoJsonTooltip(
                fields=[
                    'Catchment',
                    'Recorded delivery',
                ]
            ),
        ).add_to(m)

    else:
        work = frame.loc[
            frame.map_eligible
            & np.isfinite(frame.Eastings)
            & np.isfinite(frame.Northings)
        ]
        if work.empty:
            copy(
                'No checked map coordinates '
                'for these projects.'
            )
            return

        lon, lat = Transformer.from_crs(
            27700, 4326, always_xy=True
        ).transform(
            work.Eastings.to_numpy(),
            work.Northings.to_numpy(),
        )

        maximum = max(
            [
                value(work.iloc[[i]], measure)
                for i in range(len(work))
                if pd.notna(
                    value(work.iloc[[i]], measure)
                )
            ] + [1]
        )

        for i, (_, row) in enumerate(
            work.iterrows()
        ):
            amount = value(
                work.iloc[[i]], measure
            )
            radius = (
                4 if pd.isna(amount)
                else 4 + 11*math.sqrt(
                    max(amount, 0)/maximum
                )
            )
            folium.CircleMarker(
                [float(lat[i]), float(lon[i])],
                radius=radius,
                color='#f7f6f0',
                weight=1,
                fill=True,
                fill_color='#387f78',
                fill_opacity=.8,
                tooltip=(
                    escape(str(row[ID])) + ' · '
                    + fmt(amount) + ' '
                    + MEASURES[measure][2]
                ),
            ).add_to(m)

    st_folium(
        m,
        height=320,
        use_container_width=True,
        returned_objects=[],
        key=key,
    )


def annual_data(frame, types, measure, years):
    labels = (
        types.groupby(ID)['planting_type']
        .agg(list).to_dict()
    )
    work = frame.loc[
        frame['Planting Year'].notna()
    ].copy()

    work['_type'] = work[ID].map(
        lambda x: (
            labels[x][0]
            if len(labels[x]) == 1
            else 'Multiple planting types'
        )
    )

    order = (
        work['_type'].value_counts()
        .index.tolist()
    )
    keep = order[:5]
    work['_type'] = work['_type'].map(
        lambda x: x if x in keep else 'Other'
    )
    categories = keep + (
        ['Other'] if len(order) > 5 else []
    )

    result = {}
    for name in categories:
        amounts = []
        for year in years:
            part = work.loc[
                work['_type'].eq(name)
                & work['Planting Year'].eq(year)
            ]
            field = MEASURES[measure][0]
            amount = (
                0.0 if part.empty
                else value(part, measure)
            )
            amounts.append(
                np.nan
                if field and part[field].isna().any()
                else amount
            )
        result[name] = amounts
    return result


def annual_chart(
    frame, types, measure, cumulative,
    partial, latest, years,
):
    data = annual_data(
        frame, types, measure, years
    )
    fig = go.Figure()

    # An unknown measurement leaves the year's stack blank.
    unknown = [
        any(pd.isna(v[i]) for v in data.values())
        for i in range(len(years))
    ]

    for j, (name, values) in enumerate(
        data.items()
    ):
        values = np.array(
            [
                np.nan if unknown[i] else v
                for i, v in enumerate(values)
            ],
            dtype=float,
        )
        if cumulative:
            values = np.cumsum(values)

        fig.add_bar(
            name=name,
            x=[
                str(y) + (
                    ' · partial'
                    if partial and y == latest
                    else ''
                )
                for y in years
            ],
            y=[
                None if pd.isna(v) else float(v)
                for v in values
            ],
            marker=dict(
                color=PALETTE[j % len(PALETTE)],
                pattern_shape=[
                    '/'
                    if partial and y == latest
                    else ''
                    for y in years
                ],
            ),
            hovertemplate=(
                '%{x}<br>' + escape(name)
                + ': %{y:,.2f}<extra></extra>'
            ),
        )

    finish(fig, MEASURES[measure][2], 390)
    fig.update_layout(
        barmode='stack', bargap=.25
    )
    fig.update_xaxes(
        type='category', nticks=8
    )
    return fig


def funding_chart(frame, types, funding):
    pairs = funding.loc[
        funding[ID].isin(frame[ID])
    ].merge(
        types, on=ID, validate='many_to_many'
    )

    for field in (
        'funding_source', 'planting_type'
    ):
        keep = (
            pairs[field].value_counts().index[:5]
        )
        pairs[field] = pairs[field].map(
            lambda x: x if x in keep else 'Other'
        )

    counts = (
        pairs.groupby(
            ['funding_source', 'planting_type']
        ).size().reset_index(name='links')
    )
    left = sorted(
        counts.funding_source.unique()
    )
    right = sorted(
        counts.planting_type.unique()
    )

    fig = go.Figure(
        go.Sankey(
            node=dict(
                label=left+right,
                pad=22,
                thickness=12,
                color=(
                    [PALETTE[2]]*len(left)
                    + [
                        PALETTE[i % len(PALETTE)]
                        for i in range(len(right))
                    ]
                ),
            ),
            link=dict(
                source=[
                    left.index(x)
                    for x in counts.funding_source
                ],
                target=[
                    len(left)+right.index(x)
                    for x in counts.planting_type
                ],
                value=counts.links.tolist(),
                color='rgba(56,127,120,.23)',
                hovertemplate=(
                    '%{value:,.0f} '
                    'project–label connections'
                    '<extra></extra>'
                ),
            ),
        )
    )
    finish(
        fig,
        height=max(
            370, 56*max(len(left), len(right))
        ),
    )
    fig.update_layout(
        margin=dict(l=8, r=8, t=20, b=20)
    )
    return fig


def rural_rates(
    frame, areas, measure, mode, area_ready
):
    context = areas.copy()

    def place_class(label):
        label = str(label).lower()
        if 'rural' in label:
            return 'Rural'
        if 'urban' in label:
            return 'Urban'
        return 'Unclassified'

    context['_class'] = (
        context.urban_rural_flag.fillna('')
        .map(place_class)
    )
    context = context.loc[
        context['_class'].isin(
            ['Rural', 'Urban']
        )
    ]

    assigned = frame.merge(
        context[['LSOA21CD', '_class']],
        on='LSOA21CD',
        how='inner',
        validate='many_to_one',
    )

    rows = []
    for name in ['Rural', 'Urban']:
        geography = context.loc[
            context['_class'].eq(name)
        ]
        if geography.empty:
            continue

        part = assigned.loc[
            assigned['_class'].eq(name)
        ]
        amount = (
            0.0 if part.empty
            else value(part, measure)
        )

        if mode != 'Totals':
            field = (
                'population_2024'
                if mode == 'Per 1,000 residents'
                else 'land_area_km2'
            )
            denominator = geography[field]
            valid = (
                denominator.notna().all()
                and np.isfinite(denominator).all()
                and denominator.gt(0).all()
            )
            if field == 'land_area_km2':
                valid = valid and area_ready

            if valid:
                amount = (
                    amount / denominator.sum()
                    * (
                        1000
                        if field == 'population_2024'
                        else 1
                    )
                )
            else:
                amount = np.nan

        rows.append({
            'Place': name, 'value': amount
        })

    return (
        pd.DataFrame(
            rows, columns=['Place', 'value']
        ),
        len(frame)-len(assigned),
    )


def delivery(all_projects=None, mapped=None):
    st.markdown(
        HOME_STYLE+STYLE,
        unsafe_allow_html=True,
    )
    apply_page_typography()

    links = ''.join(
        '<a class="ffc-nav'
        + (
            ' ffc-active'
            if page == 'Delivery & Distribution'
            else ''
        )
        + '" href="' + page_link(page) + '">'
        + escape(label) + '</a>'
        for label, page in NAVIGATION
    )

    st.markdown(
        '<aside id="ffc-sidebar">'
        '<a class="ffc-brand" href="'
        + page_link('Home') + '">'
        '<span class="ffc-brand-mark"></span>'
        '<strong>FOREST FOR<br>CORNWALL</strong>'
        '<small>EXPLORER</small></a>'
        '<nav>' + links + '</nav></aside>',
        unsafe_allow_html=True,
    )

    with st.container(key='delivery_design'):
        st.markdown(
            '<div class="dl-crumb">'
            'Forest for Cornwall &nbsp; › &nbsp; '
            'Delivery</div>',
            unsafe_allow_html=True,
        )

        art = image_tag(
            find_image(
                'Sculpted 3D Cornwall Terrain Map-1.png',
                'home_cornwall_terrain.png',
            ),
            alt='Illustrative Cornwall terrain',
            css_class='dl-art',
            lazy=False,
        )

        st.markdown(
            '<section class="dl-hero">' + art
            + '<div class="dl-intro">'
            '<div class="pg-kicker">'
            'TREES. PEOPLE. THRIVING PLACES'
            '</div>'
            '<h1>How delivery<br>takes shape</h1>'
            '<p>Compare planting types, larger '
            'projects and catchments, then see how '
            'recorded delivery changes when '
            'population or area is considered.</p>'
            '</div></section>',
            unsafe_allow_html=True,
        )

        try:
            (
                projects, types, funding,
                areas, report,
            ) = load()
        except (OSError, ValueError, KeyError) as exc:
            st.error(str(exc))
            return

        latest = int(report['latest_year'])
        years = sorted(
            projects['Planting Year']
            .dropna().astype(int).unique().tolist()
        )

        with st.expander(
            'Filter the delivery record'
        ):
            chosen = st.multiselect(
                'Planting years',
                years,
                default=years,
                key='dl_years',
            )
            undated = st.checkbox(
                'Include undated projects',
                True,
                key='dl_undated',
            )
            a, b = st.columns(2)
            selected_types = a.multiselect(
                'Planting types',
                sorted(types.planting_type.unique()),
                key='dl_types',
            )
            selected_funding = b.multiselect(
                'Funding labels',
                sorted(funding.funding_source.unique()),
                key='dl_funding',
            )
            copy(
                'Empty label filters include all '
                'labels. Choices within each filter '
                'use any-match; headline totals '
                'count each project once.'
            )

        frame = projects.loc[
            projects['Planting Year'].isin(chosen)
            | (
                projects['Planting Year'].isna()
                & undated
            )
        ].copy()

        filters = [
            (
                selected_types, types,
                'planting_type',
            ),
            (
                selected_funding, funding,
                'funding_source',
            ),
        ]
        for chosen_labels, links_frame, field in filters:
            if chosen_labels:
                ids = links_frame.loc[
                    links_frame[field].isin(
                        chosen_labels
                    ),
                    ID,
                ]
                frame = frame.loc[
                    frame[ID].isin(ids)
                ]

        if frame.empty:
            st.info(
                'No projects match these filters.'
            )
            return

        for col, measure in zip(
            st.columns(4), MEASURES
        ):
            col.markdown(
                '<div class="dl-stat"><strong>'
                + fmt(value(frame, measure))
                + '</strong><span>'
                + MEASURES[measure][2]
                + '</span></div>',
                unsafe_allow_html=True,
            )

        copy(
            'All sections use this selection. '
            'Totals retain projects without checked '
            'map coordinates. Hero artwork is '
            'illustrative; analytical maps use '
            'recorded locations and boundaries.'
        )

        left, right = st.columns(
            2, gap='large'
        )

        with left:
            title(
                '01',
                'Planting mix ranking',
                'Compare whole-project quantities '
                'associated with each recorded '
                'planting label.',
            )
            measure = st.radio(
                'Planting mix measure',
                list(MEASURES),
                horizontal=True,
                key='dl_mix',
            )
            linked = frame.merge(
                types,
                on=ID,
                validate='one_to_many',
            )
            summary = grouped(
                linked, 'planting_type', measure
            )
            bars(
                summary, 'planting_type',
                measure, 'dl_mix_chart',
            )
            copy(
                'A project listing several types '
                'contributes its full quantity to '
                'each label. These overlapping '
                'totals must not be added together. '
                'Seven leading labels shown.'
            )
            st.download_button(
                'Download all planting labels',
                summary.to_csv(index=False),
                'delivery_planting_labels.csv',
                'text/csv',
            )

        with right:
            title(
                '02',
                'Largest projects',
                'Compare the leading records and '
                'their checked point locations.',
            )
            measure = st.radio(
                'Rank projects by',
                list(MEASURES)[:3],
                horizontal=True,
                key='dl_largest',
            )
            field, scale, unit = MEASURES[measure]
            leaders = (
                frame.dropna(subset=[field])
                .nlargest(5, field)
            )

            for rank, (_, row) in enumerate(
                leaders.iterrows(), 1
            ):
                detail = str(
                    row.get('Woodland Type')
                    or 'Not recorded'
                )
                st.markdown(
                    '<div class="dl-rank"><b>'
                    + str(rank) + '</b><span>'
                    + escape(str(row[ID]))
                    + '<small>' + escape(detail)
                    + '</small></span><span>'
                    + fmt(row[field]*scale)
                    + '</span></div>',
                    unsafe_allow_html=True,
                )

            fingerprint = hashlib.sha256(
                (
                    '|'.join(leaders[ID])
                    + measure
                ).encode()
            ).hexdigest()[:12]

            project_map(
                leaders, measure,
                'dl_leaders_'+fingerprint,
            )
            copy(
                'Bubble area increases with the '
                'selected quantity; points are not '
                'planting footprints. '
                + str(int(
                    (~leaders.map_eligible).sum()
                ))
                + ' of these leading projects lack '
                'checked map locations.'
            )

        left, right = st.columns(
            2, gap='large'
        )

        with left:
            title(
                '03',
                'Catchment view',
                'Compare recorded delivery within '
                'management, operational or '
                'river catchments.',
            )
            level = st.radio(
                'Catchment scale',
                ['Management', 'Operational', 'River'],
                horizontal=True,
                key='dl_level',
            )
            prefix = {
                'Management': 'management',
                'Operational': 'operational',
                'River': 'river_waterbody',
            }[level]

            measure = st.selectbox(
                'Catchment measure',
                list(MEASURES),
                key='dl_catch_measure',
            )
            assigned = frame.loc[
                frame[prefix+'_id']
                .fillna('').ne('')
            ].copy()

            if assigned.empty:
                copy(
                    'No selected projects have '
                    'this catchment assignment.'
                )
            else:
                assigned['_catch'] = assigned[
                    prefix+'_id'
                ].map(normalise)

                summary = grouped(
                    assigned, '_catch', measure
                )
                names = (
                    assigned.drop_duplicates('_catch')
                    .set_index('_catch')[
                        prefix+'_label'
                    ].to_dict()
                )
                summary['Catchment'] = (
                    summary['_catch'].map(names)
                )

                bars(
                    summary, 'Catchment',
                    measure, 'dl_catch_rank',
                    top=5,
                )

                fingerprint = hashlib.sha256(
                    (
                        '|'.join(frame[ID])
                        + prefix + measure
                    ).encode()
                ).hexdigest()[:12]

                project_map(
                    frame, measure,
                    'dl_catch_'+fingerprint,
                    catchment=prefix,
                )
                copy(
                    'Pale to dark teal indicates '
                    'lower to higher '
                    + MEASURES[measure][2].lower()
                    + '. Grey means an unknown '
                    'total. '
                    + str(len(frame)-len(assigned))
                    + ' projects lack this '
                    'assignment. Boundary coverage '
                    'may extend beyond Cornwall.'
                )

        with right:
            title(
                '04',
                'Delivery through time',
                'Switch between annual delivery '
                'and the running total, keeping '
                'measurements in their original units.',
            )
            measure = st.selectbox(
                'Time-series measure',
                list(MEASURES),
                key='dl_time_measure',
            )
            mode = st.radio(
                'Time view',
                ['Annual', 'Cumulative'],
                horizontal=True,
                key='dl_time_mode',
            )
            partial = st.toggle(
                f'Include partial year ({latest})',
                True,
                key='dl_time_partial',
            )
            display_years = [
                y for y in chosen
                if partial or y != latest
            ]

            if display_years:
                draw(
                    annual_chart(
                        frame, types, measure,
                        mode == 'Cumulative',
                        partial, latest,
                        display_years,
                    ),
                    'dl_annual_chart',
                )
            else:
                copy(
                    'No dated years selected '
                    'for this chart.'
                )

            copy(
                'Each project belongs to one stack: '
                'its sole planting label, Multiple '
                'planting types, or Not recorded. '
                'Smaller cohorts combine as Other. '
                'Unknown annual measurements create '
                'gaps; a year with no selected '
                'records contributes zero recorded '
                'delivery. Partial delivery is '
                'hatched and never annualised. '
                + str(int(
                    frame['Planting Year']
                    .isna().sum()
                ))
                + ' undated records are outside '
                'this chart.'
            )

        left, right = st.columns(
            2, gap='large'
        )

        with left:
            title(
                '05',
                'Funding flow',
                'Follow recorded funding labels '
                'to planting labels.',
            )
            draw(
                funding_chart(
                    frame, types, funding
                ),
                'dl_funding_chart',
            )
            copy(
                'Ribbon widths count project–label '
                'connections, not funding amounts. '
                'Projects with several labels create '
                'several connections. Five leading '
                'labels on each side are retained; '
                'remaining labels combine as Other '
                'without removing connections.'
            )

        with right:
            title(
                '06',
                'Rural and urban comparison',
                'Compare delivery totals or rates '
                'across the full Cornwall area context.',
            )
            measure = st.selectbox(
                'Rural and urban measure',
                list(MEASURES),
                index=3,
                key='dl_rural_measure',
            )
            mode = st.radio(
                'Comparison basis',
                [
                    'Totals',
                    'Per 1,000 residents',
                    'Per km²',
                ],
                horizontal=True,
                key='dl_rates_mode',
            )
            rates, excluded = rural_rates(
                frame, areas, measure, mode,
                report.get(
                    'area_denominator', {}
                ).get('ready', False),
            )

            if (
                rates.empty
                or rates['value'].isna().any()
            ):
                copy(
                    'This comparison requires '
                    'complete, positive denominators '
                    'for both place classes. '
                    'No rate has been invented.'
                )
            else:
                fig = go.Figure(
                    go.Bar(
                        x=rates.Place.tolist(),
                        y=rates['value'].tolist(),
                        marker_color=PALETTE[:2],
                        text=[
                            fmt(v)
                            for v in rates['value']
                        ],
                        textposition='outside',
                        cliponaxis=False,
                        hovertemplate=(
                            '%{x}<br>%{y:,.2f}'
                            '<extra></extra>'
                        ),
                    )
                )
                finish(
                    fig,
                    MEASURES[measure][2]
                    + (
                        '' if mode == 'Totals'
                        else ' · '+mode.lower()
                    ),
                )
                fig.update_yaxes(
                    range=[
                        0,
                        max(
                            float(rates['value'].max()),
                            1,
                        )*1.22,
                    ]
                )
                draw(fig, 'dl_rural_chart')

            copy(
                f'{excluded:,} selected projects '
                'have no matching classified LSOA '
                'and are outside this comparison. '
                'Denominators include all classified '
                'Cornwall LSOAs, including areas with '
                'no selected projects. Population '
                'uses the fixed 2024 estimate; area '
                'uses original boundaries, not '
                'usable planting land. Rates '
                'describe the selected period, not '
                'participation or public access.'
            )
            st.download_button(
                'Download this comparison',
                rates.to_csv(index=False),
                'delivery_rural_urban.csv',
                'text/csv',
            )

        with st.expander(
            'Coverage and project records'
        ):
            copy(
                'Zeros remain recorded zeros; '
                'missing numeric quantities remain '
                'unknown. Headline and category '
                'totals sum available measurements, '
                'so inspect missing counts before '
                'comparing. The time chart leaves '
                'any affected year blank to avoid '
                'presenting an incomplete stack as '
                'a complete total.'
            )

            for field, _, label in list(
                MEASURES.values()
            )[:3]:
                copy(
                    label + ': '
                    + str(int(
                        frame[field].isna().sum()
                    ))
                    + ' missing measurements; '
                    + str(int(
                        frame[field].eq(0).sum()
                    ))
                    + ' recorded zeros.'
                )

            st.download_button(
                'Download selected projects',
                frame.to_csv(index=False),
                'delivery_selected_projects.csv',
                'text/csv',
            )

        photo = image_tag(
            find_image(
                'delivery_coastal_footer_v2.png',
                'progress_coastal_footer.png',
                'cornwall_coast.png',
            ),
            alt='Cornish coastal landscape',
        )

        st.markdown(
            '<section class="dl-footer">'
            + photo
            + '<div class="dl-footer-copy">'
            '<h2>A more wooded,<br>'
            'resilient Cornwall</h2>'
            '<div class="dl-copy">'
            'Explore the landscape context '
            'around recorded delivery.</div>'
            '<a class="dl-button" href="'
            + page_link('Landscape')
            + '">Explore the landscape '
            '&nbsp; →</a></div></section>',
            unsafe_allow_html=True,
        )
