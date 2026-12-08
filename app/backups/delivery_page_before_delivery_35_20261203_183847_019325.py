"""
Forest for Cornwall Explorer — delivery and distribution.

Answer eight delivery questions with filters, comparisons and maps.
Counts include all audited projects; spatial eligibility and denominator
coverage are explicit. Funding labels do not measure money invested.
"""
from pathlib import Path
from html import escape
import json,hashlib,textwrap
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from delivery_analysis import MEASURES,ID,summarise,label_summary,annual_summary,population_comparison,funding_type_links
from future_page import insight_lines

COLOURS=["#397A57","#4D8FA8","#C49A45","#91B79B","#80618b","#b36f60","#477477","#9d814e"]
TYPE_COLOURS={"Woodland":"#397A57","Hedgerow":"#C49A45","Agroforestry":"#4D8FA8","Orchard":"#91B79B","Not recorded":"#a8afa6"}
from ui import heading

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/delivery_distribution'


PAGE_STYLE = """<style>
.st-key-delivery_design {color:#183b32;}
.st-key-delivery_design [data-testid="stPlotlyChart"] {background:transparent!important;border:0!important;box-shadow:none!important;padding:0!important;}
.st-key-delivery_design [data-testid="stTabs"] {margin-top:1rem;}
.st-key-delivery_design [data-baseweb="tab-list"] {gap:1.2rem;border-bottom:1px solid #d9ded3;flex-wrap:wrap;}
.st-key-delivery_design [data-baseweb="tab"] {height:auto;min-height:3rem;padding:.65rem .15rem;background:transparent;border-radius:0;font-family:Arial,sans-serif;color:#56665b;}
.st-key-delivery_design [aria-selected="true"] {color:#19664c!important;}
.st-key-delivery_design .delivery-heading {font-family:Georgia,serif;font-size:1.4rem;line-height:1.25;font-weight:400;margin:1.1rem 0 .45rem;color:#183b32;}
.st-key-delivery_design .delivery-stat {padding:1rem 1.1rem;border-top:3px solid var(--accent);border-bottom:1px solid #d9ded3;min-height:105px;background:transparent;}
.st-key-delivery_design .delivery-stat-value {font-family:Georgia,serif;font-size:clamp(1.65rem,2.6vw,2.6rem);line-height:1.2;color:#183b32;white-space:nowrap;}
.st-key-delivery_design .delivery-stat-label {font-family:Arial,sans-serif;font-size:.85rem;margin-top:.45rem;color:#56665b;}
.st-key-delivery_design .dash-insight {border-left:2px solid #91B79B;padding:.2rem 1rem;margin:1rem 0;color:#56665b;font: .9rem/1.6 Arial,sans-serif;}
.st-key-delivery_design .dash-insight p {margin:.35rem 0;}
.st-key-delivery_design [data-testid="stSelectbox"] {max-width:560px;}
.st-key-delivery_design .delivery-chart-label {font:600 .8rem Arial,sans-serif;letter-spacing:.07em;text-transform:uppercase;color:#56665b;margin:1rem 0 .2rem;}
.st-key-delivery_design .sankey-node text {text-shadow:none!important;}
</style>"""


def panel_title(title):
    st.markdown('<h2 class="delivery-heading">'+escape(title)+'</h2>',unsafe_allow_html=True)


def draw(fig,key):
    st.plotly_chart(fig,width='stretch',key=key,config={'displayModeBar':False,'displaylogo':False,'responsive':True})


def chart_label(text):
    st.markdown('<div class="delivery-chart-label">'+escape(text)+'</div>',unsafe_allow_html=True)


