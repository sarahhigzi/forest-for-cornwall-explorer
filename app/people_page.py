# This file builds the People and Access page. It puts planting
# alongside information about local communities so people can
# compare the places where projects have been recorded.

from copy import deepcopy
from html import escape
from pathlib import Path
import json

import numpy as np
import pandas as pd
import folium
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium
from home_page import HOME_STYLE, NAVIGATION, page_link, image_tag
from people_analysis import (GOLD, ROSE, PURPLE, NO_DATA, SCALE, colour,
                             decile_colour, load_areas, summarise, proximity_estimates)

APP=Path(__file__).resolve().parent
ROOT=APP.parent
FOREST,TEAL,BLUE='#153d32','#3f9294','#527fa5'
THEMES={'Deprivation':'imd_decile','Health deprivation':'health_decile',
        'Population':'population_2024','Project distribution':'project_count'}
STYLE='''<style>
body:has(.st-key-people_design) [data-testid="stMainBlockContainer"]{max-width:1600px!important;padding:28px 32px 44px calc(var(--ffc-rail,210px) + 32px)!important;}
.st-key-people_design{font-family:Arial,Helvetica,sans-serif;color:#153d32;}
.st-key-people_design .pa-copy,.st-key-people_design [data-testid="stMarkdownContainer"] p{font:14px/1.7 Arial,Helvetica,sans-serif;color:#687363;max-width:none!important;overflow-wrap:anywhere;}
.pa-copy{margin:10px 0 18px;}
.pa-crumb{font-size:13px;color:#687363;border-bottom:1px solid #dce0d3;padding-bottom:16px;}
.pa-hero{display:grid;grid-template-columns:1fr 1.1fr;gap:22px;align-items:center;min-height:350px;margin:18px 0 12px;}
.pa-hero>div{min-width:0;}
.pa-hero-art{width:100%;height:370px;object-fit:contain;}
html body [data-testid="stAppViewContainer"] [data-testid="stMain"] [data-testid="stMainBlockContainer"] .st-key-people_design .pa-hero h1{font-size:var(--ffc-title-size,clamp(44px,5.1vw,78px))!important;line-height:1.02!important;letter-spacing:-.065em!important;margin:14px 0 24px!important;}
.st-key-people_design .pa-hero .pa-copy{font-size:17px;line-height:1.65;}
.pa-figures{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:22px 0;}
.pa-figures>div{padding:6px 22px;border-left:1px solid #dce0d3;min-width:0;}
.pa-figures>div:first-child{border:0;padding-left:0;}
.pa-figures strong{display:block;font-size:clamp(25px,2.8vw,39px);line-height:1.15;margin-bottom:12px;letter-spacing:-.04em;}
.pa-figures span{font-size:13px;line-height:1.5;color:#687363;}
.st-key-people_design [class*="st-key-pa_section_"]{background:#f0efe7;border:1px solid #e1e4d7;border-radius:24px;padding:28px;margin-top:24px;}
.st-key-people_design h2{margin:10px 0 14px!important;}
.st-key-people_design h3{font-size:22px!important;margin:16px 0!important;}
.pa-note{padding:18px 22px;background:#e3ece5;border-radius:14px;margin:16px 0;}
.pa-note .pa-copy{margin:0;}
.pa-profile{background:#faf9f4;border:1px solid #dce2d2;border-radius:18px;padding:22px;margin-bottom:18px;}
.pa-row{display:flex;justify-content:space-between;gap:18px;padding:11px 0;border-bottom:1px solid #e1e4d7;font-size:13px;line-height:1.5;color:#687363;}
.pa-row:last-child{border:0;}
.pa-row strong{color:#153d32;text-align:right;}
.pa-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:20px 0;}
.pa-card{background:#faf9f4;border:1px solid #dce2d2;border-radius:20px;padding:22px;min-width:0;}
.pa-card small{font-size:11px;letter-spacing:.1em;color:#387f78;font-weight:700;}
.pa-card .pa-copy{margin-bottom:0;}
.pa-illustration{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:center;}
.pa-illustration img{width:100%;height:auto;max-height:320px;object-fit:contain;border-radius:16px;}
.pa-method{color:#687363;font:13px/1.7 Arial;}
.st-key-people_design [data-testid="stColumn"]{min-width:0;}
.st-key-people_design [data-testid="stExpander"]{background:#f7f6f0;border:1px solid #cdd4c9;border-radius:14px;}
.st-key-people_design [data-testid="stLatex"]{overflow-x:auto;padding:16px 0;}
.st-key-people_design iframe{border-radius:16px;}
.pa-legend{display:flex;gap:8px 18px;flex-wrap:wrap;font:13px/1.5 Arial;color:#536354;margin:12px 0;}
.pa-legend i{display:inline-block;width:12px;height:12px;margin-right:7px;border-radius:3px;vertical-align:middle;}
.pa-footer{position:relative;isolation:isolate;display:flex;align-items:center;min-height:300px;border-radius:24px;overflow:hidden;margin-top:28px;}
.pa-footer>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-2;}
.pa-footer:before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,rgba(14,45,35,.94),rgba(14,45,35,.6) 65%,rgba(14,45,35,.15));}
.pa-footer>div{padding:32px;max-width:760px;}
html body [data-testid="stAppViewContainer"] [data-testid="stMain"] [data-testid="stMainBlockContainer"] .st-key-people_design .pa-footer h2{color:#faf9f4!important;-webkit-text-fill-color:#faf9f4!important;}
.st-key-people_design .pa-footer .pa-copy{color:#faf9f4!important;}
.pa-links{display:flex;gap:12px;flex-wrap:wrap;}
.pa-links a{background:#cddd79;border-radius:30px;padding:10px 16px;color:#153d32!important;text-decoration:none;font:700 13px Arial;}
@media(max-width:1000px){.pa-cards{grid-template-columns:1fr;}.pa-figures{grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 0;}.pa-figures>div:nth-child(3){border:0;padding-left:0;}}
@media(max-width:850px){.pa-hero,.pa-illustration{grid-template-columns:1fr;}.pa-hero-art{height:290px;}.st-key-people_design [data-testid="stHorizontalBlock"]{flex-direction:column;}.st-key-people_design [data-testid="stColumn"]{width:100%!important;flex:1 1 100%!important;}}
@media(max-width:600px){body:has(.st-key-people_design) [data-testid="stMainBlockContainer"]{padding:20px 18px 32px!important;}.st-key-people_design [class*="st-key-pa_section_"]{padding:18px;border-radius:18px;}.pa-hero-art{height:240px;}.pa-footer>div{padding:22px;}.pa-figures>div{padding-left:14px;padding-right:10px;}}

.pa-card{position:relative;padding:28px;}
.pa-card-label{font:700 12px/1.5 Arial;letter-spacing:.14em;color:#83965a;margin:8px 48px 26px 0;}
.pa-card-number{position:absolute;right:22px;top:22px;width:42px;height:42px;display:grid;place-items:center;border-radius:50%;background:#eaf0df;color:#83965a;font:15px Arial;}
.pa-card:nth-child(2) .pa-card-label{color:#387f78;}
.pa-card:nth-child(2) .pa-card-number{color:#387f78;background:#e3efeb;}
.pa-card:nth-child(3) .pa-card-label{color:#b48732;}
.pa-card:nth-child(3) .pa-card-number{color:#b48732;background:#f2eadc;}
.st-key-people_design .pa-card h3{font-size:22px!important;line-height:1.25!important;margin:0 0 18px!important;}
.st-key-people_design .pa-card h3:after{display:none!important;content:none!important;}
.pa-card-status{margin-top:24px!important;font-size:12px!important;}
</style>'''


