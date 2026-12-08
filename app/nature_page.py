# This file builds the Nature Recovery page. It puts planting
# locations alongside priority habitat information so people can see
# which habitats are near recorded projects.

from pathlib import Path
from html import escape
import ast
import hashlib
import json
from textwrap import wrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from home_page import HOME_STYLE, NAVIGATION, page_link, image_tag
from shared_typography import apply_page_typography

APP = Path(__file__).resolve().parent
ROOT = APP.parent
LAYER = ROOT / 'data/processed/app/layers/priority_habitats.geojson'
FOREST, BLUE, PURPLE = '#24664f', '#527fa5', '#8765a3'
GOLD, CLAY, TEAL = '#b48732', '#b26e52', '#3f9294'
PAPER = '#f7f6f0'
CHART_COLOURS = [FOREST, TEAL, BLUE, PURPLE, '#79aaa6', '#7894b4', '#9d89b2', '#91b269']
INSIDE = 'Inside mapped habitat'
OUTSIDE = 'Outside mapped habitat'
UNKNOWN = 'Relationship not recorded'
RELATIONS = [INSIDE, OUTSIDE, UNKNOWN]
COLOURS = {INSIDE: FOREST, OUTSIDE: BLUE, UNKNOWN: PURPLE}
MEASURES = {'Projects': None, 'Recorded trees': '_trees', 'Gross project area (ha)': '_area', 'Recorded hedgerow (km)': '_hedge'}
IMAGES = {'hero':'scenarios_priority_terrain_illustrative.png', 'explanation':'nature_habitat_overlay_transparent.png', 'footer':'methods_landscape_context_photo.png'}

STYLE = '''<style>
body:has(.st-key-nature_design) [data-testid="stMainBlockContainer"]{max-width:1600px!important;padding:28px 32px 44px calc(var(--ffc-rail,210px) + 32px)!important;}
.st-key-nature_design{font-family:Arial,Helvetica,sans-serif;color:#153d32;}
.st-key-nature_design .nr-copy,.st-key-nature_design [data-testid="stMarkdownContainer"] p{max-width:none!important;width:100%;font:14px/1.7 Arial,Helvetica,sans-serif;color:#687363;overflow-wrap:anywhere;}
.nr-copy{margin:10px 0 18px;}
.nr-crumb{font-size:13px;color:#687363;border-bottom:1px solid #dce0d3;padding-bottom:16px;}
.nr-hero{display:grid;grid-template-columns:1fr 1.08fr;gap:20px;align-items:center;min-height:360px;margin:18px 0;}
.nr-hero>div{min-width:0;}
.nr-hero-art{display:block;width:100%;height:390px;object-fit:contain;}
html body [data-testid="stAppViewContainer"] [data-testid="stMain"] [data-testid="stMainBlockContainer"] .st-key-nature_design .nr-hero h1{font-size:var(--ffc-title-size,clamp(44px,5.1vw,78px))!important;line-height:1.02!important;letter-spacing:-.065em!important;margin:14px 0 24px!important;}
.st-key-nature_design .nr-hero .nr-copy{font-size:17px;line-height:1.65;max-width:450px!important;}
.nr-figures{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:22px 0 14px;}
.nr-figures>div{padding:6px 22px;border-left:1px solid #dce0d3;min-width:0;}
.nr-figures>div:first-child{border:0;padding-left:0;}
.nr-figures strong{display:block;font-size:clamp(25px,2.8vw,39px);line-height:1.15;letter-spacing:-.04em;margin-bottom:12px;color:#153d32;}
.nr-figures span{display:block;font-size:13px;line-height:1.5;color:#687363;}
.st-key-nature_design [class*="st-key-nr_section_"]{background:#f0efe7;border:1px solid #e1e4d7;border-radius:24px;padding:28px;margin-top:22px;}
.st-key-nature_design h2{margin:10px 0 14px!important;}
.st-key-nature_design h3{margin:14px 0 16px!important;}
.st-key-nature_design [data-testid="stColumn"]{min-width:0;}
.st-key-nature_design [data-testid="stExpander"]{background:#f7f6f0;border:1px solid #cdd4c9;border-radius:14px;}
.st-key-nature_design iframe{border-radius:16px;}
.st-key-nature_design [data-testid="stLatex"]{text-align:center;overflow-x:auto;padding:18px 0;}
.nr-legend{display:flex;gap:10px 18px;flex-wrap:wrap;color:#354c42;font:13px/1.5 Arial;margin:12px 0 18px;}
.nr-legend span{display:inline-flex;align-items:center;gap:7px;}
.nr-legend i{display:inline-block;width:12px;height:12px;border-radius:50%;flex:none;}
.nr-summary-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:18px 0;}
.nr-summary{background:#faf9f4;border:1px solid #dce2d2;border-top:4px solid #24664f;border-radius:18px;padding:22px;min-width:0;}
.nr-summary.outside{border-top-color:#527fa5;}
.nr-summary-title{font-size:18px;font-weight:700;margin-bottom:16px;color:#153d32;}
.nr-summary dl{margin:0;}
.nr-summary dl>div{display:flex;justify-content:space-between;gap:15px;padding:9px 0;border-bottom:1px solid #e1e4d7;}
.nr-summary dl>div:last-child{border:0;}
.nr-summary dt{font-size:13px;color:#687363;}
.nr-summary dd{margin:0;text-align:right;font-size:15px;font-weight:700;color:#153d32;}
.nr-note{padding:18px 22px;background:#e3ece5;border-radius:14px;margin:16px 0;}
.nr-note .nr-copy{margin:0;}
.nr-guide-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin:22px 0;}
.nr-guide-card{position:relative;background:#faf9f4;border:1px solid #dce2d2;border-radius:22px;padding:24px;min-width:0;}
.nr-guide-label{font-size:12px;font-weight:700;letter-spacing:.14em;color:#83965a;margin:8px 45px 24px 0;}
.nr-guide-number{position:absolute;right:20px;top:20px;display:grid;place-items:center;width:38px;height:38px;border-radius:50%;font-size:14px;background:#eaf0df;color:#83965a;}
.nr-guide-card:nth-child(2) .nr-guide-label{color:#387f78;}
.nr-guide-card:nth-child(2) .nr-guide-number{background:#e3efeb;color:#387f78;}
.nr-guide-card:nth-child(3) .nr-guide-label{color:#b48732;}
.nr-guide-card:nth-child(3) .nr-guide-number{background:#f2eadc;color:#b48732;}
.st-key-nature_design .nr-guide-card h3{font-size:22px!important;line-height:1.2!important;margin:0 0 16px!important;}
.st-key-nature_design .st-key-nr_illustration_v2{background:#f0efe7;border:1px solid #e1e4d7;border-radius:24px;padding:30px;margin-top:24px;box-shadow:0 10px 28px rgba(21,61,50,.04);}
.nr-illustration-layout{display:grid;grid-template-columns:1.2fr 1fr;gap:36px;align-items:center;}
.nr-illustration-layout>div{min-width:0;}
.nr-explanation{display:block;width:100%;height:auto;max-height:380px;object-fit:contain;background:transparent;}
.nr-illustration-label{font:700 12px/1.5 Arial;letter-spacing:.16em;color:#3f9294;margin-bottom:14px;}
.nr-partial-note{padding:14px 18px;background:#e8e4f0;border-left:3px solid #8765a3;border-radius:12px;color:#354c42;font:14px/1.65 Arial;margin:14px 0 20px;}
@media(max-width:850px){.nr-illustration-layout{grid-template-columns:1fr;gap:16px;}}
@media(max-width:600px){.st-key-nature_design .st-key-nr_illustration_v2{padding:20px;border-radius:18px;}}
.nr-table-scroll{overflow:auto;max-height:380px;border:1px solid #dce0d3;border-radius:12px;background:#f7f6f0;margin:14px 0;}
.nr-table{border-collapse:collapse;width:100%;font:13px/1.6 Arial;color:#354c42;}
.nr-table th{position:sticky;top:0;background:#e4eadd;padding:11px;text-align:left!important;white-space:nowrap;}
.nr-table td{padding:10px 11px;text-align:left;border-bottom:1px solid #e1e4d7;}
.nr-footer{position:relative;isolation:isolate;display:flex;align-items:center;min-height:280px;border-radius:24px;overflow:hidden;margin-top:28px;}
.nr-footer>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-2;}
.nr-footer:before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,rgba(14,45,35,.91),rgba(14,45,35,.5) 65%,rgba(14,45,35,.12));}
.nr-footer>div{padding:32px;max-width:720px;}
html body [data-testid="stAppViewContainer"] [data-testid="stMain"] [data-testid="stMainBlockContainer"] .st-key-nature_design .nr-footer h2{color:white!important;-webkit-text-fill-color:white!important;}
.st-key-nature_design .nr-footer .nr-copy{color:#f7f6f0!important;}
.nr-links{display:flex;flex-wrap:wrap;gap:10px;}
.nr-links a{background:#cddd79;border-radius:30px;padding:10px 16px;color:#153d32!important;text-decoration:none;font-size:13px;font-weight:700;}
@media(max-width:900px){.nr-figures{grid-template-columns:repeat(2,minmax(0,1fr));gap:20px 0;}.nr-figures>div:nth-child(3){border:0;padding-left:0;}.nr-guide-grid{grid-template-columns:1fr;}}
@media(max-width:850px){.st-key-nature_design [data-testid="stHorizontalBlock"]{flex-direction:column;}.st-key-nature_design [data-testid="stColumn"]{width:100%!important;flex:1 1 100%!important;}.nr-hero{grid-template-columns:1fr;gap:0;}.nr-hero-art{height:300px;}.nr-summary-grid{grid-template-columns:1fr;}}
@media(max-width:600px){body:has(.st-key-nature_design) [data-testid="stMainBlockContainer"]{padding:20px 18px 32px!important;}.st-key-nature_design [class*="st-key-nr_section_"]{padding:18px;border-radius:18px;}.nr-footer>div{padding:22px;}.nr-hero-art{height:260px;}.nr-guide-card{padding:22px;}.nr-figures>div{padding-right:12px;padding-left:14px;}}

.nr-pattern-key{display:flex;flex-wrap:wrap;gap:12px 22px;margin:12px 0 18px;font:13px/1.5 Arial;color:#354c42;}
.nr-pattern-key span{display:inline-flex;align-items:center;gap:8px;}
.nr-pattern-key i{display:block;width:24px;height:13px;border-radius:3px;flex:none;}
</style>'''