def finish_chart(fig,height=300,y_title=None):
    fig.update_layout(template='none',height=height,paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',font=dict(family='Arial, sans-serif',size=12,color='#26332D'),
        colorway=COLOURS,margin=dict(l=10,r=24,t=18,b=42),bargap=.48,
        hoverlabel=dict(bgcolor='#fffdf8',font=dict(family='Arial',size=13,color='#183b32')),
        legend=dict(orientation='h',y=-.25,x=0,font=dict(size=11)))
    fig.update_xaxes(showgrid=False,zeroline=False,automargin=True,tickfont=dict(size=11),title_font=dict(size=11))
    fig.update_yaxes(gridcolor='rgba(24,59,50,.08)',zeroline=False,automargin=True,title_text=y_title,tickfont=dict(size=11),title_font=dict(size=11))
    return fig


def number(value):
    if pd.isna(value):return 'Not recorded'
    if value==0:return '0'
    if abs(value)<.1:return f'{value:.3g}'
    return f'{value:,.0f}' if float(value).is_integer() else f'{value:,.1f}'


def funding_flow(links,show_all=False):
    """Keep every pair count; combine smaller labels for the overview only."""
    count='Projects listing both labels'
    work=links.copy()
    source_order=work.groupby('funding_source')[count].sum().sort_values(ascending=False).index.tolist()
    target_order=work.groupby('planting_type')[count].sum().sort_values(ascending=False).index.tolist()
    source_keep=source_order if show_all else source_order[:6]
    target_keep=target_order if show_all else target_order[:6]
    source_other='Other funding labels (combined)'
    target_other='Other planting types (combined)'
    work['source_display']=work.funding_source.where(work.funding_source.isin(source_keep),source_other)
    work['target_display']=work.planting_type.where(work.planting_type.isin(target_keep),target_other)
    grouped=work.groupby(['source_display','target_display'],as_index=False)[count].sum()
    sources=source_keep+([source_other] if len(source_keep)<len(source_order) else [])
    targets=target_keep+([target_other] if len(target_keep)<len(target_order) else [])
    assert int(grouped[count].sum())==int(links[count].sum()),'Flow counts changed during grouping.'
    full_labels=sources+targets
    short_labels=['<br>'.join(textwrap.wrap(str(v),30)) for v in full_labels]
    colours=['#89a88c']*len(sources)+[COLOURS[i%len(COLOURS)] for i in range(len(targets))]
    def rgba(colour):
        return 'rgba('+','.join(str(int(colour[i:i+2],16)) for i in (1,3,5))+',0.25)'
    node_count=max(len(sources),len(targets))
    fig=go.Figure(go.Sankey(arrangement='snap',orientation='h',
        textfont=dict(family='Arial, sans-serif',size=13,color='#183b32'),
        node=dict(label=short_labels,customdata=full_labels,color=colours,pad=28,thickness=12,
            line=dict(color='rgba(0,0,0,0)',width=0),
            hovertemplate='%{customdata}<br>%{value:,.0f} project–label links<extra></extra>'),
        link=dict(source=[sources.index(v) for v in grouped.source_display],
            target=[len(sources)+targets.index(v) for v in grouped.target_display],
            value=grouped[count].tolist(),
            color=[rgba(colours[len(sources)+targets.index(v)]) for v in grouped.target_display],
            customdata=[str(a)+' → '+str(b) for a,b in zip(grouped.source_display,grouped.target_display)],
            hovertemplate='%{customdata}<br>%{value:,.0f} project–label links<extra></extra>')))
    fig=finish_chart(fig,max(470,node_count*47))
    fig.update_layout(margin=dict(l=14,r=14,t=35,b=20),
        annotations=[dict(text='FUNDING LABELS',x=0,y=1.07,xref='paper',yref='paper',showarrow=False,xanchor='left',font=dict(size=10,color='#56665b')),
                     dict(text='PLANTING TYPES',x=1,y=1.07,xref='paper',yref='paper',showarrow=False,xanchor='right',font=dict(size=10,color='#56665b'))])
    return fig