def html(value):
    st.markdown(value,unsafe_allow_html=True)


def copy(value):
    html('<div class="pa-copy">'+escape(str(value))+'</div>')


def note(value):
    html('<div class="pa-note"><div class="pa-copy">'+escape(str(value))+'</div></div>')


def heading(number,title,description):
    html('<div class="pg-kicker">'+number+' · PEOPLE & ACCESS</div><h2>'+escape(title)+'</h2>')
    copy(description)


def picture(filename,css='',alt='Illustrative Cornish landscape; not an analytical map'):
    path=APP/'assets/images'/filename
    return image_tag(path if path.is_file() else None,alt=alt,css_class=css,lazy='hero' not in css)


def display(value,decimals=0):
    return 'Not recorded' if pd.isna(value) else f'{value:,.{decimals}f}'


def figures(items):
    html('<div class="pa-figures">'+''.join('<div><strong>'+escape(str(v))+'</strong><span>'+escape(k)+'</span></div>' for k,v in items)+'</div>')


def draw(fig,key,x=None,y=None,height=360):
    fig.update_layout(template='none',height=height,font=dict(family='Arial, Helvetica, sans-serif',size=13,color=FOREST),
                      paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
                      margin=dict(l=82,r=24,t=36,b=78),legend=dict(orientation='h',y=1.14,x=0),
                      hoverlabel=dict(bgcolor='#faf9f4'),barmode='group')
    fig.update_xaxes(title=x,showgrid=False,automargin=True,zeroline=False)
    fig.update_yaxes(title=y,title_standoff=20,gridcolor='#dce0d3',automargin=True,zeroline=False)
    st.plotly_chart(fig,width='stretch',theme=None,key=key,config={'displayModeBar':False})