def copy(text):
    st.markdown('<div class="nr-copy">'+escape(str(text))+'</div>',unsafe_allow_html=True)


def heading(number,title,text):
    st.markdown('<div class="pg-kicker">'+number+' · NATURE RECOVERY EVIDENCE</div><h2>'+escape(title)+'</h2>',unsafe_allow_html=True)
    copy(text)


def picture(name,css=''):
    path=APP/'assets/images'/IMAGES[name]
    return image_tag(path if path.is_file() else None,alt='Illustrative landscape — not an analytical map',css_class=css,lazy=name!='hero')


def figures(items):
    st.markdown('<div class="nr-figures">'+''.join('<div><strong>'+escape(str(value))+'</strong><span>'+escape(label)+'</span></div>' for label,value in items)+'</div>',unsafe_allow_html=True)


def legend(items):
    st.markdown('<div class="nr-legend">'+''.join('<span><i style="background:'+colour+'"></i>'+escape(label)+'</span>' for label,colour in items)+'</div>',unsafe_allow_html=True)


def quantity(value,unit='',decimals=1):
    if pd.isna(value):
        return 'Not recorded'
    return f'{value:,.{decimals}f}{unit}' if unit else f'{value:,.0f}'


def numeric(data,column):
    if column not in data:
        return pd.Series(np.nan,index=data.index,dtype=float)
    values=pd.to_numeric(data[column],errors='coerce').astype(float)
    return values.where(np.isfinite(values)&values.ge(0))


def words(value):
    if isinstance(value,str):
        if value.strip().startswith('['):
            try:
                value=ast.literal_eval(value)
            except (ValueError,SyntaxError):
                value=[value]
        else:
            value=[value]
    if not isinstance(value,(list,tuple,set,np.ndarray)):
        return ['Not recorded']
    result=[]
    for item in value:
        if item is not None and str(item).strip() and str(item).strip().casefold() not in {'nan','none','<na>'}:
            result.append(str(item).strip())
    return sorted(set(result)) or ['Not recorded']