def load():
    if not (OUT/'readiness_report.json').is_file():raise ValueError('Run python src/34_prepare_delivery_distribution.py first.')
    report=json.loads((OUT/'readiness_report.json').read_text())
    projects=pd.read_csv(OUT/'projects.csv',low_memory=False)
    types=pd.read_csv(OUT/'type_links.csv')
    funding=pd.read_csv(OUT/'funding_links.csv')
    areas=pd.read_csv(OUT/'areas.csv')
    return projects,types,funding,areas,report


def total_label(frame,field,suffix='',decimals=0):
    value=frame[field].sum(min_count=1)
    return 'Not recorded' if pd.isna(value) else f'{value:,.{decimals}f}'+suffix


def bars(data,label,value,key,top=8,colour='#397A57'):
    """A compact ranking with readable labels outside slender bars."""
    ranked=data.loc[data[value].notna()].nlargest(top,value).sort_values(value)
    if ranked.empty:
        st.info('No recorded measurements match this selection.')
        return
    names=ranked[label].astype(str).tolist()
    values=ranked[value].astype(float).tolist()
    labels=['<br>'.join(textwrap.wrap(name,32)) for name in names]
    fig=go.Figure(go.Bar(x=values,y=labels,orientation='h',width=.48,
        marker=dict(color=[TYPE_COLOURS.get(name,colour) for name in names],line=dict(width=0)),
        text=[number(v) for v in values],textposition='outside',textangle=0,cliponaxis=False,
        textfont=dict(size=12,color='#26332D'),customdata=names,
        hovertemplate='%{customdata}<br>'+escape(value)+': %{x:,.3g}<extra></extra>'))
    fig=finish_chart(fig,max(235,len(names)*43+60))
    fig.update_yaxes(showgrid=False)
    fig.update_xaxes(title_text=value,range=[0,max(max(values),1)*1.2],nticks=4,
        showgrid=True,gridcolor='rgba(24,59,50,.06)')
    fig.update_layout(showlegend=False,margin=dict(l=8,r=45,t=12,b=40))
    draw(fig,key)