def area_map(document,areas,mapped,theme,selected,show_points):
    doc=deepcopy(document)
    lookup=areas.set_index('lsoa_code')
    field=THEMES[theme]
    valid=areas[field].dropna()
    minimum,maximum=(valid.min(),valid.max()) if len(valid) else (0,0)
    is_decile=field.endswith('decile')
    for f in doc['features']:
        p=f['properties']; row=lookup.loc[p['lsoa_code']]
        v=row[field]
        p['_fill']=decile_colour(v) if is_decile else colour((v-minimum)/(maximum-minimum) if maximum>minimum else .5) if pd.notna(v) else NO_DATA
        p['_label']=str(row.display_name)+' · '+str(p['lsoa_code'])
        p['_theme']=display(v)
        p['_count']=display(row.project_count)
    m=folium.Map(location=[50.35,-4.85],zoom_start=9,tiles='OpenStreetMap',control_scale=True,prefer_canvas=True)
    folium.GeoJson(doc,name=theme,style_function=lambda f:{'fillColor':f['properties']['_fill'],
        'fillOpacity':.85,'color':FOREST if f['properties']['lsoa_code']==selected else '#faf9f4',
        'weight':2.8 if f['properties']['lsoa_code']==selected else .6},
        highlight_function=lambda f:{'weight':2,'color':FOREST},
        tooltip=folium.GeoJsonTooltip(fields=['_label','_theme','_count'],aliases=['Area',theme,'Recorded projects'],sticky=False)).add_to(m)
    if show_points and {'latitude','longitude'}.issubset(mapped):
        points=folium.FeatureGroup(name='Recorded project points').add_to(m)
        coords=mapped.copy()
        for c in ['latitude','longitude']:coords[c]=pd.to_numeric(coords[c],errors='coerce')
        coords=coords.loc[coords.latitude.between(-90,90)&coords.longitude.between(-180,180)]
        for row in coords.itertuples():
            folium.CircleMarker([row.latitude,row.longitude],radius=3,color='#faf9f4',weight=.6,
                                fill=True,fill_color=FOREST,fill_opacity=.9,
                                tooltip='Recorded project '+escape(str(getattr(row,'planting_number','')))).add_to(points)
    chosen=next((f for f in doc['features'] if f['properties']['lsoa_code']==selected),None)
    if chosen:
        m.fit_bounds(folium.GeoJson(chosen).get_bounds(),max_zoom=13)
    low='Lower deprivation<br>Decile 10' if is_decile else 'Low<br>'+display(minimum)
    high='Higher deprivation<br>Decile 1' if is_decile else 'High<br>'+display(maximum)
    m.get_root().html.add_child(folium.Element(
        '<div style="position:absolute;bottom:28px;right:12px;z-index:1000;width:240px;max-width:70vw;padding:16px;'
        'background:#faf9f4;border:1px solid #dce2d2;border-radius:14px;font:12px/1.5 Arial;color:#45554b">'
        '<strong style="color:#153d32;font-size:15px">'+theme+'</strong>'
        '<div style="height:8px;margin-top:12px;border-radius:3px;background:linear-gradient(to right,'+GOLD+','+ROSE+','+PURPLE+')"></div>'
        '<div style="display:flex;justify-content:space-between;margin-top:6px"><span>'+low+'</span><span style="text-align:right">'+high+'</span></div>'
        '<div style="border-top:1px solid #dce2d2;margin-top:12px;padding-top:9px">'
        '<span style="color:#153d32">●</span> Projects &nbsp;&nbsp; <span style="color:#92998f">■</span> No data</div></div>'))
    folium.LayerControl(collapsed=True).add_to(m)
    return m