def text(value):
    return str(value).strip() if pd.notna(value) else ''


def prepare(mapped):
    data=mapped.copy().reset_index(drop=True)
    if 'planting_number' not in data:
        raise ValueError('Nature Recovery needs a unique planting_number for each mapped project.')
    data['planting_number']=data.planting_number.map(text)
    if data.planting_number.eq('').any() or data.planting_number.duplicated().any():
        raise ValueError('Nature Recovery requires unique, non-empty project references.')
    data['_distance']=numeric(data,'nearest_priority_habitat_m')
    data['_trees']=numeric(data,'number_of_trees')
    area=next((column for column in ['gross_project_area_ha','area_ha','area_hectares','project_area_ha','total_area_ha','Gross Area (Ha)'] if column in data),None)
    data['_area']=numeric(data,area) if area else np.nan
    data['_hedge']=numeric(data,'hedgerow_planted_m')/1000
    year=next((column for column in ['planting_year','Planting Year'] if column in data),None)
    data['_year']=numeric(data,year) if year else np.nan
    data['_year']=data['_year'].where(data['_year'].mod(1).eq(0))
    data['_types']=data.planting_types.map(words) if 'planting_types' in data else [['Not recorded'] for _ in range(len(data))]
    status=data.priority_habitat_status.map(text).str.casefold() if 'priority_habitat_status' in data else pd.Series('',index=data.index)
    inside=status.isin(['inside mapped priority habitat','inside mapped habitat'])
    outside=status.isin(['outside mapped priority habitat','outside mapped habitat'])
    data['_relation']=np.select([inside,outside],[INSIDE,OUTSIDE],default=UNKNOWN)
    # A zero distance does not substitute for the prepared intersection flag.
    return data


def map_groups(data,radius):
    near=f'Outside, within {radius:,} m'
    far=f'Outside, beyond {radius:,} m'
    conditions=[data['_relation'].eq(INSIDE),data['_relation'].eq(OUTSIDE)&data['_distance'].le(radius),data['_relation'].eq(OUTSIDE)&data['_distance'].gt(radius),data['_relation'].eq(OUTSIDE)&data['_distance'].isna()]
    return pd.Series(np.select(conditions,[INSIDE,near,far,'Outside, distance not recorded'],default=UNKNOWN),index=data.index)


def relation_summary(data):
    rows=[]
    for relation in RELATIONS:
        part=data.loc[data['_relation'].eq(relation)]
        row={'Habitat relationship':relation,'Projects':len(part)}
        for field,label in [('_trees','Recorded trees'),('_area','Gross project area (ha)'),('_hedge','Recorded hedgerow (km)')]:
            row[label]=part[field].sum(min_count=1)
            row[label+' — measurements']=int(part[field].notna().sum())
        rows.append(row)
    return pd.DataFrame(rows)


def finish(fig,x=None,y=None,height=380):
    fig.update_layout(template='none',height=height,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(family='Arial,Helvetica,sans-serif',size=14,color='#354c42'),showlegend=False,margin=dict(l=35,r=42,t=22,b=65),hoverlabel=dict(bgcolor=PAPER,font=dict(size=14,color='#153d32')))
    fig.update_xaxes(title=x,automargin=True,title_standoff=26,tickfont=dict(size=14),title_font=dict(size=16),gridcolor='#dce0d3',zeroline=False)
    fig.update_yaxes(ticks='outside',ticklen=10,tickcolor='rgba(0,0,0,0)',ticklabelstandoff=10,title=y,automargin=True,title_standoff=26,tickfont=dict(size=14),title_font=dict(size=16),gridcolor='#dce0d3',zeroline=False)
    return fig


def draw(fig,key):
    st.plotly_chart(fig,width='stretch',theme=None,key=key,config={'displayModeBar':False})


def show_table(frame,key,filename):
    if frame.empty:
        copy('No matching records are available for this comparison.');return
    html=frame.to_html(index=False,escape=True,border=0,classes='nr-table',na_rep='Not recorded',float_format=lambda value:f'{value:,.2f}')
    st.markdown('<div class="nr-table-scroll">'+''.join(line.strip() for line in html.splitlines())+'</div>',unsafe_allow_html=True)
    st.download_button('Download this comparison',frame.to_csv(index=False),filename,'text/csv',key=key)


def relationship_panel(data):
    known=data['_relation'].isin([INSIDE,OUTSIDE])
    inside=int(data['_relation'].eq(INSIDE).sum())
    outside=int(data['_relation'].eq(OUTSIDE).sum())
    denominator=int(known.sum())
    a,b=st.columns([.85,1.4],gap='large')
    with a:
        if denominator:
            percent=100*inside/denominator
            fig=go.Figure(go.Pie(labels=[INSIDE,OUTSIDE],values=[inside,outside],hole=.8,sort=False,direction='clockwise',marker=dict(colors=[FOREST,'#c5d5e2'],line=dict(color='#f0efe7',width=2)),textinfo='none',hovertemplate='%{label}<br>%{value:,} project locations (%{percent})<extra></extra>'))
            fig.update_layout(template='none',height=290,paper_bgcolor='rgba(0,0,0,0)',showlegend=False,margin=dict(l=15,r=15,t=15,b=15),font=dict(family='Arial',color='#153d32'),annotations=[dict(text=f'<b>{percent:.1f}%</b>',x=.5,y=.56,showarrow=False,font=dict(size=34,color='#153d32')),dict(text='inside mapped habitat',x=.5,y=.39,showarrow=False,font=dict(size=13,color='#687363'))])
            draw(fig,'nr_relationship_donut')
            copy(f'{inside:,} of {denominator:,} selected projects with a recorded habitat relationship have their point inside mapped habitat.')
        else:
            st.info('A recorded inside/outside relationship is needed for this percentage.')
        unknown=len(data)-denominator
        if unknown:
            copy(f'{unknown:,} selected projects have no confirmed relationship and are excluded from this percentage.')
    with b:
        cards=[]
        for relation,css in [(INSIDE,''),(OUTSIDE,'outside')]:
            part=data.loc[data['_relation'].eq(relation)]
            values=[('Project locations',quantity(len(part))),('Recorded trees',quantity(part['_trees'].sum(min_count=1))),('Gross project area',quantity(part['_area'].sum(min_count=1),' ha')),('Recorded hedgerow',quantity(part['_hedge'].sum(min_count=1),' km'))]
            cards.append('<div class="nr-summary '+css+'"><div class="nr-summary-title">'+relation+'</div><dl>'+''.join('<div><dt>'+label+'</dt><dd>'+value+'</dd></div>' for label,value in values)+'</dl></div>')
        st.markdown('<div class="nr-summary-grid">'+''.join(cards)+'</div>',unsafe_allow_html=True)
        copy('Trees, project area and hedgerow length are whole-project quantities grouped by the project point. They do not measure how much planting lies inside a habitat polygon. Totals use available measurements; all-missing quantities remain unknown.')