def map_projects(frame,highlight=None,layer=None):
    import folium
    from streamlit_folium import st_folium
    from pyproj import Transformer
    eligible=frame.loc[frame.map_eligible.eq(True)].copy()
    xy=eligible[['Eastings','Northings']].apply(pd.to_numeric,errors='coerce')
    valid=np.isfinite(xy).all(axis=1);eligible=eligible.loc[valid];xy=xy.loc[valid]
    if eligible.empty:st.info('No selected project has checked map coordinates.');return
    lon,lat=Transformer.from_crs(27700,4326,always_xy=True).transform(xy.Eastings.to_numpy(),xy.Northings.to_numpy())
    m=folium.Map(location=[50.35,-4.8],zoom_start=8,tiles='OpenStreetMap',zoom_control='topright',prefer_canvas=True)
    if layer:
        path=ROOT/'data/processed/app/layers'/layer
        if path.is_file():
            document=json.loads(path.read_text())
            prefix='river_waterbody' if layer.startswith('river_waterbody') else 'operational' if layer.startswith('operational') else 'management'
            def normalise(value):
                text=str(value);return text[:-2] if text.endswith('.0') else text
            counts=eligible.groupby(prefix+'_id')[ID].nunique()
            count_lookup={normalise(k):int(v) for k,v in counts.items()}
            labels={normalise(k):str(v.iloc[0]) for k,v in eligible.groupby(prefix+'_id')[prefix+'_label']}
            for feature in document['features']:
                key=normalise(feature['properties'].get('catchment_id'))
                feature['properties']['Display catchment']=labels.get(key,feature['properties'].get('catchment_name') or 'Source name unavailable')
                feature['properties']['Selected mapped projects']=count_lookup.get(key,0)
            folium.GeoJson(document,style_function=lambda f:{'color':'#4D8FA8','weight':1.3,'fillOpacity':0.03},name='Catchment boundaries',
                tooltip=folium.GeoJsonTooltip(fields=['Display catchment','Selected mapped projects'])).add_to(m)
    for (_,row),x,y in zip(eligible.iterrows(),lon,lat):
        chosen=highlight is not None and row[ID]==highlight
        values=[]
        for field,label in [('Number of Trees','Recorded trees'),('Gross Area (Ha)','Project area (ha)'),('Hedgerow Planted (m)','Hedgerow (m)')]:
            v=row.get(field);values.append(label+': '+(f'{v:,.1f}' if pd.notna(v) else 'Not recorded'))
        popup='<b>'+escape(str(row[ID]))+'</b><br>'+'<br>'.join(escape(v) for v in values)
        popup+='<br>Planting year: '+(str(int(row['Planting Year'])) if pd.notna(row['Planting Year']) else 'Not recorded')
        popup+='<br>Catchment: '+escape(str(row.get('operational_label','Not assigned')))
        popup+='<br>Planting type: '+escape(str(row.get('Woodland Type','Not recorded')))
        popup+='<br>Funding: '+escape(str(row.get('Funding Support','Not recorded')))
        folium.CircleMarker([y,x],radius=8 if chosen else 3.5,color='#fffdf8',weight=1 if chosen else 0.4,
            fill=True,fill_color='#C49A45' if chosen else '#397A57',fill_opacity=0.95 if chosen else 0.7,
            tooltip=str(row[ID]),popup=folium.Popup(popup,max_width=300)).add_to(m)
    if highlight in eligible[ID].tolist():
        pos=eligible[ID].tolist().index(highlight);centre={'lat':float(lat[pos]),'lng':float(lon[pos])};zoom=11
    elif layer and len(eligible)>1:
        centre={'lat':float((min(lat)+max(lat))/2),'lng':float((min(lon)+max(lon))/2)}
        span=max(float(max(lon)-min(lon)),1.5*float(max(lat)-min(lat)),0.01)
        zoom=min(11,max(8,int(np.log2(360/(span*1.7)))))
    else:centre={'lat':50.35,'lng':-4.8};zoom=8
    fingerprint=hashlib.sha256((str(frame[ID].tolist())+str(highlight)+str(layer)).encode()).hexdigest()[:12]
    st_folium(m,height=470,use_container_width=True,returned_objects=[],center=centre,zoom=zoom,key='delivery_map_'+fingerprint)
    st.caption('Green: recorded project points. Gold: selected project. Blue outlines: simplified catchment boundaries where available. Points are not planting footprints.')


def delivery(all_projects=None,mapped=None):
    st.markdown(PAGE_STYLE,unsafe_allow_html=True)
    with st.container(key='delivery_design'):
        try:render()
        except (ValueError,KeyError) as error:st.warning(str(error))


