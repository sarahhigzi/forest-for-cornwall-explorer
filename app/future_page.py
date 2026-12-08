# This file contains the page for exploring possible future planting
# delivery. It presents the assumptions and figures so someone can
# see what different choices might mean.

from pathlib import Path
from html import escape
import json
import hashlib
import colorsys
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from future_analysis import (MEASURES, FEATURES, AREA_FEATURES, independent_scenario,
                             spatial_clusters, similar_clusters, grouping_quality)
from ui import heading, note, card, chart_style

ROOT = Path(__file__).resolve().parents[1]
COLOURS = ['#397A57','#4D8FA8','#C49A45','#80618b','#b36f60','#477477','#8d9958','#a27892','#567599','#9d814e']


def read_output(relative):
    path = ROOT / 'outputs' / relative
    if not path.is_file():
        raise ValueError(f'Missing checked output: outputs/{relative}')
    return pd.read_csv(path, low_memory=False)


def checkboxes(options, prefix, defaults):
    selected = []
    columns = st.columns(3)
    for i, label in enumerate(options):
        with columns[i % 3]:
            if st.checkbox(label, value=label in defaults, key=f'{prefix}_{label}'):
                selected.append(label)
    return selected


def table(frame, maximum=20):
    """HTML avoids the Arrow conversion used by Streamlit dataframes."""
    columns = list(frame.columns)
    body = []
    for row in frame.head(maximum).itertuples(index=False, name=None):
        values = []
        for value in row:
            if pd.isna(value):
                text = 'Not available'
            elif isinstance(value,(float,np.floating)):
                text = f'{value:,.2f}'
            else:
                text = str(value)
            values.append('<td>'+escape(text)+'</td>')
        body.append('<tr>'+''.join(values)+'</tr>')
    st.markdown('<div style="overflow:auto"><table style="width:100%;font-size:14px"><thead><tr>' +
                ''.join('<th>'+escape(str(c))+'</th>' for c in columns)+'</tr></thead><tbody>'+''.join(body)+
                '</tbody></table></div>', unsafe_allow_html=True)
    if len(frame) > maximum:
        st.caption(f'Showing {maximum} of {len(frame):,} rows. Download includes every row.')




def provenance(relatives):
    import importlib.metadata
    return {'inputs': {relative: hashlib.sha256((ROOT/'outputs'/relative).read_bytes()).hexdigest() for relative in relatives},
            'versions': {package:importlib.metadata.version(package) for package in ['pandas','numpy','scikit-learn']}}