@st.cache_data(show_spinner=False)
def habitat_layer(path,stamp):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def coordinate_pairs(value):
    if isinstance(value,(list,tuple)):
        if len(value)>=2 and isinstance(value[0],(int,float)) and isinstance(value[1],(int,float)):
            yield value[:2]
        else:
            for child in value:
                yield from coordinate_pairs(child)


def map_points(data):
    if not {'latitude','longitude'}.issubset(data.columns):
        return data.iloc[0:0].copy()
    lat=pd.to_numeric(data.latitude,errors='coerce');lon=pd.to_numeric(data.longitude,errors='coerce')
    good=np.isfinite(lat)&np.isfinite(lon)&lat.between(-90,90)&lon.between(-180,180)
    points=data.loc[good].copy();points['latitude']=lat[good];points['longitude']=lon[good]
    return points


def make_map(data,radius,overlay=True,document=None):
    import folium
    from folium.plugins import MarkerCluster
    points=map_points(data)
    if points.empty:
        return None,0,'No usable coordinates match this map view.'
    south,north=float(points.latitude.min()),float(points.latitude.max())
    west,east=float(points.longitude.min()),float(points.longitude.max())
    m=folium.Map(location=[(south+north)/2,(west+east)/2],tiles='OpenStreetMap',zoom_start=9,zoom_control='topright',control_scale=True,prefer_canvas=True)
    message=''
    if overlay:
        if document is None and LAYER.is_file():
            document=habitat_layer(str(LAYER),LAYER.stat().st_mtime_ns)
        if document is None:
            message='The prepared habitat display layer is unavailable; project points and their recorded relationships are still shown.'
        else:
            features=[]
            for feature in document.get('features',[]):
                geometry=feature.get('geometry') or {}
                if geometry.get('type') not in {'Polygon','MultiPolygon'}:
                    continue
                xy=np.asarray(list(coordinate_pairs(geometry.get('coordinates',[]))),dtype=float)
                if not xy.size:
                    continue
                if not np.isfinite(xy).all() or np.any(np.abs(xy[:,0])>180) or np.any(np.abs(xy[:,1])>90):
                    message='The habitat display layer needs longitude/latitude coordinates (EPSG:4326); it has not been drawn.'
                    features=[];break
                if xy[:,0].max()<west-.03 or xy[:,0].min()>east+.03 or xy[:,1].max()<south-.03 or xy[:,1].min()>north+.03:
                    continue
                props=feature.get('properties',{})
                name=next((text(props[key]) for key in ['habitat_description','MainHabs','main_habitat','habitat','name'] if key in props and text(props[key])), 'Mapped habitat patch')
                features.append({'type':'Feature','geometry':geometry,'properties':{'Habitat':name}})
            if features:
                folium.GeoJson({'type':'FeatureCollection','features':features},name='Mapped habitats',style_function=lambda f:dict(color='#567d50',weight=.6,fillColor='#91b269',fillOpacity=.22),tooltip=folium.GeoJsonTooltip(fields=['Habitat'],sticky=False)).add_to(m)
    near=f'Outside, within {radius:,} m';far=f'Outside, beyond {radius:,} m'
    colours={INSIDE:FOREST,near:BLUE,far:CLAY,'Outside, distance not recorded':PURPLE,UNKNOWN:TEAL}
    groups=map_groups(points,radius)
    cluster=MarkerCluster(name='Project locations',options={'showCoverageOnHover':False,'spiderfyOnMaxZoom':True,'maxClusterRadius':25}).add_to(m)
    for index,row in points.iterrows():
        distance='Not recorded' if pd.isna(row['_distance']) else f'{row["_distance"]:,.1f} m'
        popup='<div style="font:14px/1.7 Arial;min-width:210px"><b>'+escape(row.planting_number)+'</b><br>'+escape(groups.loc[index])+'<br>Nearest mapped habitat: '+distance+'<br>Recorded trees: '+quantity(row['_trees'])+'<br>Gross project area: '+quantity(row['_area'],' ha')+'</div>'
        folium.CircleMarker([row.latitude,row.longitude],radius=6,color='white',weight=1.5,fill=True,fill_color=colours[groups.loc[index]],fill_opacity=.95,tooltip=escape(row.planting_number),popup=folium.Popup(popup,max_width=300)).add_to(cluster)
    folium.LayerControl(collapsed=True).add_to(m)
    m.fit_bounds([[south,west],[north,east]],padding=(28,28),max_zoom=13)
    return m,len(points),message