def map_panel(areas,doc,mapped):
    heading('01','Planting in its local context','Compare recorded project locations with the communities around them. An LSOA is a small statistical area; it is not a planting site or a community boundary.')
    theme=st.radio('Map layer',list(THEMES),horizontal=True,key='pa_theme_new',label_visibility='collapsed')
    available=areas.sort_values('display_name')
    labels={r.lsoa_code:f'{r.display_name} · {r.lsoa_code}' for r in available.itertuples()}
    selected=st.selectbox('Find a local area by name or LSOA code',[None]+available.lsoa_code.tolist(),
                          format_func=lambda x:'All Cornwall areas' if x is None else labels[x],key='pa_local_area_new')
    show_points=st.checkbox('Show recorded project points',value=True,key='pa_show_points_new')
    left,right=st.columns([2.2,1],gap='large')
    with left:
        if doc:
            st_folium(area_map(doc,areas,mapped,theme,selected,show_points),height=530,use_container_width=True,returned_objects=[],key='pa_map_new')
        else:
            st.info('The prepared LSOA boundary layer is not available. The area comparisons below remain available from the checked summary table.')
        st.caption('Gold indicates lower values; purple indicates higher values. For deprivation, decile 1 is most deprived and decile 10 is least deprived nationally. Grey means no valid value is recorded.')
    with right:
        if selected:
            row=areas.set_index('lsoa_code').loc[selected]
            rows=[('Recorded projects',display(row.project_count)),('National IMD decile',display(row.imd_decile)),
                  ('Health deprivation decile',display(row.health_decile)),('Residents (2024)',display(row.population_2024)),
                  ('Rural–urban classification',row.urban_rural),('Projects per 10,000 residents',display(row.projects_per_10k,1))]
            html('<div class="pa-profile"><h3>'+escape(str(row.display_name))+'</h3>'+''.join('<div class="pa-row"><span>'+k+'</span><strong>'+escape(str(v))+'</strong></div>' for k,v in rows)+'</div>')
        else:
            known=areas.project_count.notna()
            coverage=100*areas.loc[known,'project_count'].gt(0).mean() if known.any() else np.nan
            html('<div class="pa-profile"><h3>Recorded area coverage</h3><div style="font-size:40px;font-weight:700">'+display(coverage,1)+'%</div><div class="pa-copy">of areas with a known project count contain at least one assigned project point.</div></div>')
        copy('Deprivation describes conditions across an area, not every person living there. The health layer is also an area indicator; it does not measure participants’ health or changes following planting.')
        copy('Selecting an area changes the map focus and this profile. The comparisons below continue to show all Cornwall areas, so the local view can be read against the countywide picture.')
    note('An area with zero recorded projects may still contain woodland, trees or planting outside this programme. A point records a project location, not its full footprint or permission to visit.')


def decile_axis(fig, deciles):
    labels=[str(int(value)) for value in sorted(set(deciles))]
    for trace in fig.data:
        if trace.x is not None:
            trace.x=[str(int(value)) for value in trace.x]
    fig.update_xaxes(type='category',categoryorder='array',categoryarray=labels,
                     tickmode='array',tickvals=labels,ticktext=labels,
                     range=[-.5,len(labels)-.5])


def absent_decile_note(areas, field):
    present=set(areas[field].dropna().astype(int))
    absent=sorted(set(range(1,11))-present)
    if absent:
        noun='decile' if len(absent)==1 else 'deciles'
        st.caption('No Cornwall LSOAs in this dataset fall within national '+noun+' '+', '.join(map(str,absent))+'. These categories are omitted from this comparison; the original decile numbers are retained.')