def downloads(result,settings,prefix):
    st.download_button('Download results (CSV)',result.to_csv(index=False),prefix+'.csv','text/csv',key=prefix+'_csv')
    st.download_button('Download assumptions (JSON)',json.dumps(settings,indent=2),prefix+'_settings.json','application/json',key=prefix+'_json')
    if st.button('Save this run in the project outputs folder',key=prefix+'_save'):
        folder = ROOT / 'outputs' / ('scenarios' if prefix=='planting_scenario' else 'clustering')
        folder.mkdir(parents=True,exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        base = folder / (prefix+'_'+stamp)
        result.to_csv(str(base)+'.csv',index=False)
        Path(str(base)+'_settings.json').write_text(json.dumps(settings,indent=2),encoding='utf-8')
        st.success('Saved: '+str(base.relative_to(ROOT))+'.csv and its settings JSON.')


def map_groups(result,area_mode=False):
    import folium
    from streamlit_folium import st_folium
    from pyproj import Transformer
    names=natural_groups(result.cluster.unique())
    labels=group_labels(result,area_mode)
    palette=rich_palette(names)
    selected=st.selectbox('Focus on a group',['All groups']+names,
        format_func=lambda name:'All groups' if name=='All groups' else labels[name],
        key='refined_map_focus_'+str(area_mode))
    show_noise=st.checkbox('Show projects outside a density cluster',True,key='refined_show_noise') if 'Unclustered' in names else True
    frame=result.copy()
    if selected!='All groups':frame=frame.loc[frame.cluster.eq(selected)].copy()
    if not show_noise:frame=frame.loc[frame.cluster.ne('Unclustered')].copy()
    xy=frame[['Eastings','Northings']].apply(pd.to_numeric,errors='coerce')
    valid=np.isfinite(xy).all(axis=1)
    frame=frame.loc[valid].copy();xy=xy.loc[valid]
    if frame.empty:
        st.info('No mappable records in this display selection. The full analysis is unchanged.');return
    lon,lat=Transformer.from_crs(27700,4326,always_xy=True).transform(xy.Eastings.to_numpy(),xy.Northings.to_numpy())
    centre={'lat':float((min(lat)+max(lat))/2),'lng':float((min(lon)+max(lon))/2)}
    span=max(float(max(lon)-min(lon)),1.5*float(max(lat)-min(lat)),0.01)
    zoom=8 if selected=='All groups' else min(12,max(8,int(np.log2(360/(span*1.7)))))
    m=folium.Map(location=[centre['lat'],centre['lng']],zoom_start=zoom,tiles='OpenStreetMap',zoom_control='topright',prefer_canvas=True)
    identifier='LSOA21NM' if area_mode else 'Planting Number'
    for (_,row),longitude,latitude in zip(frame.iterrows(),lon,lat):
        noise=row.cluster=='Unclustered'
        folium.CircleMarker([latitude,longitude],radius=2.5 if noise else 4.5,color='white',weight=0.4,
            fill=True,fill_color=palette[row.cluster],fill_opacity=0.45 if noise else 0.88,
            tooltip=escape(str(row.get(identifier,'')))+' · '+escape(labels[row.cluster])).add_to(m)
    fingerprint=hashlib.sha256((str(selected)+str(show_noise)+str(frame.index.tolist())+str(frame.cluster.tolist())).encode()).hexdigest()[:12]
    st_folium(m,height=500,use_container_width=True,returned_objects=[],center=centre,zoom=zoom,
        key='refined_cluster_map_'+fingerprint)
    visible=frame.groupby('cluster').size().sort_values(ascending=False)
    key_names=visible.index.tolist()[:6]
    st.markdown('<div class="compact-map-key">'+''.join(
        f'<div><i style="background:{palette[name]}"></i>{escape(labels[name])}</div>' for name in key_names)+'</div>',unsafe_allow_html=True)
    if len(visible)>6:st.caption('Key shows the six largest visible groups. Use Focus on a group to inspect any other group.')
    if selected=='All groups':st.caption('The map opens over Cornwall. Zoom or select a group for a closer view. Display selections do not change the analysis.')
    st.caption('C1, C2 and similar codes are group identifiers, not rankings. They can change when the filters or clustering settings change.')
    if area_mode:st.caption('Area markers use mean recorded project coordinates, not area centroids. Areas without project coordinates remain in the analysis and downloads.')






STYLE = """<style>
:is(.st-key-scenario_design,.st-key-cluster_design){color:#26332D}
:is(.st-key-scenario_design,.st-key-cluster_design) .section-title{font-family:Georgia,"Times New Roman",serif!important;font-size:clamp(30px,3.1vw,44px)!important;letter-spacing:-.7px;line-height:1.12;margin-bottom:14px}
:is(.st-key-scenario_design,.st-key-cluster_design) .section-description{max-width:780px;line-height:1.7;color:#65796c;margin-bottom:20px}
.future-section{display:flex;align-items:flex-start;gap:13px;margin:18px 0 18px}
.future-section-number{color:#a57e40;font:600 13px Arial,sans-serif;letter-spacing:1px;padding-top:6px}
.future-section h3{font:700 23px/1.25 Georgia,"Times New Roman",serif!important;color:#16382C;margin:0 0 5px}
.future-section p{font:14px/1.5 Arial,sans-serif;color:#687d6f;margin:0}
:is(.st-key-future_measure_panel,.st-key-future_baseline_panel){background:#fffdf8;border-radius:12px;padding:8px 20px 16px;margin:12px 0 18px}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stCheckbox"]{background:#fffdf8;border:1px solid #d6dfd2;border-radius:8px;padding:12px 14px;min-height:50px}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stCheckbox"]:has(input:checked){background:#edf3ec;border-color:#91B79B}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stCheckbox"] p{font-size:14px;font-weight:600;color:#244d3c}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stExpander"]{background:transparent;border-color:#d6dfd2;border-radius:9px}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stTabs"] [role="tablist"]{gap:7px;border-bottom:1px solid #d9e1d4;padding-top:8px}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stTabs"] button[role="tab"]{background:#e9eee4;border-radius:8px 8px 0 0;padding:10px 20px;height:auto;min-height:44px;color:#496250}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stTabs"] button[aria-selected="true"]{background:#16382C;color:#fffdf8}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stRadio"] [role="radiogroup"]{gap:16px;padding:12px 0}
:is(.st-key-scenario_design,.st-key-cluster_design) table{border-collapse:collapse}
:is(.st-key-scenario_design,.st-key-cluster_design) th{text-align:left;border-bottom:2px solid #b9cbb9;padding:12px 10px;background:#eaf0e5;color:#315140;font-weight:600}
:is(.st-key-scenario_design,.st-key-cluster_design) td{border-bottom:1px solid #dce4d7;padding:11px 10px}
.future-result-row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px;margin:18px 0 12px}
.future-result{padding:20px 22px;background:#fffdf8;border:1px solid #d3dfce;border-radius:11px;box-shadow:0 3px 12px #16382c06}
.future-result strong{font:700 clamp(24px,2.4vw,33px)/1.2 Georgia,"Times New Roman",serif;color:#16382C;display:block;margin-bottom:7px}
.future-result span{font:600 13px/1.4 Arial,sans-serif;color:#506957;display:block}
.future-result small{font:12px/1.4 Arial,sans-serif;color:#7b8a7c;display:block;margin-top:4px}
@media(max-width:750px){.future-result-row{grid-template-columns:1fr}.future-result{padding:16px 18px}}
</style>"""


def section_title(number,title,description):
    st.markdown(f'<div class="future-section"><span class="future-section-number">{escape(number)}</span><div><h3>{escape(title)}</h3><p>{escape(description)}</p></div></div>',unsafe_allow_html=True)







# A compact dashboard layout, scoped to these two pages.
DASHBOARD_STYLE = """<style>
:is(.st-key-scenario_design,.st-key-cluster_design) .section-title{font-size:clamp(30px,3vw,42px)!important;margin-bottom:8px}
:is(.st-key-scenario_design,.st-key-cluster_design) .section-description{margin-bottom:16px}
:is(.st-key-dash_scenario_controls,.st-key-dash_cluster_controls){background:#eaf0e5;padding:18px 18px 22px;border:1px solid #d1ddcd;border-radius:12px}
.dash-label{color:#9c7539;font:700 11px/1.4 Arial,sans-serif;letter-spacing:1.5px;text-transform:uppercase;margin:0 0 9px}
.dash-title{font:700 22px/1.2 Georgia,"Times New Roman",serif;color:#16382C;margin:0 0 10px}
.dash-subtitle{font:13px/1.5 Arial,sans-serif;color:#6d7e70;margin:0 0 16px}
.dash-kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:13px;margin:0 0 22px}
.dash-kpi{border:1px solid #d4dfcf;background:#fffdf8;border-radius:11px;padding:18px 20px;box-shadow:0 3px 10px #16382c06;min-height:112px}
.dash-kpi small{display:block;color:#6f806f;font:12px/1.4 Arial,sans-serif;margin-bottom:8px}
.dash-kpi strong{font:700 clamp(23px,2.3vw,32px)/1.2 Georgia,"Times New Roman",serif;color:#16382C;display:block}
.dash-kpi span{display:block;color:#54705b;font:12px/1.4 Arial,sans-serif;margin-top:8px}
.dash-insight{border-left:3px solid #91B79B;background:#eaf0e5;border-radius:0 7px 7px 0;padding:12px 15px;margin:10px 0 18px;color:#3c5b46;font:13px/1.65 Arial,sans-serif}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stVerticalBlockBorderWrapper"]>div{border-color:#d5dfd0}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stPlotlyChart"]{border-radius:9px;overflow:hidden}
:is(.st-key-dash_scenario_controls,.st-key-dash_cluster_controls) [data-testid="stCheckbox"]{min-height:0;margin:0;padding:7px 9px;background:#f8f9f3}
:is(.st-key-dash_scenario_controls,.st-key-dash_cluster_controls) [data-testid="stWidgetLabel"] p{font-size:12px!important}
:is(.st-key-scenario_design,.st-key-cluster_design) [data-testid="stCaptionContainer"] p{font-size:12px;line-height:1.55}
@media(max-width:800px){.dash-kpis{grid-template-columns:1fr}.dash-kpi{min-height:0}}
</style>"""


def panel_title(title, subtitle=''):
    st.markdown(f'<div class="dash-title">{escape(title)}</div>'+
                (f'<div class="dash-subtitle">{escape(subtitle)}</div>' if subtitle else ''),unsafe_allow_html=True)


def kpis(items):
    st.markdown('<div class="dash-kpis">'+''.join(
        f'<div class="dash-kpi"><small>{escape(label)}</small><strong>{escape(value)}</strong><span>{escape(detail)}</span></div>'
        for label,value,detail in items)+'</div>',unsafe_allow_html=True)


def insight(text):
    st.markdown('<div class="dash-insight">'+escape(text)+'</div>',unsafe_allow_html=True)


def format_amount(value, name):
    if name == 'Trees': return f'{value:,.0f} trees'
    if name == 'Hedgerows': return f'{value/1000:,.1f} km'
    return f'{value:,.1f} ha'


def display_scale(name):
    return (1000,'km') if name=='Hedgerows' else (1,'trees') if name=='Trees' else (1,'ha')


def finish_chart(fig,height=300,y_title=None):
    fig.update_layout(height=height,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        title={'text':''},font={'family':'Arial, sans-serif','size':12,'color':'#4f6557'},
        margin={'l':12,'r':16,'t':28,'b':35},hovermode='closest',
        legend={'orientation':'h','yanchor':'bottom','y':1.02,'x':0,'font':{'size':11}})
    fig.update_xaxes(showgrid=False,zeroline=False)
    fig.update_yaxes(gridcolor='#e0e6dc',zeroline=False,title_text=y_title)
    return fig


def draw(fig,key):
    st.plotly_chart(fig,width='stretch',key=key,config={'displaylogo':False})


def scenarios_dashboard():
    annual = read_output('progress_analysis/by_year_cumulative.csv')
    annual['Planting Year'] = pd.to_numeric(annual['Planting Year'],errors='raise').astype(int)
    years = sorted(annual['Planting Year'].unique().tolist())
    if len(years)<2: raise ValueError('At least two dated years are required.')
    heading('Delivery scenarios','Explore the future of planting',
            'Build a scenario from recorded delivery, compare assumptions and see how the story changes over time.')
    controls,main = st.columns([1,3.15],gap='large')
    with controls:
        with st.container(key='dash_scenario_controls'):
            st.markdown('<div class="dash-label">Scenario studio</div>',unsafe_allow_html=True)
            panel_title('Your assumptions')
            st.caption('Choose the measures to include.')
            selected = [name for name in MEASURES if st.checkbox(name,True,key='rich_measure_'+name)]
            st.divider()
            incomplete=st.checkbox(f'{years[-1]} is an incomplete reporting year',True,key='refined_incomplete')
            eligible=years[:-1] if incomplete else years
            if not eligible:raise ValueError('No complete year is available for a baseline.')
            start = st.selectbox('Baseline starts',eligible,index=max(0,len(eligible)-3),key='refined_start')
            end = st.selectbox('Baseline ends',eligible,index=len(eligible)-1,key='refined_end')
            baseline_method=st.selectbox('Baseline calculation',['Mean annual delivery','Median annual delivery'],key='refined_method')
            delay=st.slider('Delay before scenario delivery starts (years)',0,5,0,key='refined_delay')
            horizon = st.slider('Future years',1,20,9,key='rich_horizon')
            st.caption(f'Scenario window: {years[-1]+1} onward. '+(f'{years[-1]} stays visible as year-to-date evidence and is excluded from the baseline.' if incomplete else 'You have marked the latest recorded year as complete.'))
            if delay:st.caption(f'Planned delivery is zero during the first {delay} scenario years. These are scenario assumptions, not changes to source data.')
            st.divider()
            constant = st.checkbox('Use the baseline rate without annual growth',True,key='rich_constant')
            assumptions = {}
            for name in selected:
                if constant:
                    assumptions[name]={'multiplier':1.0,'growth_pct':0.0}
                else:
                    with st.expander(name+' settings',expanded=True):
                        multiplier=st.number_input('First-year delivery × baseline',0.0,5.0,1.0,0.1,key='rich_mult_'+name)
                        growth=st.number_input('Annual change from year two (%)',-100.0,100.0,0.0,5.0,key='rich_growth_'+name)
                        assumptions[name]={'multiplier':multiplier,'growth_pct':growth}
            capacity=st.checkbox('Set annual delivery limits',False,key='refined_capacity')
            caps={}
            if capacity:
                for name in selected:
                    unit='trees/year' if name=='Trees' else 'ha/year' if name=='Project area' else 'km/year'
                    default=500000.0 if name=='Trees' else 500.0 if name=='Project area' else 20.0
                    cap=st.number_input(name+' limit ('+unit+')',min_value=0.0,value=default,step=10000.0 if name=='Trees' else 1.0,key='refined_cap_'+name)
                    caps[name]=cap*(1000 if name=='Hedgerows' else 1)
                st.caption('Limits are user assumptions. No land, budget or staff capacity is inferred from the dataset.')
            st.divider()
            comparison = st.checkbox('Compare lower and higher delivery',True,key='rich_compare')
            spread = st.slider('Starting-rate comparison (±%)',0,80,20,5,key='rich_spread') if comparison else 0
            st.caption('This comparison changes the starting rate only. It is not a confidence interval.')
    with main:
        if not selected:
            st.info('Choose at least one delivery measure in the panel.');return
        result=constrained_scenario(annual,start,end,horizon,assumptions,baseline_method,delay,caps)
        reference=constrained_scenario(annual,start,end,horizon,{name:{'multiplier':1,'growth_pct':0} for name in selected},baseline_method,0,{})
        lower=constrained_scenario(annual,start,end,horizon,{name:{**values,'multiplier':values['multiplier']*(1-spread/100)} for name,values in assumptions.items()},baseline_method,delay,caps)
        upper=constrained_scenario(annual,start,end,horizon,{name:{**values,'multiplier':values['multiplier']*(1+spread/100)} for name,values in assumptions.items()},baseline_method,delay,caps)
        finish_year=int(result.year.max())
        kpis([(name+' · additional by '+str(finish_year),format_amount(result.loc[result.measure.eq(name),'additional_delivery'].iloc[-1],name),
               f'{start}–{end} baseline · {horizon} future years') for name in selected])
        tabs=st.tabs(selected)
        for index,name in enumerate(selected):
            with tabs[index]:
                scale,unit=display_scale(name)
                column,coverage,_=MEASURES[name]
                own=result.loc[result.measure.eq(name)]
                base=reference.loc[reference.measure.eq(name)]
                lo=lower.loc[lower.measure.eq(name)]
                hi=upper.loc[upper.measure.eq(name)]
                historic=annual.sort_values('Planting Year')
                history_y=pd.to_numeric(historic[column],errors='coerce')
                view=st.radio('View',['Cumulative additional delivery','Annual delivery'],horizontal=True,key='rich_view_'+name)
                y='additional_delivery' if view=='Cumulative additional delivery' else 'annual_delivery'
                with st.container(border=True):
                    panel_title('Scenario pathway', 'Compare selected assumptions with a constant historical baseline.')
                    fig=go.Figure()
                    if comparison and spread:
                        fig.add_trace(go.Scatter(x=lo.year.tolist(),y=(lo[y]/scale).tolist(),mode='lines',line={'width':0},showlegend=False,hoverinfo='skip'))
                        fig.add_trace(go.Scatter(x=hi.year.tolist(),y=(hi[y]/scale).tolist(),mode='lines',line={'width':0},fill='tonexty',fillcolor='rgba(145,183,155,0.25)',name=f'±{spread}% starting-rate comparison',hoverinfo='skip'))
                    fig.add_trace(go.Scatter(x=base.year.tolist(),y=(base[y]/scale).tolist(),name='Constant baseline',mode='lines',line={'color':'#9b9f96','dash':'dash','width':2}))
                    fig.add_trace(go.Scatter(x=own.year.tolist(),y=(own[y]/scale).tolist(),name='Your scenario',mode='lines+markers',line={'color':COLOURS[index],'width':3},marker={'size':6}))
                    if y=='annual_delivery':
                        # A missing year breaks the historical line; it is not a recorded zero.
                        historic_complete=historic.set_index('Planting Year').reindex(range(min(years),max(years)+1))
                        values=pd.to_numeric(historic_complete[column],errors='coerce')/scale
                        if incomplete:values.loc[years[-1]]=np.nan
                        fig.add_trace(go.Scatter(x=historic_complete.index.tolist(),y=[None if pd.isna(v) else float(v) for v in values],name='Recorded full-year delivery',mode='lines+markers',line={'color':'#C49A45','width':2},connectgaps=False))
                        if incomplete:
                            ytd=float(pd.to_numeric(historic.loc[historic['Planting Year'].eq(years[-1]),column],errors='coerce').iloc[0])/scale
                            fig.add_trace(go.Scatter(x=[years[-1]],y=[ytd],name=f'{years[-1]} year-to-date',mode='markers',marker={'color':'#C49A45','size':10,'symbol':'diamond-open'},hovertemplate='Year-to-date only: %{y:,.1f}<extra></extra>'))
                        fig.add_vline(x=years[-1]+0.5,line_dash='dot',line_color='#a1afa1')
                    fig=finish_chart(fig,370,f'{view} ({unit})')
                    fig.update_layout(hovermode='x unified',margin={'l':15,'r':20,'t':65,'b':40})
                    fig.update_xaxes(title_text='Year',dtick=1)
                    fig.update_yaxes(rangemode='tozero')
                    draw(fig,'rich_path_'+name)
                    if comparison: st.caption('Shaded area = selected lower/higher starting-rate assumptions. It is not a statistical prediction range.')
                left,right=st.columns([1.15,1],gap='medium')
                with left:
                    with st.container(border=True):
                        panel_title('The recorded baseline',f'{start}–{end} · latest recorded year {years[-1]}')
                        hist=historic.loc[historic['Planting Year'].between(start,end)]
                        fig=go.Figure(go.Bar(x=hist['Planting Year'].astype(str).tolist(),y=(pd.to_numeric(hist[column],errors='coerce')/scale).tolist(),marker_color='#91B79B',hovertemplate='%{x}: %{y:,.1f}<extra></extra>'))
                        fig.add_hline(y=float(own.baseline_mean.iloc[0])/scale,line_dash='dot',line_color='#397A57')
                        draw(finish_chart(fig,235,f'Recorded {name.lower()} ({unit})'),'rich_history_'+name)
                        st.caption('Dotted line: selected baseline rate. Coverage is available under Evidence below.')
                with right:
                    with st.container(border=True):
                        panel_title('Delivery comparison',f'Cumulative additional delivery by {finish_year}')
                        vals=[float(lo.additional_delivery.iloc[-1])/scale,float(own.additional_delivery.iloc[-1])/scale,float(hi.additional_delivery.iloc[-1])/scale] if comparison else [float(base.additional_delivery.iloc[-1])/scale,float(own.additional_delivery.iloc[-1])/scale]
                        labels=['Lower starting rate','Your scenario','Higher starting rate'] if comparison else ['Constant baseline','Your scenario']
                        colours=['#bdcdb9',COLOURS[index],'#C49A45'] if comparison else ['#a6b5a4',COLOURS[index]]
                        fig=go.Figure(go.Bar(x=vals,y=labels,orientation='h',marker_color=colours,text=[f'{v:,.1f}' for v in vals],textposition='auto'))
                        draw(finish_chart(fig,235, None).update_xaxes(title_text=unit),'rich_comparison_'+name)
                actual=float(own.additional_delivery.iloc[-1]);constant_total=float(base.additional_delivery.iloc[-1])
                delta=(actual/constant_total-1)*100 if constant_total else None
                message=f'Your assumptions give {format_amount(actual,name)} of additional recorded delivery over {horizon} future years.'
                facts=[message]
                if delta is not None:
                    facts.append('This matches the constant-baseline scenario at the displayed precision.' if abs(delta)<0.05 else f'This is {abs(delta):.1f}% '+('above' if delta>0 else 'below')+' the constant-baseline scenario.')
                if assumptions[name]['growth_pct']==0:facts.append('After any planned delay, annual delivery stays flat because the annual-change assumption is 0%.')
                if delay:facts.append(f'Delivery is assumed to start after a {delay}-year delay.')
                if name in caps:facts.append('The scenario applies your annual limit of '+format_amount(caps[name],name)+'.')
                insight_lines(facts)
        evidence,methods,exports=st.tabs(['Evidence','Methods and policy','Save and download'])
        with evidence:
            panel_title('Recorded delivery and measurement coverage','Visual evidence for the selected baseline; no missing measurements are changed to zero.')
            evidence_tabs=st.tabs(selected)
            for index,name in enumerate(selected):
                with evidence_tabs[index]:
                    h=annual.loc[annual['Planting Year'].between(start,end)].copy()
                    column,coverage,_=MEASURES[name];scale,unit=display_scale(name)
                    fig=go.Figure(go.Bar(x=h['Planting Year'].astype(str).tolist(),y=(pd.to_numeric(h[column],errors='coerce')/scale).tolist(),marker_color=COLOURS[index],text=[f'{value:,.1f}' for value in pd.to_numeric(h[column],errors='coerce')/scale],textposition='auto'))
                    draw(finish_chart(fig,270,'Recorded delivery ('+unit+')'),'refined_evidence_'+name)
                    percentages=100*pd.to_numeric(h[coverage],errors='coerce')/h.projects.replace(0,np.nan)
                    fig=go.Figure(go.Scatter(x=h['Planting Year'].astype(str).tolist(),y=percentages.tolist(),mode='markers+lines',line={'color':'#91B79B'},marker={'color':'#397A57','size':9},hovertemplate='%{x}: %{y:.1f}% recorded<extra></extra>'))
                    fig=finish_chart(fig,190,'Coverage (%)');fig.update_yaxes(range=[0,105])
                    draw(fig,'refined_coverage_'+name)
                    st.caption('Coverage is the share of dated project records with this measurement recorded. A genuine zero counts as a recorded measurement.')
                    if incomplete:
                        ytd=float(pd.to_numeric(annual.loc[annual['Planting Year'].eq(years[-1]),column],errors='coerce').iloc[0])
                        insight_lines([f'{years[-1]} year-to-date: '+format_amount(ytd,name)+'.', 'This partial-year value is excluded from the baseline and has not been annualised.'])
        with methods:
            equation_cards(baseline_method,delay,bool(caps))
            st.caption('Cumulative delivery includes future years only. Undated records are excluded; missing baseline years are never filled with zero. Excluding a partial calendar year does not verify that reporting in earlier years was complete. The constant-baseline reference has no start delay or delivery cap; the lower/higher comparisons share your chosen delay and cap.')
            st.write('These are conditional delivery scenarios, not fitted forecasts or statistical confidence intervals. They do not infer land availability, funding constraints, survival, species, management or carbon removal. Annual delivery caps are user-specified assumptions.')
            st.write('Forest for Cornwall describes a target of 8,000 hectares of new tree canopy by 2035. Gross project area is a different measure, so this page does not report it as canopy-target attainment.')
            st.markdown('[Cornwall Council programme context](https://www.cornwall.gov.uk/council-news/environment-culture-and-planning/forest-for-cornwall-celebrates-two-million-trees-milestone-and-government-funding-boost/)')
        with exports:
            result=result.assign(scenario='Your scenario')
            export=pd.concat([result,reference.assign(scenario='Constant baseline')]+([lower.assign(scenario='Lower starting rate'),upper.assign(scenario='Higher starting rate')] if comparison else []),ignore_index=True)
            settings={'baseline_start':start,'baseline_end':end,'first_future_year':years[-1]+1,'horizon':horizon,'measure_assumptions':assumptions,
                      'baseline_method':baseline_method,'latest_year_incomplete':incomplete,'delay_years':delay,'annual_caps':caps,'comparison_enabled':comparison,'starting_rate_comparison_pct':spread,'interpretation':'conditional delivery scenarios; no statistical prediction range',
                      'provenance':provenance(['progress_analysis/by_year_cumulative.csv'])}
            export=export.rename(columns={'baseline_mean':'baseline_rate'})
            downloads(export,settings,'planting_scenario')


def rich_palette(names):
    return {name:('#98a398' if name=='Unclustered' else COLOURS[i] if i<len(COLOURS) else '#'+''.join(f'{int(v*255):02x}' for v in colorsys.hsv_to_rgb((i*0.61803398875)%1,0.5,0.66))) for i,name in enumerate(names)}


def group_sizes(result,palette):
    counts=result.groupby('cluster').size().sort_values(ascending=False)
    if len(counts)>8:
        st.caption('Largest eight groups shown; all groups remain available in the focus selector, comparisons and downloads.')
        counts=counts.head(8)
    descriptions=group_labels(result,'LSOA21NM' in result and 'Planting Number' not in result)
    fig=go.Figure(go.Bar(x=counts.values.tolist(),y=[short_group_label(descriptions[name]) for name in counts.index],orientation='h',marker_color=[palette[n] for n in counts.index],text=counts.values.tolist(),textposition='auto'))
    fig=finish_chart(fig,min(480,max(270,45*len(counts))),None)
    fig.update_yaxes(autorange='reversed')
    fig.update_xaxes(title_text='Records')
    return fig


def feature_heatmap(result,fields):
    # Kept the helper name for compatibility; the view now uses original units.
    labels=group_labels(result,'LSOA21NM' in result and 'Planting Number' not in result)
    known={**{v:k for k,v in FEATURES.items()},**{v:k for k,v in AREA_FEATURES.items()}}
    field=st.selectbox('Compare a measurement',fields,format_func=lambda value:known.get(value,value),key='refined_profile_field')
    numeric=pd.to_numeric(result[field],errors='coerce')
    profile=numeric.groupby(result.cluster).median()
    sizes=result.groupby('cluster').size().sort_values(ascending=False)
    limit=st.slider('Groups to display',1,min(25,len(sizes)),min(12,len(sizes)),key='refined_profile_count') if len(sizes)>1 else 1
    chosen=sizes.head(limit).index
    profile=profile.reindex(chosen).dropna().sort_values()
    if profile.empty:
        st.info('No recorded measurements are available for this comparison.');return go.Figure()
    palette=rich_palette(natural_groups(result.cluster.unique()))
    names=[labels[name] for name in profile.index]
    fig=go.Figure(go.Bar(x=profile.values.tolist(),y=names,orientation='h',marker_color=[palette[name] for name in profile.index],
        text=[f'{value:,.1f}' for value in profile.values],textposition='auto',hovertemplate='%{y}<br>Median: %{x:,.2f}<extra></extra>'))
    overall=float(numeric.median())
    fig.add_vline(x=overall,line_dash='dot',line_color='#16382C')
    fig=finish_chart(fig,max(280,min(660,35*len(profile))),None)
    fig.update_xaxes(title_text=known.get(field,field))
    fig.update_layout(margin={'l':10,'r':25,'t':20,'b':45})
    st.caption(f'Dotted reference: median across all analysed records ({overall:,.2f}). Values use original units; higher is not automatically better. Showing the largest groups by record count.')
    return fig




def similarity_plot(result,fields,palette):
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    if len(fields)<2 or len(result)<3:
        st.caption('Select at least two varying characteristics for a two-dimensional similarity view.');return
    x=StandardScaler().fit_transform(result[fields].apply(pd.to_numeric,errors='raise'))
    model=PCA(n_components=2,svd_solver='full');xy=model.fit_transform(x)
    fig=go.Figure()
    for name in natural_groups(result.cluster.unique()):
        mask=result.cluster.eq(name).to_numpy()
        fig.add_trace(go.Scatter(x=xy[mask,0].tolist(),y=xy[mask,1].tolist(),mode='markers',name=name,
            marker={'size':7,'color':palette[name],'opacity':0.75},hovertemplate=name+'<br>PC1: %{x:.2f}<br>PC2: %{y:.2f}<extra></extra>'))
    fig=finish_chart(fig,390,f'PC2 ({100*model.explained_variance_ratio_[1]:.1f}% variance)')
    fig.update_xaxes(title_text=f'PC1 ({100*model.explained_variance_ratio_[0]:.1f}% variance)')
    draw(fig,'rich_pca')
    st.caption('PCA projects the standardised inputs into two dimensions. Distance on this plot describes selected characteristics, not geographic separation. Clustering still uses every selected varying input.')


def neighbour_plot(result,radius,palette):
    # Construct actual geographic proximity links, not decorative force-layout edges.
    xy=result[['Eastings','Northings']].apply(pd.to_numeric,errors='raise').to_numpy()
    d2=((xy[:,None,:]-xy[None,:,:])**2).sum(axis=2)
    a,b=np.where(np.triu((d2<=radius**2)&(d2>0),k=1))
    total=len(a);limit=1500
    if total>limit:
        selection=np.random.default_rng(42).choice(total,limit,replace=False);a=a[selection];b=b[selection]
    edges_x=[];edges_y=[]
    for i,j in zip(a,b):
        edges_x.extend([float(xy[i,0]),float(xy[j,0]),None]);edges_y.extend([float(xy[i,1]),float(xy[j,1]),None])
    fig=go.Figure(go.Scatter(x=edges_x,y=edges_y,mode='lines',line={'color':'rgba(91,124,99,0.17)','width':0.7},hoverinfo='skip',showlegend=False))
    for name in natural_groups(result.cluster.unique()):
        mask=result.cluster.eq(name).to_numpy()
        fig.add_trace(go.Scatter(x=xy[mask,0].tolist(),y=xy[mask,1].tolist(),mode='markers',name=name,marker={'color':palette[name],'size':5},text=result.loc[mask,'Planting Number'].astype(str).tolist(),hovertemplate='%{text}<extra>'+name+'</extra>',showlegend=False))
    fig=finish_chart(fig,440,'Northing (m)');fig.update_xaxes(title_text='Easting (m)');fig.update_yaxes(scaleanchor='x',scaleratio=1)
    draw(fig,'rich_neighbours')
    st.caption(f'{total:,} positive-distance pairs are within {radius:,} m; {min(total,limit):,} links displayed'+(' using a repeatable random subset.' if total>limit else '.')+' These are project proximity links, not habitat corridors or ecological connections. Co-located pairs are omitted from the link drawing, but remain in DBSCAN.')


def clustering_dashboard():
    heading('Spatial patterns','Discover patterns in planting',
            'Choose what defines a group, then explore its geography, size and measured characteristics.')
    controls,main=st.columns([1,3.15],gap='large')
    projects=read_output('waterbody_classification/planting_with_waterbody_classification.csv')
    if projects['Planting Number'].isna().any() or projects['Planting Number'].duplicated().any():raise ValueError('Project identifiers must be unique and non-empty.')
    with controls:
        with st.container(key='dash_cluster_controls'):
            st.markdown('<div class="dash-label">Cluster studio</div>',unsafe_allow_html=True)
            panel_title('Define your groups')
            mode=st.selectbox('Analysis',['Nearby project locations','Similar project characteristics','Similar local areas'],key='rich_cluster_mode')
            area_mode=mode=='Similar local areas'
            settings={'mode':mode}
            if area_mode:
                source=read_output('landscape_communities/landscape_context_by_lsoa.csv')
                if source.LSOA21CD.isna().any() or source.LSOA21CD.duplicated().any():raise ValueError('Expected one row per LSOA.')
                location=projects.assign(Eastings=pd.to_numeric(projects.Eastings,errors='coerce'),Northings=pd.to_numeric(projects.Northings,errors='coerce')).groupby('LSOA21CD')[['Eastings','Northings']].mean()
                source=source.join(location,on='LSOA21CD')
                choices={name:field for name,field in AREA_FEATURES.items() if field in source}
                defaults=['Population (2024)','Overall deprivation decile']
                st.caption('One record per LSOA, including areas without projects. These checked area profiles cover all recorded years.')
            else:
                dates=pd.to_numeric(projects['Planting Year'],errors='coerce')
                years=sorted(dates.dropna().astype(int).unique().tolist())
                chosen=st.multiselect('Planting years',years,default=years,key='rich_cluster_years')
                undated=st.checkbox('Include undated projects',True,key='rich_cluster_undated')
                source=projects.loc[dates.isin(chosen)|(dates.isna()&undated)].copy()
                settings.update(selected_years=chosen,include_undated=undated)
                for label,file,field in [('Planting types','project_type_links.csv','planting_type'),('Funding sources','project_funding_links.csv','funding_source')]:
                    links=read_output('progress_analysis/'+file)
                    chosen_categories=st.multiselect(label,sorted(links[field].dropna().unique().tolist()),key='rich_filter_'+field)
                    settings[field]=chosen_categories
                    if chosen_categories:source=source.loc[source['Planting Number'].isin(links.loc[links[field].isin(chosen_categories),'Planting Number'])].copy()
                choices={name:field for name,field in FEATURES.items() if field in source}
                defaults=['Distance to woodland (m)','Distance to priority habitat (m)']
                st.caption('Empty type/funding filters include all categories. Several selected categories use any-match; projects are counted once.')
            if source.empty:st.info('No records match these filters.');return
            st.divider()
            if mode=='Nearby project locations':
                radius=st.slider('Neighbourhood distance (m)',100,10000,2000,100,key='rich_radius')
                minimum=st.slider('Minimum projects including itself',2,30,5,key='rich_minimum')
                result,excluded=spatial_clusters(source,radius,minimum)
                fields=['Number of Trees','Gross Area (Ha)','Hedgerow Planted (m)']
                settings.update(method='DBSCAN',radius_m=radius,minimum_neighbours_including_self=minimum,crs='EPSG:27700')
                st.caption('Clusters can span more than the selected distance through chains of neighbours. This is not a hotspot significance test.')
            else:
                st.caption('Tick the variables to compare.')
                selected=[name for name in choices if st.checkbox(name,name in defaults,key=('rich_area_' if area_mode else 'rich_project_')+name)]
                if not selected:st.info('Select at least one variable.');return
                k=st.slider('Number of groups',2,10,4,key='rich_k_'+str(area_mode))
                selected_fields=[choices[name] for name in selected]
                result,excluded,fields=similar_clusters(source,selected_fields,k)
                result.attrs['clustering_features']=fields
                settings.update(method='KMeans',selected_variables=selected_fields,used_variables=fields,k=k,random_state=42,n_init=20,scaling='mean zero, unit variance')
                st.caption('Complete records are standardised. Constants are omitted; missing measurements are not changed to zero. Deciles are treated approximately as numeric.')
                if sum('deprivation' in name.lower() for name in selected)>1:st.caption('Overall deprivation and its domains overlap; selecting several can give deprivation more influence.')
                if area_mode and any('Median project' in name for name in selected):st.caption('Project-distance summaries describe existing projects, not all residents. Areas without measurements are excluded.')
    with main:
        count_groups=result.loc[result.cluster.ne('Unclustered'),'cluster'].nunique()
        unclustered=int(result.cluster.eq('Unclustered').sum())
        kpis([('Groups identified',f'{count_groups:,}','Labels describe groups, not rankings'),
              ('Areas analysed' if area_mode else 'Projects analysed',f'{len(result):,}',f'{excluded:,} excluded from {len(source):,} selected records'),
              ('Unclustered projects' if mode=='Nearby project locations' else 'Selected variables',f'{unclustered:,}' if mode=='Nearby project locations' else str(len(fields)),
               'Retained as grey points' if mode=='Nearby project locations' else 'Standardised before grouping')])
        if mode!='Nearby project locations':
            with st.expander('What do these groups mean?',expanded=True):
                labels=group_labels(result,area_mode)
                st.write('Records are grouped by similar values of your selected characteristics. Same-colour points can be far apart. G1, G2 and similar codes are identifiers, not rankings. The values below are group medians.')
                for name in natural_groups(result.cluster.unique()):
                    records=result.loc[result.cluster.eq(name)]
                    insight_lines([labels[name],f'{len(records):,} '+('areas' if area_mode else 'projects')+' in this group.'])
                st.caption('All selected varying characteristics determine the groups, even when only two fit in a short map label.')
        result['group_description']=result.cluster.map(group_labels(result,area_mode))
        names=natural_groups(result.cluster.unique());palette=rich_palette(names)
        overview,relationships,profiles=st.tabs(['Geography and group sizes','Proximity links' if mode=='Nearby project locations' else 'Similarity view','Feature profiles'])
        with overview:
            a,b=st.columns([1.8,1],gap='medium')
            with a:
                with st.container(border=True):
                    panel_title('Where the groups appear','Place labels describe the most common operational catchment among the projects.' if mode=='Nearby project locations' else 'Labels show group medians for the first two selected characteristics. They describe typical records, not every project.')
                    map_groups(result,area_mode)
            with b:
                with st.container(border=True):
                    panel_title('Group sizes','Number of records in each group')
                    draw(group_sizes(result,palette),'rich_group_sizes')
                    clustered=len(result)-unclustered
                    if mode=='Nearby project locations':
                        fig=go.Figure(go.Pie(labels=['Clustered','Unclustered'],values=[clustered,unclustered],hole=0.76,
                            marker={'colors':['#397A57','#cbd4c5']},textinfo='none',sort=False))
                        fig=finish_chart(fig,215);fig.add_annotation(text=f'{100*clustered/len(result):.1f}%<br><span style="font-size:11px">clustered</span>',showarrow=False,font={'family':'Georgia','size':24,'color':'#16382C'})
                        draw(fig,'rich_cluster_share')
                    else:
                        quality=grouping_quality(result,fields)
                        if quality is not None:insight(f'Silhouette separation: {quality:.3f}. This diagnoses separation in the selected feature space; it does not establish policy importance.')
        if mode=='Nearby project locations':
            with st.expander('Why are some projects outside a cluster?'):
                st.write('A grey point does not meet the selected local density rule. It is not an invalid or unsuccessful planting project. Increasing the neighbourhood distance or reducing the minimum projects can group more points, but can also merge distinct concentrations.')
                density_sensitivity(source,radius,minimum)
        with relationships:
            with st.container(border=True):
                if mode=='Nearby project locations':
                    panel_title('Projects linked by distance','An actual project-location network, using the chosen neighbourhood distance.')
                    neighbour_plot(result,radius,palette)
                else:
                    panel_title('Similarity between records','A two-dimensional view of the inputs used to form the groups.')
                    similarity_plot(result,fields,palette)
        numeric=result[fields].apply(pd.to_numeric,errors='coerce')
        summary=numeric.groupby(result.cluster).median().join(result.groupby('cluster').size().rename('Records')).reset_index()
        with profiles:
            with st.container(border=True):
                panel_title('Compare group profiles','Choose a measurement and compare group medians in familiar units.')
                draw(feature_heatmap(result,fields),'rich_profiles_heatmap')
                st.caption('These measurements describe each group. For DBSCAN, location alone determines membership; these measurements are not clustering inputs.')
            st.download_button('Download group medians (CSV)',summary.to_csv(index=False),'cluster_medians.csv','text/csv',key='refined_group_medians')
        if mode=='Nearby project locations':
            duplicates=int(source.duplicated(['Eastings','Northings'],keep=False).sum())
            insight(f'{len(result):,} project records were grouped by proximity. {duplicates:,} selected records share exact coordinates with another record; they remain separate projects and can influence density. Clusters do not measure habitat connectivity or explain planting decisions.')
        else:
            insight('Change the selected variables and number of groups to examine sensitivity. Outliers and correlated variables affect K-means. Area context does not describe individual participants; project-level grouping gives repeated area attributes project-level weight.')
        with st.expander('Save results and methods'):
            settings.update(input_records=len(source),analysed_records=len(result),excluded_records=excluded,
                provenance=provenance(['waterbody_classification/planting_with_waterbody_classification.csv']+
                (['landscape_communities/landscape_context_by_lsoa.csv'] if area_mode else ['progress_analysis/project_type_links.csv','progress_analysis/project_funding_links.csv'])))
            downloads(result,settings,'area_clusters' if area_mode else 'project_clusters')
            st.download_button('Download group profiles',summary.to_csv(index=False),'cluster_profiles.csv','text/csv',key='rich_profiles_download')
            st.markdown('[Clustering methods reference](https://scikit-learn.org/stable/modules/clustering.html)')
            st.caption('The network displays at most 1,500 repeatably sampled links and does not alter DBSCAN. PCA is only a visual projection; all selected varying variables determine K-means.')


def projections(all_projects=None,mapped=None):
    st.markdown(STYLE+DASHBOARD_STYLE+REFINEMENT_STYLE,unsafe_allow_html=True)
    with st.container(key='scenario_design'):
        try:scenarios_dashboard()
        except (ValueError,KeyError) as error:st.warning(str(error))


def clustering(all_projects=None,mapped=None):
    st.markdown(STYLE+DASHBOARD_STYLE+REFINEMENT_STYLE,unsafe_allow_html=True)
    with st.container(key='cluster_design'):
        try:clustering_dashboard()
        except (ValueError,KeyError) as error:st.warning(str(error))

REFINEMENT_STYLE = """<style>
.dash-insight p{display:block;margin:0 0 9px!important;line-height:1.65}
.dash-insight p:last-child{margin-bottom:0!important}
.compact-map-key{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:14px 0;color:#45624e;font:12px/1.5 Arial,sans-serif}
.compact-map-key>div{display:flex;align-items:center;gap:7px}
.compact-map-key i{display:inline-block;width:9px;height:9px;border-radius:50%;flex:0 0 auto}
.equation-card{background:#fffdf8;border:1px solid #d6e0d0;border-radius:10px;padding:16px 20px;margin:0 0 12px}
.equation-card strong{font:700 17px/1.4 Georgia,"Times New Roman",serif;color:#16382C;display:block;margin-bottom:8px}
.equation-card .formula{font:17px/1.65 Georgia,"Times New Roman",serif;color:#365b44;display:block}
.equation-card small{font:12px/1.6 Arial,sans-serif;color:#70816e;display:block;margin-top:7px}
</style>"""


def insight_lines(lines):
    st.markdown('<div class="dash-insight">'+''.join('<p>'+escape(line)+'</p>' for line in lines)+'</div>',unsafe_allow_html=True)


def equation_cards(method,delay,limited):
    rows=[
        ('Baseline','B = '+('median' if method.startswith('Median') else 'mean')+' of selected complete-year delivery totals','Each measure has its own baseline and units.'),
        ('First delivery year','D₁ = B × M','M is your starting multiplier. With a delay, this is the first active year rather than the first year of the scenario window.'),
        ('Later delivery years','Dₜ = B × M × (1 + g / 100)ᵗ⁻¹','g is the chosen annual percentage change; t counts active delivery years.'),
        ('Cumulative additional delivery','Cₜ = D₁ + D₂ + … + Dₜ','Only future delivery is summed; historical totals are not added.')]
    if delay:rows.append(('Planned delay',f'Delivery = 0 during the first {delay} scenario years','The active-year clock starts when the delay ends.'))
    if limited:rows.append(('Annual delivery limit','Dₜ = minimum(calculated delivery, your annual limit)','Applied separately to each measure.'))
    st.markdown(''.join('<div class="equation-card"><strong>'+escape(title)+'</strong><span class="formula">'+escape(formula)+'</span><small>'+escape(description)+'</small></div>' for title,formula,description in rows),unsafe_allow_html=True)


def constrained_scenario(annual,start,end,horizon,assumptions,method='Mean annual delivery',delay=0,caps=None):
    """Validate with the checked core, then apply explicitly chosen rate assumptions."""
    if delay<0 or int(delay)!=delay:raise ValueError('The delay must be a whole number of years, zero or greater.')
    if method not in ['Mean annual delivery','Median annual delivery']:raise ValueError('Choose mean or median baseline delivery.')
    caps=caps or {}
    result=independent_scenario(annual,start,end,horizon,assumptions)
    baseline=annual.loc[annual['Planting Year'].between(start,end)]
    for name in assumptions:
        column=MEASURES[name][0]
        values=pd.to_numeric(baseline[column],errors='raise')
        rate=float(values.median() if method.startswith('Median') else values.mean())
        positions=result.index[result.measure.eq(name)]
        active=np.arange(1,len(positions)+1)-int(delay)
        settings=assumptions[name]
        delivery=rate*settings['multiplier']*np.power(1+settings['growth_pct']/100,np.maximum(active-1,0))
        delivery=np.where(active>0,delivery,0.0)
        if name in caps:
            cap=float(caps[name])
            if not np.isfinite(cap) or cap<0:raise ValueError('Annual delivery limits must be finite and non-negative.')
            delivery=np.minimum(delivery,cap)
        result.loc[positions,'baseline_mean']=rate
        result.loc[positions,'annual_delivery']=delivery
        result.loc[positions,'additional_delivery']=np.cumsum(delivery)
    result['baseline_method']=method
    result['delay_years']=int(delay)
    return result


def natural_groups(names):
    import re
    return sorted(names,key=lambda name:(name=='Unclustered',int(re.search(r'\d+',name).group()) if re.search(r'\d+',name) else 0,name))


def group_labels(result,area_mode=False):
    labels={}
    for name,records in result.groupby('cluster',sort=False):
        if name=='Unclustered':
            labels[name]='Outside density clusters';continue
        if name.startswith('Cluster'):
            context=''
            for field in ['operational_name','management_name']:
                if field in records:
                    values=records[field].dropna().astype(str)
                    values=values[~values.isin(['Not recorded','Not supplied','Unknown',''])]
                    if not values.empty:
                        context=values.mode().iloc[0];break
            code=name.replace('Cluster ','C')
            labels[name]=(context+' · '+code) if context else 'Location group '+code
        else:
            selected=result.attrs.get('clustering_features',[])
            details=[]
            names={'nearest_nfi_woodland_m':('Woodland',' m'),'nearest_priority_habitat_m':('Habitat',' m'),
                   'population_2024':('Population',''),'imd_decile':('IMD decile',''),'income_decile':('Income decile',''),
                   'employment_decile':('Employment decile',''),'health_decile':('Health decile',''),
                   'Number of Trees':('Trees',''),'Gross Area (Ha)':('Area',' ha'),'Hedgerow Planted (m)':('Hedge',' m'),
                   'projects_per_10k_residents':('Projects/10k','')}
            for field in selected[:2]:
                value=pd.to_numeric(records[field],errors='coerce').median()
                if pd.notna(value):
                    label,unit=names.get(field,(field,''))
                    details.append(label+' '+(f'{value:,.1f}' if field in ['Gross Area (Ha)','projects_per_10k_residents'] else f'{value:,.0f}')+unit)
            code=name.replace('Group ','G')
            labels[name]=' · '.join(details+[code]) if details else name+' · '+str(len(records))+(' areas' if area_mode else ' projects')
    return labels


def density_sensitivity(source,radius,minimum):
    options=sorted(set([max(100,int(radius*0.5)),max(100,int(radius*0.75)),radius,min(10000,int(radius*1.5)),min(10000,int(radius*2))]))
    percentages=[];counts=[]
    for value in options:
        grouped,_=spatial_clusters(source,value,minimum)
        percentages.append(100*float(grouped.cluster.ne('Unclustered').mean()))
        counts.append(int(grouped.loc[grouped.cluster.ne('Unclustered'),'cluster'].nunique()))
    a,b=st.columns(2)
    colours=['#397A57' if value==radius else '#bdcfb6' for value in options]
    with a:
        fig=go.Figure(go.Bar(x=[str(v) for v in options],y=percentages,marker_color=colours,text=[f'{v:.1f}%' for v in percentages],textposition='auto'))
        fig=finish_chart(fig,240,'Projects clustered (%)');fig.update_yaxes(range=[0,105]);fig.update_xaxes(title_text='Neighbourhood distance (m)')
        draw(fig,'refined_density_share')
    with b:
        fig=go.Figure(go.Bar(x=[str(v) for v in options],y=counts,marker_color=colours,text=counts,textposition='auto'))
        fig=finish_chart(fig,240,'Number of groups');fig.update_xaxes(title_text='Neighbourhood distance (m)')
        draw(fig,'refined_density_count')
    st.caption(f'The minimum neighbourhood count stays at {minimum}. Dark green marks your current distance. A higher clustered percentage is not automatically a better model. Group numbers can change when settings change.')


def short_group_label(label):
    import textwrap
    parts=textwrap.wrap(label,width=24)
    if len(parts)>2:parts=parts[:2];parts[-1]=parts[-1].rstrip(' .')+'…'
    return '<br>'.join(escape(part) for part in parts)