def distance_charts(data,radius):
    values=data['_distance'].dropna()
    if values.empty:
        copy('No selected projects have a valid habitat-distance measurement.');return
    a,b=st.columns(2,gap='large')
    with a:
        st.markdown('<h3>Distances to the nearest mapped habitat</h3>',unsafe_allow_html=True)
        bins=[0,50,100,250,500,1000,2500,5000,np.inf]
        labels=['0–<50','50–<100','100–<250','250–<500','500–<1,000','1,000–<2,500','2,500–<5,000','5,000+']
        counts,_=np.histogram(values,bins=bins)
        fig=go.Figure(go.Bar(x=counts.tolist(),y=labels,orientation='h',marker_color=CHART_COLOURS,hovertemplate='%{y} m<br>%{x:,} project locations<extra></extra>'))
        finish(fig,'Project locations','Distance band (m)',430);fig.update_yaxes(autorange='reversed',showgrid=False);draw(fig,'nr_distance_bands')
        with st.expander('Read the distance-band figures'):
            report=pd.DataFrame({'Distance band (m)':labels,'Project locations':counts,'Share of recorded distances (%)':100*counts/len(values)})
            show_table(report,'nr_distance_csv','nature_distance_bands.csv')
        copy('The symbol < means less than: 0–<50 includes decimal distances below 50 m; exactly 50 m belongs to the next band. Distances are not rounded before grouping. Zero is a recorded distance; the separate intersection flag identifies whether a point is inside mapped habitat.')
    with b:
        st.markdown('<h3>How the nearby share changes with distance</h3>',unsafe_allow_html=True)
        x=np.sort(values.unique());y=np.searchsorted(np.sort(values.to_numpy()),x,side='right')/len(values)*100
        fig=go.Figure(go.Scatter(x=(x/1000).tolist(),y=y.tolist(),mode='lines',line=dict(color=PURPLE,width=3,shape='hv'),hovertemplate='%{x:.3f} km<br>%{y:.1f}% of recorded distances<extra></extra>'))
        finish(fig,'Distance (km)','Locations with a recorded distance (%)',430);fig.update_yaxes(range=[0,100],ticksuffix='%');fig.add_vline(x=radius/1000,line_dash='dot',line_color=TEAL);draw(fig,'nr_distance_curve')
        copy(f'{len(values):,} selected projects have valid distances; {len(data)-len(values):,} do not. The dotted line marks {radius:,} m. Larger thresholds include more locations but do not demonstrate greater ecological benefit.')


def recorded_types(values):
    missing={'','not recorded','unknown','none','nan','<na>'}
    return [value for value in values if str(value).strip().casefold() not in missing]


def planting_colour(label):
    name=str(label).casefold()
    if 'hedge' in name:
        return TEAL
    if 'orchard' in name:
        return BLUE
    if 'shelterbelt' in name:
        return '#91b269'
    if 'agroforest' in name:
        return PURPLE
    if 'wood pasture' in name or 'parkland' in name:
        return GOLD
    if 'copse' in name or 'field corner' in name:
        return CLAY
    if 'natural colon' in name:
        return '#7894b4'
    if 'miyawaki' in name:
        return '#9d89b2'
    if any(word in name for word in ['woodland','forest','coppice']):
        return FOREST
    return '#7894b4'


def wrapped_label(value,width=28):
    return '<br>'.join(escape(line) for line in wrap(str(value),width=width,break_long_words=False,break_on_hyphens=False))


def planting_chart(data):
    st.markdown('<h3>Recorded planting types and habitat context</h3>',unsafe_allow_html=True)
    known=data['_types'].map(recorded_types)
    missing=int(known.map(len).eq(0).sum())
    work=data[['_relation']].copy()
    work['_types']=known
    work=work.explode('_types').dropna(subset=['_types'])
    names=work['_types'].value_counts().head(10).index.tolist()
    if not names:
        copy(f'{missing:,} selected projects have no recorded planting type. They remain in the page totals, habitat relationship summary and map. No planting-type bars are shown for this selection.')
        return
    fig=go.Figure()
    present=[]
    for relation in RELATIONS:
        counts=work.loc[work['_relation'].eq(relation),'_types'].value_counts().reindex(names,fill_value=0)
        if counts.sum():
            present.append(relation)
            pattern='/' if relation==INSIDE else '.' if relation==UNKNOWN else ''
            fig.add_bar(x=counts.tolist(),y=names,orientation='h',name=relation,marker=dict(color=[planting_colour(name) for name in names],pattern=dict(shape=pattern,fillmode='overlay',fgcolor=PAPER,size=6,solidity=.28)),opacity=1 if relation==INSIDE else .75 if relation==UNKNOWN else .9,hovertemplate=escape(relation)+'<br>%{y}: %{x:,} projects<extra></extra>')
    finish(fig,'Projects listing each type',None,max(370,42*len(names)+110))
    fig.update_layout(barmode='stack')
    fig.update_yaxes(autorange='reversed',showgrid=False,tickvals=names,ticktext=[wrapped_label(name) for name in names])
    draw(fig,'nr_planting_labels')
    styles={INSIDE:'repeating-linear-gradient(135deg,#3f9294 0px,#3f9294 3px,#f7f6f0 3px,#f7f6f0 5px)',OUTSIDE:'#8dbabc',UNKNOWN:'radial-gradient(#f7f6f0 1px,#3f9294 1px)'}
    labels={INSIDE:'Hatched: inside mapped habitat',OUTSIDE:'Plain: outside mapped habitat',UNKNOWN:'Dotted: relationship not recorded'}
    st.markdown('<div class="nr-pattern-key">'+''.join('<span><i style="background:'+styles[relation]+'"></i>'+labels[relation]+'</span>' for relation in present)+'</div>',unsafe_allow_html=True)
    copy('Colours distinguish planting types and use the same palette as the other pages. Within each bar, hatching identifies inside points and plain shading identifies outside points. Hover for the exact counts. Multi-label projects appear under each recorded type, so totals across types must not be added together.')
    copy(f'{missing:,} selected projects have no recorded planting type and are omitted from this chart only. They remain in the page totals, habitat relationship summary and map. The ten most frequently recorded types with a name are shown.')


def habitat_description_chart(data):
    field=next((column for column in ['priority_habitat_description','priority_habitat_descriptions','habitat_description','priority_habitat_main_habitat'] if column in data),None)
    if field is None:
        return
    inside=data.loc[data['_relation'].eq(INSIDE)].copy()
    if inside.empty:
        return
    st.markdown('<h3>Recorded habitat descriptions at inside points</h3>',unsafe_allow_html=True)
    descriptions=inside[field].map(words).map(recorded_types)
    missing=int(descriptions.map(len).eq(0).sum())
    counts=descriptions.explode().dropna().value_counts().head(10).sort_values()
    if counts.empty:
        copy(f'{missing:,} inside points have no recorded habitat description. No descriptions are inferred.');return
    fig=go.Figure(go.Bar(x=counts.tolist(),y=counts.index.tolist(),orientation='h',marker_color=[CHART_COLOURS[index%len(CHART_COLOURS)] for index in range(len(counts))],hovertemplate='%{y}<br>%{x:,} project locations listing this description<extra></extra>'))
    finish(fig,'Project locations',None,max(350,42*len(counts)+100));fig.update_yaxes(showgrid=False,tickvals=counts.index.tolist(),ticktext=[wrapped_label(name) for name in counts.index]);draw(fig,'nr_habitat_descriptions')
    copy(f'{missing:,} inside points have no recorded habitat description and are omitted from this chart only.')
    copy('These are habitat descriptions carried by the prepared project records. A record listing several descriptions appears in each listed group. Not recorded means the description is missing; no habitat type is inferred from the artwork or distance.')