def deprivation_panel(areas):
    heading('02','Does the pattern change when population is considered?','Project counts show where activity is recorded. Rates compare that activity with the number of residents, while area coverage shows how widely projects are spread.')
    label=st.radio('Compare by',['Overall deprivation','Health deprivation'],horizontal=True,key='pa_compare_domain')
    field='imd_decile' if label=='Overall deprivation' else 'health_decile'
    summary=summarise(areas,field)
    if summary.empty:
        st.info('No valid deprivation deciles are available for this comparison.');return
    cols=st.columns(2,gap='large')
    absent_decile_note(areas,field)
    colours=[decile_colour(d) for d in summary[field]]
    with cols[0]:
        st.subheader('Recorded project counts')
        fig=go.Figure(go.Bar(x=summary[field],y=summary.projects,marker_color=colours,customdata=summary[['areas','with_projects']],
             hovertemplate='Decile %{x}<br>%{y:,} projects<br>%{customdata[0]} areas; %{customdata[1]} with projects<extra></extra>'))
        decile_axis(fig,summary[field])
        draw(fig,'pa_decile_counts','National deprivation decile','Recorded projects')
    with cols[1]:
        st.subheader('Projects per 10,000 residents')
        fig=go.Figure(go.Bar(x=summary[field],y=summary.projects_per_10k,marker_color=colours,customdata=summary[['population','rate_areas','rate_projects']],
             hovertemplate='Decile %{x}<br>%{y:.1f} projects per 10,000 residents<br>%{customdata[0]:,} residents in %{customdata[1]} eligible areas<br>%{customdata[2]:,} projects in those areas<extra></extra>'))
        decile_axis(fig,summary[field])
        draw(fig,'pa_decile_rates','National deprivation decile','Projects per 10,000 residents')
    copy('Decile 1 is most deprived nationally; 10 is least deprived. A missing bar means there are no eligible observations, rather than zero delivery. Rates use only areas with a known project count and a positive population, so their project totals can differ from the count chart.')
    valid_rates=summary.loc[summary.projects_per_10k.notna()]
    if len(valid_rates):
        peak=valid_rates.loc[valid_rates.projects_per_10k.idxmax()]
        note(f'The highest recorded population-adjusted rate in this comparison is {peak.projects_per_10k:.1f} projects per 10,000 residents in national decile {int(peak[field])}. This group contains {int(peak.areas):,} areas, of which {int(peak.with_projects):,} have a recorded project. Read the rate alongside those counts: a high rate does not necessarily mean activity is spread across many places.')
    left,right=st.columns(2,gap='large')
    with left:
        st.subheader('Areas with and without projects')
        copy('Share of areas with a known project count (%)')
        fig=go.Figure()
        fig.add_bar(x=summary[field],y=100*summary.with_projects/summary.known_counts.replace(0,np.nan),name='With projects',marker_color=FOREST,
                    customdata=summary.with_projects,hovertemplate='Decile %{x}<br>%{customdata} areas with projects (%{y:.1f}%)<extra></extra>')
        fig.add_bar(x=summary[field],y=100*summary.zero_projects/summary.known_counts.replace(0,np.nan),name='Zero projects',marker_color='#bdc8b6',
                    customdata=summary.zero_projects,hovertemplate='Decile %{x}<br>%{customdata} areas with zero projects (%{y:.1f}%)<extra></extra>')
        fig.update_layout(barmode='stack');decile_axis(fig,summary[field]);fig.update_yaxes(range=[0,100])
        # Keep this as stacked coverage, rather than the default grouped comparison.
        fig.update_layout(template='none',height=360,font=dict(family='Arial',size=13,color=FOREST),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',margin=dict(l=72,r=24,t=58,b=78),legend=dict(orientation='h',y=1.15))
        fig.update_xaxes(title='National deprivation decile',automargin=True,title_standoff=20);fig.update_yaxes(title=None,automargin=True,tickmode='array',tickvals=[0,20,40,60,80,100],ticktext=['0%','20%','40%','60%','80%','100%'],gridcolor='#dce0d3')
        st.plotly_chart(fig,width='stretch',theme=None,key='pa_decile_coverage',config={'displayModeBar':False})
    with right:
        st.subheader('Share of projects and residents')
        eligible=areas.loc[areas[field].notna() & areas.project_count.notna() & areas.population_2024.gt(0)]
        shares=summarise(eligible,field)
        if not shares.empty and shares.projects.sum()>0:
            fig=go.Figure()
            fig.add_bar(x=shares[field],y=100*shares.projects/shares.projects.sum(),name='Project share',marker_color=PURPLE)
            fig.add_bar(x=shares[field],y=100*shares.population/shares.population.sum(),name='Resident share',marker_color=GOLD)
            decile_axis(fig,summary[field])
            draw(fig,'pa_project_population_share','National deprivation decile','Share of eligible total (%)')
        else:st.info('Known positive population and project totals are needed for the share comparison.')
    note('A high project total can come from a few busy locations. Wider area coverage asks a different question: how many places have any recorded activity? Neither measure shows the size, quality or public accessibility of the planting.')
    st.caption(f'{areas[field].isna().sum():,} areas have no valid {label.lower()} decile; {areas.project_count.isna().sum():,} have no valid project count. These values are excluded from the relevant comparisons.')
    with st.expander('How the comparisons are calculated'):
        st.latex(r'\text{Projects per 10,000 residents}=10,000\times\frac{\sum_i C_i}{\sum_i P_i}')
        copy('C is the number of assigned project points and P is the resident population of each eligible area in the group. Counts and populations are added first; individual area rates are not averaged. A project is not a person receiving a benefit.')
        st.latex(r'\text{Area coverage (\%)}=100\times\frac{\text{Areas with at least one project}}{\text{Areas with a known project count}}')
        copy('The share chart divides each group’s projects and residents by their respective totals across the same eligible areas. Equal shares would describe population-proportional delivery, not prove that different communities’ needs have been met equally.')


def rural_panel(areas):
    heading('03','Read rural and urban patterns together','A countywide pattern can hide differences between settlements. Compare rural and urban areas, then check whether the same pattern appears across deprivation levels.')
    absent_decile_note(areas,'imd_decile')
    summary=summarise(areas,'urban_rural')
    left,right=st.columns(2,gap='large')
    measure=st.selectbox('Rural–urban comparison measure',['Projects per 10,000 residents','Recorded projects','Areas with projects (%)'],key='pa_rural_measure')
    metric={'Projects per 10,000 residents':'projects_per_10k','Recorded projects':'projects','Areas with projects (%)':'coverage_pct'}[measure]
    with left:
        st.subheader('Rural–urban comparison')
        fig=go.Figure(go.Bar(x=summary.urban_rural,y=summary[metric],marker_color=[FOREST,TEAL,BLUE][:len(summary)],
                    customdata=summary[['areas','population','projects']],
                    hovertemplate='%{x}<br>%{y:.1f}<br>%{customdata[0]} areas<br>%{customdata[1]:,} eligible residents<br>%{customdata[2]:,} recorded projects<extra></extra>'))
        draw(fig,'pa_rural_totals',None,measure)
    with right:
        st.subheader('Within each deprivation decile')
        rows=[]
        valid=areas.loc[areas.imd_decile.notna()]
        for (decile,kind),sub in valid.groupby(['imd_decile','urban_rural'],observed=True):
            s=summarise(sub,'urban_rural').iloc[0]
            rows.append({'decile':int(decile),'kind':kind,'value':s[metric],'areas':s.areas})
        if rows:
            cells=pd.DataFrame(rows);groups=sorted(cells.kind.unique())
            deciles=sorted(cells.decile.unique().tolist())
            grid=cells.pivot(index='kind',columns='decile',values='value').reindex(index=groups,columns=deciles)
            ns=cells.pivot(index='kind',columns='decile',values='areas').reindex(index=groups,columns=deciles)
            fig=go.Figure(go.Heatmap(x=deciles,y=groups,z=grid.to_numpy(),customdata=ns.to_numpy(),colorscale=SCALE,
                    colorbar=dict(title='Value',thickness=12),hoverongaps=False,
                    hovertemplate='%{y} · decile %{x}<br>%{z:.1f}<br>%{customdata} areas<extra></extra>'))
            decile_axis(fig,deciles)
            draw(fig,'pa_rural_heatmap','National IMD decile',None)
            st.caption('Blank cells have no eligible value. Hover to see the number of areas; results based on only a few areas need particular care. Cell colour describes the selected measure, not deprivation itself.')
    if len(summary):
        copy(' · '.join(f'{row.urban_rural}: {display(row.projects)} projects across {int(row.areas)} areas; {display(row.projects_per_10k,1)} projects per 10,000 residents' for row in summary.itertuples())+'.')
    copy('These comparisons describe where project points fall. They do not account for project size, available land or the practical reasons that landowners took part. A higher rural rate is therefore a prompt to examine delivery conditions, rather than a measure of greater community benefit.')


def proximity_panel(areas,mapped):
    heading('04','How many residents may live near recorded planting?','Distance provides a first view of residential proximity. It does not show a walking route, an entrance or whether the planting is open to the public.')
    summary,error=proximity_estimates(ROOT,areas,len(mapped) if len(mapped) else None)
    if error:
        st.info(error)
    else:
        radius=st.select_slider('Distance from a recorded project point',options=summary.distance_m.tolist(),value=500 if 500 in summary.distance_m.values else int(summary.distance_m.iloc[0]),format_func=lambda x:f'{x:,} m',key='pa_proximity_radius')
        row=summary.set_index('distance_m').loc[radius]
        figures([('Estimated residents nearby','≈ '+display(round(row.estimated_residents,-2))),('Share of resident population',display(row.share_pct,1)+'%'),('Distance from project points',f'{radius:,} m'),('Population reference year','2024')])
        left,right=st.columns(2,gap='large')
        with left:
            st.subheader('How the estimate changes with distance')
            fig=go.Figure(go.Scatter(x=summary.distance_m,y=summary.estimated_residents,mode='lines+markers',line=dict(color=TEAL,width=3),marker=dict(size=10),
                    customdata=summary.share_pct,hovertemplate='%{x:,} m<br>Approximately %{y:,.0f} residents<br>%{customdata:.1f}% of population<extra></extra>'))
            fig.update_xaxes(tickvals=summary.distance_m.tolist())
            draw(fig,'pa_proximity_chart','Straight-line distance (m)','Estimated residents')
        with right:
            copy('Widening the distance includes more land and may include more homes. This changes the question being asked; it does not show an increase in the number of people who use the planting.')
            copy('The estimate assumes people are spread evenly within each LSOA. Homes may actually be clustered in a village or town, so the estimate can be too high or too low. The simplified boundaries and recorded project points also limit precision.')
        st.download_button('Download population estimates by distance',summary.to_csv(index=False).encode(),file_name='population_proximity_by_distance.csv',mime='text/csv',key='pa_proximity_download')


def overlap_panel():
    html('<div class="pa-illustration">'+picture('people_merged_buffers_illustration.png')+'<div><div class="pg-kicker">WHY OVERLAP MATTERS</div><h3>One person can live near several projects</h3><div class="pa-copy">Adding a separate population estimate for every project could count the same residents several times. The prepared analysis merges overlapping distance zones before estimating the population inside them.</div><div class="pa-copy">The illustration explains overlap only. Its circles are not measured buffers or evidence of public access.</div></div></div>')
    with st.expander('How the population estimate works'):
        st.latex(r'\widehat{N}(r)=\sum_i P_i\times\frac{A(L_i\cap B_r)}{A(L_i)}')
        copy('For each area, multiply its population P by the fraction of its land inside the merged distance zones. Add those estimates across Cornwall. L is an LSOA, B is the union of all project-point buffers at distance r, and A means area. The published preparation uses metre-based spatial calculations and simplified display boundaries.')
        copy('This estimates residents near recorded points, not residents near verified planting boundaries. It does not measure visits, participation or wellbeing. Only the distances already calculated in the prepared analysis are offered.')


def access_panel(areas,mapped):
    heading('05','What would make nearby planting usable?','A planting project can be close to homes while remaining difficult to reach. Paths, entrances and site permissions help explain the difference between something being nearby and somewhere people can visit.')
    path=ROOT/'outputs/people_access/access_and_tree_context_report.json'
    report=json.loads(path.read_text()) if path.is_file() else {}
    analyses=report.get('analyses',{})
    specs=[('Public Rights of Way','prow','A mapped path can indicate a nearby route, but does not establish a right to enter the planting site.'),
           ('Greenspace entrances','greenspace_entrances','An entrance helps locate access to a mapped greenspace. It does not show that the planting project itself is publicly accessible.'),
           ('Existing tree context','tree_context','Existing woodland and trees outside woodland help describe what an area already contains. Mapped woodland extent is not the same as canopy cover.')]
    cards=[]
    for index,(title,key,description) in enumerate(specs,1):
        status='Prepared evidence available' if analyses.get(key,{}).get('complete') is True else 'Not yet measured here'
        cards.append('<div class="pa-card"><div class="pa-card-label">'+['PATHS','ENTRANCES','TREE CONTEXT'][index-1]+'</div><div class="pa-card-number">'+f'{index:02d}'+'</div><h3>'+title+'</h3><div class="pa-copy">'+description+'</div><div class="pa-copy pa-card-status">'+status+'.</div></div>')
    html('<div class="pa-cards">'+''.join(cards)+'</div>')
    for title,key,_ in specs[:2]:
        entry=analyses.get(key,{})
        if entry.get('complete') is not True:continue
        filename={'prow':'project_prow_distance.csv','greenspace_entrances':'project_greenspace_entrance_distance.csv'}[key]
        source=ROOT/'outputs/people_access'/filename
        if not source.is_file():continue
        data=pd.read_csv(source)
        if not {'planting_number','distance_m'}.issubset(data) or data.planting_number.duplicated().any():
            st.info(title+' results need a checked, unique project identifier.');continue
        if 'planting_number' in mapped and set(data.planting_number.astype(str))!=set(mapped.planting_number.astype(str)):
            st.info(title+' results use a different project set and need updating.');continue
        values=pd.to_numeric(data.distance_m,errors='coerce')
        measured=values.loc[values.between(0,20000)]
        st.subheader('Project-point distance to '+title.lower())
        copy(f'{len(measured):,} of {len(data):,} projects have a measured nearest feature within the 20 km search limit. {len(data)-len(measured):,} have no valid distance within that search; these are not treated as zero.')
        bins=pd.cut(measured,[-.01,100,500,1000,5000,20000],labels=['0–100 m','Over 100–500 m','Over 500 m–1 km','Over 1–5 km','Over 5–20 km']).value_counts(sort=False)
        draw(go.Figure(go.Bar(x=bins.index.astype(str),y=bins.values,marker_color=TEAL)),'pa_access_'+key,'Straight-line distance','Projects')
        copy(entry.get('interpretation','Straight-line proximity to a mapped feature does not establish site access.'))
    tree=ROOT/'outputs/people_access/lsoa_tree_equity_context.csv'
    if analyses.get('tree_context',{}).get('complete') is True and tree.is_file():
        data=pd.read_csv(tree)
        if {'lsoa_name','mapped_woodland_and_tow_percent'}.issubset(data) and not data.lsoa_name.duplicated().any():
            joined=areas.merge(data[['lsoa_name','mapped_woodland_and_tow_percent']],on='lsoa_name',how='left',validate='one_to_one')
            joined['mapped_woodland_and_tow_percent']=pd.to_numeric(joined.mapped_woodland_and_tow_percent,errors='coerce')
            joined=joined.loc[joined.mapped_woodland_and_tow_percent.between(0,100) & joined.imd_decile.notna()]
            if len(joined):
                st.subheader('Existing mapped tree context and deprivation')
                fig=go.Figure(go.Scatter(x=joined.imd_decile,y=joined.mapped_woodland_and_tow_percent,mode='markers',
                    marker=dict(color=[decile_colour(d) for d in joined.imd_decile],size=8,opacity=.7),text=joined.display_name,
                    hovertemplate='%{text}<br>IMD decile %{x}<br>%{y:.1f}% mapped extent<extra></extra>'))
                draw(fig,'pa_tree_context','National IMD decile','Combined mapped extent (%)')
                copy(f'{len(joined):,} areas have a valid comparison. This combines mapped woodland extent and outside-woodland tree extent with overlap removed. It is not total canopy cover or an official Tree Equity Score.')
    note('A useful next step is to ask who can reach a site and what they can do there. Site checks and residents’ views could help turn a possible opportunity on a map into a better-informed discussion about community priorities.')


def downloads_panel(areas):
    heading('06','Data and interpretation','Download the area values behind the charts and read the source definitions. Missing values remain blank in the download; recorded zero counts remain zero.')
    cols=['display_name','lsoa_code','project_count','population_2024','projects_per_10k','imd_decile','health_decile','urban_rural']
    labels={'display_name':'Area','lsoa_code':'LSOA code','project_count':'Recorded projects','population_2024':'Residents (2024)',
            'projects_per_10k':'Projects per 10,000 residents','imd_decile':'IMD decile','health_decile':'Health deprivation decile','urban_rural':'Rural–urban class'}
    st.download_button('Download Cornwall area summary',areas[cols].rename(columns=labels).to_csv(index=False).encode(),file_name='cornwall_people_area_summary.csv',mime='text/csv',key='pa_download_new')
    with st.expander('Sources, coverage and interpretation'):
        copy('Area comparisons use the prepared landscape_context_by_lsoa.csv summary, with the Cornwall 2021 LSOA display boundaries where available. Population is labelled with its 2024 reference year. The health preparation identifies the English Indices of Deprivation 2025 as its source; national deciles compare areas across England, not just within Cornwall.')
        copy('All areas in the prepared Cornwall inventory are retained, including recorded zeros. Unknown counts are excluded from coverage calculations; missing or zero population is excluded from rates. Map boundaries and summary counts are checked for consistency before the map is shown.')
        copy('The project count concerns assigned points, regardless of planting size or type. A project crossing a boundary can still be represented by one point in one area. No personal health, use of greenspace or wellbeing outcomes are measured here. Comparisons combine sources from different dates and do not describe conditions at the time of every project.')


def people(all_projects,mapped):
    st.html(HOME_STYLE+STYLE)
    try:
        from shared_typography import apply_page_typography
    except ImportError:
        pass
    else:
        apply_page_typography()
    links=''.join('<a class="ffc-nav'+(' ffc-active' if page=='People & Access' else '')+'" href="'+page_link(page)+'" target="_self">'+escape(label)+'</a>' for label,page in NAVIGATION)
    html('<aside id="ffc-sidebar"><a class="ffc-brand" href="'+page_link('Home')+'" target="_self"><span class="ffc-brand-mark"></span><strong>FOREST FOR<br>CORNWALL</strong><small>EXPLORER</small></a><nav>'+links+'</nav></aside>')
    with st.container(key='people_design'):
        html('<div class="pa-crumb">Forest for Cornwall &nbsp; › &nbsp; People & Access</div><section class="pa-hero"><div><div class="pg-kicker">TREES. PEOPLE. THRIVING PLACES.</div><h1>Planting and the<br>places people live</h1><div class="pa-copy">Explore recorded planting alongside population and deprivation, and ask what nearby planting could mean for local communities.</div></div>'+picture('people_places_hero.png','pa-hero-art')+'</section>')
        try:
            areas,doc=load_areas(ROOT)
        except (FileNotFoundError,ValueError,KeyError) as error:
            st.error(str(error));return
        counts=areas.project_count
        figures([('Cornwall LSOAs',f'{len(areas):,}'),('Assigned project points',display(counts.sum(min_count=1))),
                 ('Areas with projects',f'{counts.gt(0).sum():,}'),('Areas with zero projects',f'{counts.eq(0).sum():,}')])
        copy(f'Countywide comparisons use all {len(areas):,} areas in the prepared inventory. {counts.isna().sum():,} areas have an unknown project count. Header and supporting artwork are illustrative, not analytical maps.')
        assigned=counts.sum(min_count=1)
        if len(mapped) and pd.notna(assigned):
            difference=len(mapped)-int(assigned)
            if difference>=0:st.caption(f'{int(assigned):,} project points are assigned to Cornwall LSOAs; {difference:,} of the {len(mapped):,} mapped records are not assigned to these areas. Unassigned projects are excluded from area comparisons.')
            else:st.warning('The prepared area counts exceed the supplied mapped records. These outputs need to be rebuilt from the same project set.')
        for key,render in [('01',lambda:map_panel(areas,doc,mapped)),('02',lambda:deprivation_panel(areas)),('03',lambda:rural_panel(areas)),
                           ('04',lambda:proximity_panel(areas,mapped)),('overlap',overlap_panel),('05',lambda:access_panel(areas,mapped)),('06',lambda:downloads_panel(areas))]:
            with st.container(key='pa_section_'+key):render()
        html('<section class="pa-footer">'+picture('people_access_harbour_photo.png',alt='Illustrative Cornish harbour landscape')+'<div><h2>Nearby is a starting point</h2><div class="pa-copy">The maps show where recorded planting sits in relation to communities. Understanding its value also means asking whether people can reach it, use it and have a say in what happens next.</div><div class="pa-links"><a href="'+page_link('Community')+'" target="_self">Explore community involvement</a><a href="'+page_link('About & Methods')+'" target="_self">Read the methods</a></div></div></section>')