def render():
    projects,types,funding,areas,report=load()
    heading('Delivery and distribution','What has planting delivered, and where?',
            'Explore what has been recorded, where delivery is concentrated and how patterns change when population and area are considered.')
    with st.expander('Filter the delivery record',expanded=False):
        with st.container(key='delivery_filters'):
            panel_title('Explore delivery')
            years=sorted(projects['Planting Year'].dropna().astype(int).unique().tolist())
            year_col,type_col,funding_col=st.columns(3,gap='medium')
            with year_col:
                chosen=st.multiselect('Planting years',years,default=years,key='delivery_years')
                undated=st.checkbox('Include undated projects',True,key='delivery_undated')
            with type_col:
                selected_types=st.multiselect('Planting types',sorted(types.planting_type.unique()),key='delivery_types')
            with funding_col:
                selected_funding=st.multiselect('Funding sources',sorted(funding.funding_source.unique()),key='delivery_funding')
            st.caption('Empty type/funding filters include all labels. Multiple selected labels use any-match within that filter. A project is counted once in headline totals.')
            show_unknown=st.checkbox('Show “Not recorded” in category charts',True,key='delivery_unknown')
            latest_partial=st.checkbox(f'{report["latest_year"]} is partial / year-to-date',True,key='delivery_partial')
            st.caption('Partial-year delivery remains visible but is labelled and is not treated as a completed year.')
        selection=projects.loc[projects['Planting Year'].isin(chosen)|(projects['Planting Year'].isna()&undated)].copy()
        if selected_types:selection=selection.loc[selection[ID].isin(types.loc[types.planting_type.isin(selected_types),ID])]
        if selected_funding:selection=selection.loc[selection[ID].isin(funding.loc[funding.funding_source.isin(selected_funding),ID])]
    with st.container(key="delivery_results"):
        if selection.empty:st.info('No projects match these filters.');return
        n=len(selection);map_count=int(selection.map_eligible.eq(True).sum())
        stats=[('Trees planted',total_label(selection,'Number of Trees'),'#19664c'),
               ('Project area',total_label(selection,'Gross Area (Ha)',' ha',1),'#89a88c'),
               ('Hedgerow planted',total_label(selection.assign(hedge_km=selection['Hedgerow Planted (m)']/1000),'hedge_km',' km',1),'#d5a044'),
               ('Projects',f'{n:,}','#3e96a7')]
        for col,(label,value,colour) in zip(st.columns(4,gap='medium'),stats):
            with col:
                st.markdown(f'<div class="delivery-stat" style="--accent:{colour}"><div class="delivery-stat-value">{escape(value)}</div><div class="delivery-stat-label">{escape(label)}</div></div>',unsafe_allow_html=True)
        st.caption(f'Filters apply to every section below. {len(projects):,} audited projects are available. Headline totals include non-mappable projects. {n-map_count:,} selected projects cannot be shown as checked map points.')
        overview,leaders,catchments,time,fund,social=st.tabs(['Planting mix','Largest projects','Catchments','Delivery over time','Funding and types','People and area rates'])
        with overview:
            panel_title('Planting mix')
            value=st.selectbox('Compare planting types by',list(MEASURES),index=2,key='delivery_type_metric')
            st.caption('Compare recorded delivery across planting categories. Switch the measure to distinguish project numbers, trees, area and hedgerow length.')
            type_summary=label_summary(selection,types,'planting_type')
            shown=type_summary if show_unknown else type_summary.loc[type_summary.planting_type.ne('Not recorded')]
            bars(shown,'planting_type',value,'delivery_type_chart',top=10)
            st.caption('Ten leading categories for the selected measure. The download contains every category; recorded zeros and missing measurements are retained.')
            insight_lines(['Projects listing several planting types contribute their full recorded project measurements to each listed category.',
                           'These category totals overlap and must not be added together. They are not estimates of separate woodland, hedge or agroforestry footprints.'])
            st.download_button('Download planting-type comparison',type_summary.to_csv(index=False),'delivery_by_type.csv','text/csv')
        with leaders:
            panel_title('Explore the largest projects')
            st.caption('Choose one measure to rank projects, then select a project to inspect its recorded location. Tree numbers and project area answer different questions.')
            measure=st.radio('Rank projects by',['Trees','Project area'],horizontal=True,key='delivery_project_measure')
            field='Number of Trees' if measure=='Trees' else 'Gross Area (Ha)'
            chart_label('Leading projects · '+('recorded trees' if measure=='Trees' else 'recorded hectares'))
            bars(selection,ID,field,'delivery_project_ranking',top=8,colour='#397A57' if measure=='Trees' else '#4D8FA8')
            choices=selection.sort_values(field,ascending=False,na_position='last')[ID].tolist()
            target=st.selectbox('Inspect a project',choices,key='delivery_project')
            row=selection.loc[selection[ID].eq(target)].iloc[0]
            details=[str(target),str(row.get('operational_label','No spatial assignment')),
                     ('Planting year: '+str(int(row['Planting Year']))) if pd.notna(row['Planting Year']) else 'Planting year not recorded']
            insight_lines(details)
            if row.map_eligible==True:map_projects(selection,highlight=target)
            else:st.info('This project is retained in delivery rankings but has no checked map location.')
        with catchments:
            panel_title('Delivery across catchments')
            st.caption('Compare delivery within the three catchment scales. Focus on one catchment to connect the ranking with the map.')
            catch_controls=st.columns(2)
            with catch_controls[0]:level=st.selectbox('Catchment level',['Management','Operational','River waterbody'],key='delivery_catchlevel')
            prefix={'Management':'management','Operational':'operational','River waterbody':'river_waterbody'}[level]
            with catch_controls[1]:value=st.selectbox('Compare catchments by',list(MEASURES),key='delivery_catchmetric')
            assigned=selection.loc[selection[prefix+'_id'].notna()].copy()
            if assigned.empty:st.info('No selected project has this catchment assignment.')
            else:
                summary=summarise(assigned,[prefix+'_id',prefix+'_label'])
                ranking,map_column=st.columns([1,1.2],gap='large')
                with ranking:
                    chart_label('Leading catchments · '+value)
                    bars(summary,prefix+'_label',value,'delivery_catchchart',top=8,colour='#4D8FA8')
                options=summary.sort_values(value,ascending=False)[prefix+'_id'].tolist()
                names=summary.set_index(prefix+'_id')[prefix+'_label'].to_dict()
                focus=st.selectbox('Focus catchment',['All assigned catchments']+options,format_func=lambda v:names.get(v,str(v)),key='delivery_catchfocus')
                focus_frame=assigned if focus=='All assigned catchments' else assigned.loc[assigned[prefix+'_id'].eq(focus)]
                layer={'management':'management_catchments.geojson','operational':'operational_catchments.geojson','river_waterbody':'river_waterbody_catchments.geojson'}[prefix]
                with map_column:map_projects(focus_frame,layer=layer)
                st.caption(f'{len(assigned):,} selected projects assigned; {len(selection)-len(assigned):,} without this assignment. Catchment charts use assigned records only. Labels inherited from the source/display lookup may be descriptive rather than official names.')
                st.download_button('Download catchment comparison',summary.to_csv(index=False),'delivery_by_catchment.csv','text/csv')
        with time:
            panel_title('Delivery through time')
            st.caption('Annual columns show recorded delivery in each year; the cumulative line shows the running total. Gold identifies the partial latest year.')
            value=st.selectbox('Annual delivery measure',list(MEASURES),index=1,key='delivery_annual_metric')
            annual=annual_summary(selection)
            labels=[str(int(year))+(' · YTD' if latest_partial and year==report['latest_year'] else '') for year in annual.Year]
            annual_columns=st.columns([1.3,1],gap='large')
            with annual_columns[0]:
                chart_label('Annual delivery · '+value)
                fig=go.Figure(go.Bar(x=labels,y=annual[value].tolist(),
                    marker_color=['#C49A45' if latest_partial and year==report['latest_year'] else '#4D8FA8' for year in annual.Year],
                    text=[number(v) for v in annual[value]],textposition='outside',textangle=0,cliponaxis=False,
                    hovertemplate='%{x}<br>%{y:,.3g}<extra></extra>'))
                fig=finish_chart(fig,310,value);fig.update_xaxes(type='category',tickangle=0)
                peak=annual[value].max()
                if pd.notna(peak) and peak>0:fig.update_yaxes(range=[0,peak*1.22])
                draw(fig,'delivery_year_chart')
            with annual_columns[1]:
                chart_label('Cumulative recorded delivery · '+value)
                # Preserve unknown measurements: an unknown annual total makes later cumulative totals unknown.
                cumulative=annual[value].cumsum(skipna=False)
                fig=go.Figure(go.Scatter(x=labels,y=[None if pd.isna(v) else float(v) for v in cumulative],
                    mode='lines+markers',line=dict(color='#397A57',width=2.5),marker=dict(size=6),
                    fill='tozeroy',fillcolor='rgba(145,183,155,.18)',connectgaps=False,
                    hovertemplate='%{x}<br>Cumulative: %{y:,.3g}<extra></extra>'))
                fig=finish_chart(fig,310,value);fig.update_xaxes(type='category');draw(fig,'delivery_cumulative')
            with st.expander('Look more closely at one planting type',expanded=False):
                options=sorted(types.loc[types[ID].isin(selection[ID]),'planting_type'].unique().tolist())
                if not show_unknown:options=[x for x in options if x!='Not recorded']
                if options:
                    selected_type=st.selectbox('Planting type',options,index=options.index('Woodland') if 'Woodland' in options else 0,key='delivery_year_type')
                    ids=types.loc[types.planting_type.eq(selected_type),ID]
                    trend=annual_summary(selection.loc[selection[ID].isin(ids)])
                    if trend.empty:st.info('No dated projects are available for this planting type.')
                    else:
                        sequence=trend.set_index('Year').reindex(range(int(trend.Year.min()),int(trend.Year.max())+1))
                        fig=go.Figure(go.Scatter(x=sequence.index.tolist(),y=[None if pd.isna(v) else int(v) for v in sequence.Projects],
                            mode='lines+markers',connectgaps=False,line=dict(color=TYPE_COLOURS.get(selected_type,'#397A57'),width=2.5),
                            marker=dict(size=6),hovertemplate='%{x}: %{y} projects<extra></extra>'))
                        fig=finish_chart(fig,260,'Projects');fig.update_xaxes(dtick=1);draw(fig,'delivery_single_type_trend')
                    st.caption('Projects listing this planting type. Unrecorded years remain gaps, rather than invented zeros.')
            st.caption(f'{selection["Planting Year"].isna().sum():,} selected projects have no recorded year and are excluded from annual charts. Multi-type projects can appear in more than one planting-type selection; YTD is not a completed annual total.')
            st.download_button('Download annual delivery',annual.to_csv(index=False),'delivery_by_year.csv','text/csv')
        with fund:
            panel_title('From funding to planting')
            links=funding_type_links(selection,types,funding)
            shown=links if show_unknown else links.loc[links.funding_source.ne('Not recorded')&links.planting_type.ne('Not recorded')]
            if shown.empty:st.info('No type/funding links match this selection.')
            else:
                st.write('Follow the ribbons from a funding label on the left to a planting type on the right. A wider ribbon represents more projects listing that combination.')
                focus=st.selectbox('Focus on a funding source',['All funding sources']+sorted(shown.funding_source.unique().tolist()),key='delivery_flow_focus')
                focused=shown if focus=='All funding sources' else shown.loc[shown.funding_source.eq(focus)]
                show_all=st.checkbox('Show every funding label and planting type',False,key='delivery_flow_all')
                st.caption('Overview shows the six largest labels on each side, ranked by link count. Smaller labels are combined into “Other”; no links are removed. Choose a funding source to inspect its planting mix.')
                draw(funding_flow(focused,show_all),'delivery_funding_sankey')
                if focus!='All funding sources':
                    ids=funding.loc[funding.funding_source.eq(focus),ID]
                    st.caption(f'{selection.loc[selection[ID].isin(ids),ID].nunique():,} selected projects list this funding source. A project can link to more than one planting type.')
            insight_lines(['Link widths count projects listing both labels, not grant amounts or funding effectiveness.',
                           'A project with multiple types or funding sources appears in several links. Link totals are not additive unique-project totals.'])
            st.download_button('Download funding/type links',links.to_csv(index=False),'delivery_funding_types.csv','text/csv')
        with social:
            panel_title('Rural and urban delivery')
            st.caption('Project totals show where activity was recorded. Population and boundary-area rates give a different comparison between rural and urban places; neither measures access or participation.')
            rates,context=population_comparison(selection,areas)
            options={'Project totals':'projects','Per 10,000 residents':'Projects per 10,000 residents'}
            if 'Projects per km²' in rates:options['Per km²']='Projects per km²'
            mode=st.radio('Compare rural and urban areas',list(options),horizontal=True,key='delivery_people_measure')
            measure=options[mode]
            valid=rates.loc[rates[measure].notna()]
            fig=go.Figure(go.Bar(x=valid.urban_rural_flag.astype(str).tolist(),y=valid[measure].tolist(),width=.38,
                marker_color=['#397A57' if str(v).lower()=='rural' else '#4D8FA8' for v in valid.urban_rural_flag],
                text=[number(v) for v in valid[measure]],textposition='outside',textangle=0,cliponaxis=False,
                hovertemplate='%{x}<br>%{y:,.3g}<extra></extra>'))
            fig=finish_chart(fig,280,{'projects':'Recorded projects'}.get(measure,measure))
            ceiling=valid[measure].max()
            if pd.notna(ceiling) and ceiling>0:fig.update_yaxes(range=[0,ceiling*1.25])
            draw(fig,'delivery_rural_urban')
            if 'Projects per km²' in rates:
                st.caption('Boundary area comes from original LSOA polygons projected to EPSG:27700. It is not available planting land or existing woodland area.')
            else:st.info('Area-normalised results require the original LSOA boundaries. No area value has been invented.')
            with st.expander('Explore individual local areas',expanded=False):
                lsoa=st.selectbox('Compare local areas by',['Selected projects','Projects per 10,000 residents']+(['Projects per km²'] if context.land_area_km2.notna().all() else []),key='delivery_lsoa_metric')
                context['Projects per 10,000 residents']=10000*context['Selected projects']/context.population_2024
                if context.land_area_km2.notna().all():context['Projects per km²']=context['Selected projects']/context.land_area_km2
                names_path=ROOT/'data/processed/app/lsoa_display_names.csv'
                context['Area label']=context.LSOA21NM
                if names_path.is_file():
                    names=pd.read_csv(names_path)
                    if {'lsoa_code','display_name'}.issubset(names.columns):context['Area label']=context.LSOA21CD.map(names.set_index('lsoa_code').display_name).fillna(context.LSOA21NM)
                bars(context,'Area label',lsoa,'delivery_lsoa_comparison',top=8)
                st.caption('Eight leading local areas for this measure. Full area names remain available on hover; downloads include all Cornwall LSOAs.')
            assigned=int(context['Selected projects'].sum())
            insight_lines([f'{assigned:,} selected projects assigned to Cornwall LSOAs; {len(selection)-assigned:,} outside this comparison.',
                           'Denominators retain every Cornwall LSOA, including areas with zero selected projects. Population is the fixed 2024 estimate.',
                           'Rates describe recorded projects across the selected period, not annual participation, public access or individual benefit.'])
            st.download_button('Download rural/urban comparisons',rates.to_csv(index=False),'delivery_population_area_rates.csv','text/csv')
            st.download_button('Download local-area comparisons',context.to_csv(index=False),'delivery_lsoa_rates.csv','text/csv')
        with st.expander('Coverage, missing measurements and downloads'):
            available=[int(selection[field].notna().sum()) for field in ['Number of Trees','Gross Area (Ha)','Hedgerow Planted (m)']]
            fig=go.Figure(go.Bar(x=['Trees','Project area','Hedgerow'],y=[100*v/n for v in available],marker_color=['#397A57','#4D8FA8','#C49A45'],text=[f'{v:,}/{n:,} records' for v in available],textposition='auto'))
            fig=finish_chart(fig,220,'Measurement coverage (%)');fig.update_yaxes(range=[0,105]);draw(fig,'delivery_coverage')
            st.caption('Missing numeric values remain missing. Recorded zeros remain zero. All-missing groups show no numeric total rather than a made-up zero. Map filters describe point locations, not measured planting footprints.')
            st.download_button('Download filtered project records',selection.to_csv(index=False),'delivery_selected_projects.csv','text/csv')