def group_comparison(data,radius):
    options={}
    for label,fields in [('Management catchments',['management_name','management_label']),('Operational catchments',['operational_name','operational_label']),('Community areas',['LSOA21NM','lsoa_name'])]:
        field=next((field for field in fields if field in data),None)
        if field:
            options[label]=field
    if not options:
        return
    st.markdown('<h3>Compare nearby planting between areas</h3>',unsafe_allow_html=True)
    label=st.selectbox('Group projects by',list(options),key='nr_group')
    mode=st.radio('Compare nearby projects',['Number of locations','Share with recorded distances'],horizontal=True,key='nr_group_measure')
    field=options[label]
    work=data.copy();work['_group']=work[field].map(lambda value:text(value) or 'Area not recorded')
    rows=[]
    for name,part in work.groupby('_group',sort=False):
        known=int(part['_distance'].notna().sum());near=int(part['_distance'].le(radius).sum())
        rows.append({'Area':name,'Projects':len(part),'Recorded distances':known,f'Within {radius:,} m':near,'Nearby share (%)':100*near/known if known else np.nan})
    summary=pd.DataFrame(rows)
    value=f'Within {radius:,} m' if mode=='Number of locations' else 'Nearby share (%)'
    ranked=summary.loc[summary['Recorded distances'].gt(0)].nlargest(10,'Recorded distances').sort_values(value)
    if len(ranked):
        fig=go.Figure(go.Bar(x=ranked[value].tolist(),y=ranked.Area.tolist(),orientation='h',marker_color=[CHART_COLOURS[index%len(CHART_COLOURS)] for index in range(len(ranked))],customdata=ranked[[f'Within {radius:,} m','Recorded distances']].to_numpy(),hovertemplate='%{y}<br>%{customdata[0]:,.0f} nearby / %{customdata[1]:,.0f} recorded distances<extra></extra>'))
        finish(fig,f'Locations within {radius:,} m' if mode=='Number of locations' else 'Nearby share (%)',None,max(370,45*len(ranked)+110));fig.update_yaxes(showgrid=False,tickvals=ranked.Area.tolist(),ticktext=[wrapped_label(name) for name in ranked.Area])
        if mode!='Number of locations':
            fig.update_xaxes(range=[0,100],ticksuffix='%')
        draw(fig,'nr_area_comparison')
    copy('The ten areas with the most recorded distances are shown. Nearby counts include points inside mapped habitat where their recorded distance meets the threshold. Shares use available distances within each area, not every project or every resident.')
    with st.expander('Read the area comparison figures'):
        show_table(summary,'nr_areas_csv','nature_area_comparisons.csv')


def year_chart(data):
    measure=st.radio('Annual delivery measure',['Projects','Trees','Project area','Hedgerow'],horizontal=True,key='nr_annual_measure')
    include_partial=st.toggle('Include partial year (2026)',value=True,key='nr_include_partial_year')
    dated=data.loc[data['_year'].notna()].copy()
    if not include_partial:
        dated=dated.loc[dated['_year'].ne(2026)]
    if dated.empty:
        copy('No dated projects match the current year selection.')
        return
    years=sorted(dated['_year'].astype(int).unique().tolist())
    fields={'Projects':None,'Trees':'_trees','Project area':'_area','Hedgerow':'_hedge'}
    labels={'Projects':'Project locations','Trees':'Recorded trees','Project area':'Gross project area (ha)','Hedgerow':'Recorded hedgerow (km)'}
    field=fields[measure]
    groups=dated.groupby('_year')
    values=groups.size().reindex(years) if field is None else groups[field].sum(min_count=1).reindex(years)
    measurements=groups.size().reindex(years) if field is None else groups[field].count().reindex(years)
    relationships=pd.crosstab(dated['_year'],dated['_relation']).reindex(index=years,columns=RELATIONS,fill_value=0)
    custom=np.column_stack([measurements.to_numpy(),relationships.to_numpy()])
    palette=[FOREST,BLUE,TEAL,GOLD,CLAY,TEAL,'#91b269',FOREST,BLUE,PURPLE]
    colours=[GOLD if year==2026 else palette[(year-2016)%len(palette)] for year in years]
    fig=go.Figure(go.Bar(x=[str(year) for year in years],y=values.tolist(),customdata=custom,
        marker=dict(color=colours,pattern=dict(shape=['/' if year==2026 else '' for year in years],
                    fgcolor=colours,bgcolor=[PAPER if year==2026 else value for year,value in zip(years,colours)],fillmode='replace',size=10,solidity=.25)),
        hovertemplate='%{x}<br>'+escape(labels[measure])+': %{y:,.2f}<br>%{customdata[0]:,} available records<br>Inside habitat: %{customdata[1]:,} projects<br>Outside habitat: %{customdata[2]:,} projects<br>Relationship unknown: %{customdata[3]:,} projects<extra></extra>'))
    # Solid bars use their year colour; only the partial year uses a pattern.
    fig.data[0].marker.pattern.fgcolor=colours
    finish(fig,'Planting year',labels[measure],400)
    fig.update_xaxes(type='category',tickmode='array',tickvals=[str(year) for year in years],ticktext=['2026<br>(partial)' if year==2026 else str(year) for year in years],showgrid=False)
    draw(fig,'nr_year_chart')
    copy('Colours distinguish planting years. Hover over a bar to see the delivery value, available records and the number of project points inside and outside mapped habitat. The habitat counts describe project locations, even when the bar shows trees, area or hedgerow.')
    copy(f'{len(dated):,} selected projects are included in this annual chart; {data["_year"].isna().sum():,} selected projects are undated and excluded. These are project dates, not dates when habitat was created or restored. Missing quantities are excluded from their measure, and a year with no available quantity is not shown as zero. Counts are not annualised.')

    if 2026 in years:
        partial_note()


def partial_note():
    st.markdown('<div class="nr-partial-note"><strong>2026 · partial data</strong><br>The 2026 records cover only part of the year. They are not a complete annual total and should not be compared directly with complete years. The hatched 2026 bar shows recorded projects only; no full-year estimate is made.</div>',unsafe_allow_html=True)


def decision_cards():
    cards=[('EXISTING HABITATS','01','Read what is already there','A project point inside a mapped habitat tells us about location. It does not establish the condition of that habitat, the planting footprint or whether trees are appropriate for that site.'),('SURROUNDING LANDSCAPE','02','Look beyond the point','Nearby projects can be considered alongside woodland, hedgerows, rivers and local land use. Straight-line proximity is one part of that context; it does not demonstrate habitat connectivity.'),('FUTURE OPPORTUNITIES','03','Add local evidence','A verified local nature-recovery opportunity layer could support a separate alignment assessment. This page does not generate opportunity boundaries or rank planting suitability from distance alone.')]
    st.markdown('<div class="nr-guide-grid">'+''.join('<article class="nr-guide-card"><div class="nr-guide-label">'+label+'</div><div class="nr-guide-number">'+number+'</div><h3>'+title+'</h3><div class="nr-copy">'+description+'</div></article>' for label,number,title,description in cards)+'</div>',unsafe_allow_html=True)


def project_download(data):
    frame=data.drop(columns=['_types'],errors='ignore').copy()
    for column in frame:
        frame[column]=frame[column].map(lambda value:' | '.join(map(str,value)) if isinstance(value,(list,tuple,set,np.ndarray)) else value)
    return frame.rename(columns={'planting_number':'Project reference','_distance':'Nearest mapped habitat (m)','_trees':'Recorded trees','_area':'Gross project area (ha)','_hedge':'Recorded hedgerow (km)','_year':'Planting year','_relation':'Mapped habitat relationship'})


def methods(data,radius):
    with st.expander('How the habitat relationship and distances are calculated'):
        st.latex(r'P_{\mathrm{inside}}=\frac{N_{\mathrm{inside}}}{N_{\mathrm{inside}}+N_{\mathrm{outside}}}\times100\%')
        copy('The ring uses projects with a confirmed prepared inside/outside flag. Missing or unrecognised flags stay separate. A recorded zero distance is not used to manufacture an intersection flag. The map and analysis reuse prepared spatial results; display polygons are not used to recalculate them.')
        st.latex(r'P_{\mathrm{near}}(r)=\frac{N_{d_i\leq r}}{N_{\mathrm{recorded\ distance}}}\times100\%')
        copy(f'The default nearby threshold is 500 m; this view uses {radius:,} m. Near means a recorded straight-line distance no greater than the threshold, including inside points with a qualifying distance. Negative, missing and non-finite distances are excluded. Thresholds describe proximity and are not validated ecological standards.')
        copy('Trees, gross project area and hedgerow length are whole-project quantities grouped by point location. Valid zeros remain. Partial totals exclude missing quantities; a group with no recorded quantities has an unknown total. Counts by planting label overlap where projects list several labels.')
    with st.expander('Sources, coverage and interpretation'):
        figures([('Selected mapped projects',f'{len(data):,}'),('Recorded distances',f'{data["_distance"].notna().sum():,}'),('Confirmed relationships',f'{data["_relation"].ne(UNKNOWN).sum():,}'),('Relationship not recorded',f'{data["_relation"].eq(UNKNOWN).sum():,}')])
        copy('The page uses your prepared Priority Habitats Inventory relationships and distances. Natural England’s inventory includes some additional non-priority classes as well as priority habitats; the exact interpretation depends on the subset used in your preparation workflow. A point outside this layer is not evidence that no habitat exists there. Check the original source version and habitat descriptions when interpreting results.')
        copy('Project points are not verified planting boundaries. Inside, outside and nearby are spatial descriptions, not measurements of ecological recovery, suitability, habitat condition or species movement. Local opportunity-area alignment requires a separately validated source. No opportunity score or recovery outcome is inferred here.')
        st.markdown('[Natural England: Priority Habitats Inventory](https://www.data.gov.uk/dataset/4b6ddab7-6c0f-4407-946e-d6499f19fcde/priority-habitats-inventory-england)')


def nature(all_projects,mapped):
    st.html(HOME_STYLE+STYLE)
    apply_page_typography()
    links=''.join('<a class="ffc-nav'+(' ffc-active' if page=='Nature Recovery' else '')+'" href="'+page_link(page)+'" target="_self">'+escape(label)+'</a>' for label,page in NAVIGATION)
    st.markdown('<aside id="ffc-sidebar"><a class="ffc-brand" href="'+page_link('Home')+'" target="_self"><span class="ffc-brand-mark"></span><strong>FOREST FOR<br>CORNWALL</strong><small>EXPLORER</small></a><nav>'+links+'</nav></aside>',unsafe_allow_html=True)
    with st.container(key='nature_design'):
        st.markdown('<div class="nr-crumb">Forest for Cornwall &nbsp; › &nbsp; Nature Recovery</div><section class="nr-hero"><div><div class="pg-kicker">NATURE RECOVERY. RICHER HABITATS</div><h1>Explore habitats<br>and their<br>surroundings</h1><div class="nr-copy">Distinguish projects inside mapped habitats from those nearby, and explore the wider context without treating location as evidence of recovery.</div></div>'+picture('hero','nr-hero-art')+'</section>',unsafe_allow_html=True)
        try:
            data=prepare(mapped)
        except ValueError as error:
            st.error(str(error));return
        if data.empty:
            st.info('No mapped project records are available for Nature Recovery.');return
        overview=st.container()
        with st.expander('Choose the records and nearby distance'):
            years=sorted(data['_year'].dropna().astype(int).unique().tolist())
            chosen_years=st.multiselect('Planting years',years,default=years,format_func=lambda year:'2026 (partial data)' if year==2026 else str(year),key='nr_years') if years else []
            undated=st.checkbox('Include undated projects',True,key='nr_undated')
            chosen_types=st.multiselect('Planting types',sorted({label for row in data['_types'] for label in row}),key='nr_types')
            radius=st.select_slider('Nearby distance (m)',options=[100,250,500,1000,2500],value=500,key='nr_radius')
            copy('Leave planting types empty to include every label. Filters update the figures and charts. The nearby distance changes the proximity comparisons, not the recorded inside/outside relationship.')
        shown=data.loc[data['_year'].isin(chosen_years)|(data['_year'].isna()&undated)].copy()
        if chosen_types:
            shown=shown.loc[shown['_types'].map(lambda values:bool(set(values)&set(chosen_types)))]
        if shown.empty:
            st.info('No projects match these filters.');return
        with overview:
            figures([('Inside mapped habitat',f'{shown["_relation"].eq(INSIDE).sum():,}'),(f'Within {radius:,} m, including inside',f'{shown["_distance"].le(radius).sum():,}'),('Median nearest distance',quantity(shown['_distance'].median(),' m',2)),('Selected mapped projects',f'{len(shown):,}')])
            copy(f'{len(shown):,} selected mapped projects from {len(data):,} available. Delivery reporting contains {len(all_projects):,} records. Distance figures use {shown["_distance"].notna().sum():,} available measurements. The header artwork is conceptual, not an analytical map.')
        if data['_year'].eq(2026).any():
            st.markdown('<div class="nr-partial-note"><strong>2026 · partial data</strong> — records for 2026 cover only part of the year. Treat the year as incomplete when filtering or comparing planting activity.</div>',unsafe_allow_html=True)
        with st.container(key='nr_section_01'):
            heading('01','Priority habitat relationship','Keep the point location separate from the amount of planting recorded for the whole project.')
            relationship_panel(shown)
        with st.container(key='nr_section_02'):
            heading('02','Explore the mapped habitats','The street map opens automatically. Colours describe the prepared relationship and recorded proximity; polygons provide display context.')
            near=f'Outside, within {radius:,} m';far=f'Outside, beyond {radius:,} m'
            scope=st.radio('Map view',['All selected projects','Inside mapped habitat','Nearby outside mapped habitat','Beyond the nearby distance'],horizontal=True,key='nr_map_view')
            part=shown.copy()
            if scope=='Inside mapped habitat':
                part=part.loc[part['_relation'].eq(INSIDE)]
            elif scope=='Nearby outside mapped habitat':
                part=part.loc[part['_relation'].eq(OUTSIDE)&part['_distance'].le(radius)]
            elif scope=='Beyond the nearby distance':
                part=part.loc[part['_relation'].eq(OUTSIDE)&part['_distance'].gt(radius)]
            overlay=st.checkbox('Show mapped habitat polygons',True,key='nr_overlay')
            m,count,message=make_map(part,radius,overlay)
            if m is not None:
                from streamlit_folium import st_folium
                signature=part[['planting_number','_relation','_distance']].to_csv(index=False)+str((radius,overlay,scope))
                token=hashlib.sha256(signature.encode()).hexdigest()[:12]
                st_folium(m,height=510,use_container_width=True,returned_objects=[],key='nr_map_'+token)
                colours={INSIDE:FOREST,near:BLUE,far:CLAY,'Outside, distance not recorded':PURPLE,UNKNOWN:TEAL}
                counts=map_groups(map_points(part),radius).value_counts()
                legend([(f'{label} ({int(counts.get(label,0)):,})',colour) for label,colour in colours.items() if counts.get(label,0)])
                copy(f'{count:,} project locations are shown. Click a point for its recorded distance and quantities. Numbered clusters count nearby points; zoom or click to separate them. This map view changes the map only; the other comparisons retain the page filters.')
            else:
                st.info(message)
            if message and m is not None:
                copy(message)
        with st.container(key='nr_section_03'):
            heading('03','How close are recorded projects','Read the full distance distribution and how the nearby share changes as the threshold increases.')
            distance_charts(shown,radius)
        with st.container(key='nr_section_04'):
            heading('04','Compare planting and place','Explore planting labels and the distribution of nearby project locations across areas.')
            planting_chart(shown)
            habitat_description_chart(shown)
            group_comparison(shown,radius)
        with st.container(key='nr_section_05'):
            heading('05','When was planting recorded','Switch between projects and recorded delivery quantities. The colours distinguish years, and 2026 is shown as partial rather than a complete annual total.')
            year_chart(shown)
        with st.container(key='nr_section_06'):
            heading('06','From habitat context to future decisions','Use the mapped relationships as a starting point for questions that need local evidence.')
            decision_cards()
        # A sibling of section 06: the guide has its own matching rounded bubble.
        with st.container(key='nr_illustration_v2'):
            st.markdown('<div class="nr-illustration-layout"><div>'+picture('explanation','nr-explanation')+'</div><div><div class="nr-illustration-label">ILLUSTRATION GUIDE</div><h3>Read the illustration carefully</h3><div class="nr-copy">The artwork shows the idea of project points over habitat patches. Its colours, points and polygons are illustrative; use the interactive map above for the actual selected records.</div><div class="nr-copy">An existing habitat layer and a future opportunity layer answer different questions. No verified opportunity-area alignment result is displayed on this page.</div></div></div>',unsafe_allow_html=True)
        with st.container(key='nr_section_07'):
            heading('07','Methods and data coverage','Read the definitions, denominators and limits alongside the evidence.')
            methods(shown,radius)
            st.download_button('Download selected Nature Recovery records',project_download(shown).to_csv(index=False),'nature_selected_projects.csv','text/csv',key='nr_records_csv')
        links=''.join('<a href="'+page_link(page)+'" target="_self">'+label+'</a>' for label,page in [('Landscape','Landscape'),('Water','Water'),('People & Access','People & Access')])
        st.markdown('<section class="nr-footer">'+picture('footer')+'<div><h2>Explore the wider landscape</h2><div class="nr-copy">Continue into woodland context, catchments and the communities around recorded planting.</div><div class="nr-links">'+links+'</div></div></section>',unsafe_allow_html=True)
        missing=[name for name in IMAGES.values() if not (APP/'assets/images'/name).is_file()]
        if missing:
            st.caption('Move these pictures into app/assets/images: '+', '.join(missing))
