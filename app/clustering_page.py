# This file builds the Clustering page. It helps me see where planting
# projects are grouped close together and where recorded projects are
# more spread out.

from pathlib import Path
from html import escape
import json
import colorsys
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import folium
import streamlit as st
from streamlit_folium import st_folium
from pyproj import Transformer
from sklearn.neighbors import NearestNeighbors
from future_analysis import spatial_clusters,similar_clusters,FEATURES
from home_page import HOME_STYLE,NAVIGATION,page_link,image_tag
from people_page import STYLE as BASE_STYLE,html,copy,note,figures,draw,display
from community_page import types

APP=Path(__file__).resolve().parent
ROOT=APP.parent
PALETTE=['#8765a3','#527fa5','#24664f','#91b269','#3f9294','#b26e52','#b48732','#9d89b2','#79aaa6','#7894b4']
GREY='#a7afa4'
MEASURES={'Recorded trees':'Number of Trees','Gross project area (ha)':'Gross Area (Ha)','Recorded hedgerow (m)':'Hedgerow Planted (m)'}
STYLE=BASE_STYLE.replace('people_design','clustering_design')+'''<style>
.st-key-clustering_design .pa-hero{grid-template-columns:.85fr 1.35fr;min-height:420px;}
.st-key-clustering_design .pa-hero-art{height:440px;object-fit:contain;width:100%;}
.cl-legend{display:flex;gap:9px 18px;flex-wrap:wrap;font:13px/1.5 Arial;color:#536354;margin:14px 0;}
.cl-legend i{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;}
.st-key-clustering_design .st-key-pa_section_cl_art .pa-illustration{grid-template-columns:1.2fr 1fr;}
.st-key-clustering_design .st-key-pa_section_cl_art img{max-height:none;height:360px;object-fit:contain;}
@media(max-width:850px){.st-key-clustering_design .pa-hero,.st-key-clustering_design .st-key-pa_section_cl_art .pa-illustration{grid-template-columns:1fr;}.st-key-clustering_design .pa-hero-art{height:auto;max-height:350px;}}

.cl-setting-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin:22px 0 28px;align-items:stretch;}
.cl-setting{min-width:0;background:#faf9f4;border:1px solid #dce2d2;border-top:4px solid var(--setting-accent);border-radius:20px;padding:24px;}
.cl-setting-current{background:#eaf1e9;border-color:#a4bdb0;border-top-color:var(--setting-accent);}
.cl-setting-label{font:700 12px/1.4 Arial;letter-spacing:.08em;text-transform:uppercase;color:var(--setting-accent);margin-bottom:24px;min-height:34px;}
.cl-setting-distance{font:700 clamp(30px,3.3vw,46px)/1.1 Arial;letter-spacing:-.04em;color:#153d32;margin-bottom:26px;}
.cl-setting-distance span{font:13px/1.5 Arial;letter-spacing:0;display:block;color:#687363;margin-top:8px;}
.cl-setting-stats{margin:0 0 22px;}
.cl-setting-stats>div{display:flex;align-items:baseline;justify-content:space-between;gap:12px;padding:13px 0;border-top:1px solid #dce2d2;}
.cl-setting-stats dt{font:13px/1.5 Arial;color:#687363;}
.cl-setting-stats dd{margin:0;font:700 20px/1.4 Arial;color:#153d32;text-align:right;}
.cl-setting-stats dd small{font:11px Arial;color:#687363;}
.cl-setting-share{display:flex;justify-content:space-between;gap:12px;font:13px/1.5 Arial;color:#536354;margin-bottom:10px;}
.cl-setting-share strong{color:var(--setting-accent);font-size:16px;}
.cl-setting-track{height:8px;background:#dfe4d9;border-radius:10px;overflow:hidden;}
.cl-setting-track>div{height:100%;border-radius:10px;background:var(--setting-accent);}
.cl-setting-count{font:12px/1.6 Arial;color:#687363;margin-top:10px;}
@media(max-width:1000px){.cl-setting-grid{grid-template-columns:1fr;}.cl-setting-label{min-height:0;margin-bottom:18px;}.cl-setting-distance{font-size:38px;}}
</style>'''


def picture(name,css=''):
    p=APP/'assets/images'/name
    return image_tag(p if p.is_file() else None,alt='Illustrative Cornish landscape; not a clustering result',css_class=css,lazy='hero' not in css)


def heading(n,title,description):
    html('<div class="pg-kicker">'+n+' · CLUSTERING EVIDENCE</div><h2>'+escape(title)+'</h2>')
    copy(description)


def prepare():
    path=ROOT/'outputs/waterbody_classification/planting_with_waterbody_classification.csv'
    if not path.is_file():raise ValueError('The prepared spatial-project output is not available. Keep the outputs folder beside app.')
    data=pd.read_csv(path,low_memory=False)
    if 'Planting Number' not in data or data['Planting Number'].isna().any():raise ValueError('Clustering requires non-empty project identifiers.')
    data['Planting Number']=data['Planting Number'].astype(str).str.strip()
    if data['Planting Number'].eq('').any() or data['Planting Number'].duplicated().any():raise ValueError('Clustering needs one record per project identifier.')
    for field in ['Eastings','Northings','Planting Year',*MEASURES.values()]:
        data[field]=pd.to_numeric(data[field],errors='coerce') if field in data else np.nan
    valid=data.Eastings.between(1,700000)&data.Northings.between(1,1300000)
    excluded=int((~valid).sum());data=data.loc[valid].copy()
    data['Planting Year']=data['Planting Year'].where(data['Planting Year'].mod(1).eq(0))
    for field in MEASURES.values():data[field]=data[field].where(np.isfinite(data[field])&data[field].ge(0))
    field=next((f for f in ['planting_types','Woodland Type','woodland_type_recorded'] if f in data),None)
    data['_types']=data[field].map(types) if field else [[] for _ in range(len(data))]
    return data,excluded


def colours(result):
    groups=sorted([g for g in result.cluster.unique() if g!='Unclustered'],key=lambda x:int(x.split()[-1]))
    assigned={}
    for i,g in enumerate(groups):
        if i<len(PALETTE):value=PALETTE[i]
        else:
            rgb=colorsys.hls_to_rgb((.11+i*.61803398875)%1,.38+.07*(i%3),.38+.07*(i%2))
            value='#'+''.join(f'{round(v*255):02x}' for v in rgb)
        assigned[g]=value
    return {**assigned,'Unclustered':GREY}


def map_panel(result,colours):
    m=folium.Map(location=[50.35,-4.85],zoom_start=9,tiles='OpenStreetMap',control_scale=True,prefer_canvas=True)
    x=result.Eastings.to_numpy();y=result.Northings.to_numpy()
    lon,lat=Transformer.from_crs(27700,4326,always_xy=True).transform(x,y)
    for (_,row),longitude,latitude in zip(result.iterrows(),lon,lat):
        label=str(row.cluster)
        folium.CircleMarker([latitude,longitude],radius=4,color='#faf9f4',weight=.6,fill=True,fill_color=colours[label],fill_opacity=.9,
                            tooltip=escape(str(row['Planting Number']))+' · '+label).add_to(m)
    st_folium(m,height=510,use_container_width=True,returned_objects=[],key='cl_map')
    shown=list(result.cluster.unique())
    if len(shown)<=15:html('<div class="cl-legend">'+''.join('<span><i style="background:'+colours[g]+'"></i>'+escape(g)+'</span>' for g in sorted(shown))+'</div>')
    else:copy('Hover over a point to read its cluster label. Each cluster has a different colour; grey points are unclustered. With many clusters, some shades can look similar, so use the point labels to identify each group.')
    copy('Each dot is a recorded project point, not a planting boundary. Group numbers are arbitrary labels and may change after filtering or changing the settings.')


def sensitivity(projects,radius,minimum):
    heading('02','How much do the settings change the picture?','Compare a smaller, current and larger neighbourhood distance while keeping the same selected projects and minimum count. These are exploratory checks, not a formal test of stability.')
    radii=sorted(set([max(100,int(radius/2)),int(radius),min(20000,int(radius*2))]))
    rows=[]
    for distance in radii:
        result,_=spatial_clusters(projects,distance,minimum)
        sizes=result.loc[result.cluster.ne('Unclustered')].groupby('cluster').size()
        rows.append({'distance':distance,'clusters':len(sizes),'largest':int(sizes.max()) if len(sizes) else 0,'clustered':int(result.cluster.ne('Unclustered').sum()),'total':len(result)})
    cards=[]
    for i,row in enumerate(rows):
        current=row['distance']==radius
        label='Current setting' if current else 'Smaller distance' if row['distance']<radius else 'Larger distance'
        percent=100*row['clustered']/row['total'] if row['total'] else 0
        accent='#387f78' if current else '#8765a3' if row['distance']<radius else '#b48732'
        cards.append('<article class="cl-setting'+(' cl-setting-current' if current else '')+'" style="--setting-accent:'+accent+'"><div class="cl-setting-label">'+label+'</div><div class="cl-setting-distance">'+f'{row["distance"]:,}'+'<span>metres</span></div><dl class="cl-setting-stats"><div><dt>Clusters found</dt><dd>'+f'{row["clusters"]:,}'+'</dd></div><div><dt>Largest cluster</dt><dd>'+f'{row["largest"]:,}'+'<small> projects</small></dd></div></dl><div class="cl-setting-share"><span>Projects grouped</span><strong>'+f'{percent:.1f}%'+'</strong></div><div class="cl-setting-track" role="img" aria-label="'+f'{percent:.1f}% of selected projects grouped'+'"><div style="width:'+f'{percent:.4f}'+'%"></div></div><div class="cl-setting-count">'+f'{row["clustered"]:,} of {row["total"]:,} selected projects'+'</div></article>')
    html('<div class="cl-setting-grid">'+''.join(cards)+'</div>')
    frame=pd.DataFrame(rows)
    fig=go.Figure(go.Bar(x=[f'{d:,} m' for d in frame.distance],y=100*frame.clustered/frame.total,marker_color=[PALETTE[i] for i in range(len(frame))],
                        hovertemplate='%{x}<br>%{y:.1f}% of selected projects clustered<extra></extra>'))
    draw(fig,'cl_sensitivity','Neighbourhood distance','Projects clustered (%)',320)
    note('A larger distance can join separate groups into one long chain. The number of clusters may fall even while more projects become clustered. A cluster is therefore a result of the chosen rule, not a fixed feature of the landscape.')
    st.download_button('Download settings comparison',frame.to_csv(index=False).encode(),file_name='clustering_sensitivity.csv',mime='text/csv',key='cl_sens_download')


def diagnostic(projects,radius,minimum):
    with st.expander('Inspect the neighbour-distance curve'):
        if len(projects)<minimum:copy('There are fewer selected projects than the minimum count, so this curve is unavailable.');return
        xy=projects[['Eastings','Northings']].to_numpy()
        distances=NearestNeighbors(n_neighbors=minimum).fit(xy).kneighbors(xy)[0][:,-1]
        values=np.sort(distances)
        fig=go.Figure(go.Scatter(x=list(range(1,len(values)+1)),y=values,mode='lines',line=dict(color=PALETTE[0],width=3),hovertemplate='Ordered project %{x}<br>%{y:,.0f} m<extra></extra>'))
        fig.add_hline(y=radius,line_dash='dot',line_color=PALETTE[4])
        draw(fig,'cl_neighbours','Projects ordered by neighbour distance','Distance (m)',340)
        copy(f'For each point, this measures the distance needed to reach {minimum} points including itself. Below the dotted {radius:,} m line, the point meets the core-point density rule. Points above it may still belong to a cluster as border points. The curve helps inspect the distance choice; it does not identify one objectively correct setting.')


def profiles(result,colour_map):
    heading('03','What is inside each group?','Check group size, planting labels and recorded delivery. A dense group of small projects can look different from a group dominated by one large project.')
    sizes=result.groupby('cluster').size().sort_values(ascending=False)
    top=sizes.head(15).sort_values()
    fig=go.Figure(go.Bar(x=top.values,y=top.index,orientation='h',marker_color=[colour_map[g] for g in top.index],hovertemplate='%{y}<br>%{x:,} project points<extra></extra>'))
    draw(fig,'cl_sizes','Project points',None,max(340,30*len(top)+100))
    copy('Up to fifteen groups with the most projects are shown, including the unclustered category where present. Unclustered points are not a single geographical cluster.')
    chosen=st.selectbox('Choose a group to profile',sizes.index.tolist(),key='cl_profile_group')
    group=result.loc[result.cluster.eq(chosen)]
    figures([('Projects in selection',f'{len(group):,}'),('Recorded trees',display(group['Number of Trees'].sum(min_count=1))),('Gross area (ha)',display(group['Gross Area (Ha)'].sum(min_count=1),2)),('Hedgerow (m)',display(group['Hedgerow Planted (m)'].sum(min_count=1)))])
    for label,field in MEASURES.items():copy(f'{label}: {group[field].notna().sum():,} of {len(group):,} projects have a valid measurement.')
    left,right=st.columns(2,gap='large')
    with left:
        st.subheader('Recorded planting types')
        counts=group._types.explode().dropna().value_counts().head(10).sort_values()
        if len(counts):
            fig=go.Figure(go.Bar(x=counts.values,y=counts.index,orientation='h',marker_color=[PALETTE[i%len(PALETTE)] for i in range(len(counts))]))
            draw(fig,'cl_types','Projects listing each label',None,max(350,35*len(counts)+100))
        else:copy('No named planting types are available for this group.')
        copy('Multiple labels can refer to the same project. Missing labels are excluded from this chart only, and counts across labels must not be added together.')
    with right:
        st.subheader('Planting years')
        years=group['Planting Year'].dropna().astype(int).value_counts().sort_index()
        if len(years):
            fig=go.Figure(go.Bar(x=[str(y)+' · partial' if y==2026 else str(y) for y in years.index],y=years.values,
                marker=dict(color=[PALETTE[i%len(PALETTE)] for i in range(len(years))],pattern=dict(shape=['/' if y==2026 else '' for y in years.index]))))
            draw(fig,'cl_years','Planting year','Projects',370)
        copy(f'{group["Planting Year"].isna().sum():,} projects are undated. 2026, where shown, is partial and is not a complete annual total. Clustering across years shows spatial proximity, not projects delivered at the same time.')
    st.subheader('Is the recorded delivery dominated by one project?')
    label=st.selectbox('Delivery measure',list(MEASURES),key='cl_dominance_measure');field=MEASURES[label]
    values=group[field].dropna();total=values.sum()
    if len(values) and total>0:
        largest=values.max();share=100*largest/total
        left,right=st.columns([1,1.2],gap='large')
        with left:
            fig=go.Figure(go.Pie(labels=['Largest recorded project','Other recorded projects'],values=[largest,total-largest],hole=.7,marker_colors=[PALETTE[0],PALETTE[3]],textinfo='none',hovertemplate='%{label}<br>%{value:,.2f} (%{percent})<extra></extra>'))
            fig.update_layout(annotations=[dict(text=f'{share:.1f}%',x=.5,y=.5,showarrow=False,font=dict(size=28,color='#153d32'))])
            fig.update_layout(template='none',height=340,showlegend=False,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',margin=dict(l=12,r=12,t=15,b=15),font=dict(family='Arial',color='#153d32'))
            st.plotly_chart(fig,width='stretch',theme=None,key='cl_dominance',config={'displayModeBar':False})
        with right:
            html('<div class="cl-legend"><span><i style="background:'+PALETTE[0]+'"></i>Largest recorded project</span><span><i style="background:'+PALETTE[3]+'"></i>Other recorded projects</span></div>')
            copy(f'The largest available value contributes {share:.1f}% of the group’s recorded {label.lower()}. This uses {len(values):,} measured projects; {len(group)-len(values):,} are missing. Missing quantities could change the share. This is not a share of environmental or community benefit.')
    else:copy('A dominance share cannot be calculated because the selected measure has no positive recorded total. Zero values are retained; missing measurements are not estimated.')


def characteristics(projects):
    heading('04','Optional: group projects by their characteristics','This asks a different question from geographical clustering. Projects in the same characteristic group can be far apart.')
    if not st.checkbox('Enable the characteristic-group comparison',False,key='cl_enable_characteristics'):
        copy('Enable this comparison to choose characteristics and calculate groups. It does not change the geographical clusters above.')
        return
    copy('K-means first standardises the selected numeric characteristics to mean zero and unit variance, so a field measured in large numbers does not automatically outweigh one measured in small numbers. It then groups similar records around group centres. This does not make every characteristic equally relevant to the research question.')
    available={label:field for label,field in FEATURES.items() if field in projects}
    chosen=st.multiselect('Characteristics',list(available),default=[x for x in ['Distance to woodland (m)','Distance to priority habitat (m)'] if x in available],key='cl_features')
    k=st.slider('Number of characteristic groups',2,10,4,key='cl_k')
    if not chosen:copy('Select characteristics to run this optional comparison.');return
    try:result,excluded,varying=similar_clusters(projects,[available[x] for x in chosen],k)
    except ValueError as error:st.info(str(error));return
    copy(f'{len(result):,} complete records included; {excluded:,} excluded because at least one selected characteristic is unavailable. Constant characteristics are omitted. Group numbers are labels, not rankings.')
    means=result.groupby('cluster')[varying].mean()
    numeric=result[varying].apply(pd.to_numeric)
    standard=(means-numeric.mean())/numeric.std(ddof=0)
    fig=go.Figure(go.Heatmap(z=standard.to_numpy(),x=varying,y=standard.index,colorscale=[[0,'#527fa5'],[.5,'#f7f6f0'],[1,'#8765a3']],zmid=0,
        colorbar=dict(title='Standard<br>units',thickness=12),hovertemplate='%{y}<br>%{x}<br>%{z:.2f} standard units from the selected-record mean<extra></extra>'))
    draw(fig,'cl_characteristics',None,None,400)
    note('The colours compare each group’s average with the included-record average after standardisation. They do not show better or worse conditions. Outliers and correlated variables can influence the grouping. Population and deprivation describe the project’s area, not participants; treating deprivation deciles numerically is an approximation.')
    with st.expander('How standardisation works'):
        st.latex(r'z_{ij}=\frac{x_{ij}-\mu_j}{\sigma_j}')
        copy('For characteristic j, subtract the included records’ mean from project i’s value, then divide by the characteristic’s standard deviation. The heatmap shows group-average values in these standard units. A positive value means above the included-record average, not better performance.')
    st.download_button('Download characteristic groups',result.drop(columns=['_types'],errors='ignore').to_csv(index=False).encode(),file_name='project_characteristic_groups.csv',mime='text/csv',key='cl_character_download')


def interpretation():
    cards=[('LOCATION','Read the concentration','A cluster shows that the recorded points meet a distance and density rule. It does not explain why those projects were delivered there.'),('RECORDING','Check repeated locations','Several projects can share a recorded coordinate. This may reflect repeated delivery or the way locations were entered, and can increase apparent density.'),('DECISIONS','Add the wider evidence','Use the patterns alongside habitats, community circumstances and local knowledge. A cluster is not proof of ecological connectivity, fairness or a future planting priority.')]
    html('<div class="pa-cards">'+''.join('<article class="pa-card"><div class="pa-card-label">'+label+'</div><div class="pa-card-number">'+f'{i:02d}'+'</div><h3>'+title+'</h3><div class="pa-copy">'+text+'</div></article>' for i,(label,title,text) in enumerate(cards,1))+'</div>')


def clustering(all_projects=None,mapped=None):
    st.html(HOME_STYLE+STYLE)
    try:
        from shared_typography import apply_page_typography
    except ImportError:pass
    else:apply_page_typography()
    links=''.join('<a class="ffc-nav'+(' ffc-active' if page=='Clustering' else '')+'" href="'+page_link(page)+'" target="_self">'+escape(label)+'</a>' for label,page in NAVIGATION)
    html('<aside id="ffc-sidebar"><a class="ffc-brand" href="'+page_link('Home')+'" target="_self"><span class="ffc-brand-mark"></span><strong>FOREST FOR<br>CORNWALL</strong><small>EXPLORER</small></a><nav>'+links+'</nav></aside>')
    with st.container(key='clustering_design'):
        html('<div class="pa-crumb">Forest for Cornwall &nbsp; › &nbsp; Clustering</div><section class="pa-hero"><div><div class="pg-kicker">TREES. PEOPLE. THRIVING PLACES.</div><h1>Find planting<br>clusters</h1><div class="pa-copy">Explore groups of nearby project points, inspect what they contain and see how the picture changes when the settings change.</div></div>'+picture('clustering_places_hero.png','pa-hero-art')+'</section>')
        try:data,invalid=prepare()
        except ValueError as error:st.error(str(error));return
        with st.expander('Choose projects and clustering settings',expanded=True):
            years=sorted(data['Planting Year'].dropna().astype(int).unique().tolist())
            chosen=st.multiselect('Planting years',years,default=years,format_func=lambda y:'2026 (partial)' if y==2026 else str(y),key='cl_year_filter')
            partial=st.toggle('Include partial year (2026)',True,key='cl_partial')
            undated=st.checkbox('Include undated projects',True,key='cl_undated')
            radius=st.slider('Neighbourhood distance (metres)',100,10000,2000,100,key='cl_radius')
            minimum=st.slider('Minimum projects in a neighbourhood, including the point itself',2,30,5,key='cl_minimum')
            copy('Coordinates are British National Grid (EPSG:27700), so distances are measured in metres. Changing filters reruns the clustering; results are not just cropped from a fixed countywide map.')
        projects=data.loc[data['Planting Year'].isin(chosen)|(data['Planting Year'].isna()&undated)].copy()
        if not partial:projects=projects.loc[projects['Planting Year'].ne(2026)]
        if projects.empty:st.info('No projects match the selected years.');return
        result,excluded=spatial_clusters(projects,radius,minimum)
        cmap=colours(result);sizes=result.loc[result.cluster.ne('Unclustered')].groupby('cluster').size()
        figures([('Selected project points',f'{len(result):,}'),('Clusters found',f'{len(sizes):,}'),('Unclustered points',f'{result.cluster.eq("Unclustered").sum():,}'),('Largest cluster',display(sizes.max() if len(sizes) else 0))])
        copy(f'{invalid:,} prepared records excluded for invalid projected coordinates; {excluded:,} further records excluded by the clustering function. The source is the prepared spatial-project output, not all delivery records. Artwork is illustrative; only the interactive map and calculated charts show results.')
        if projects['Planting Year'].eq(2026).any():note('2026 is a partial reporting year. It is included in this selection, but its project count is not a full-year total. No annualisation or forecast is applied.')
        with st.container(key='pa_section_cl_01'):
            heading('01','Project clusters across Cornwall','DBSCAN groups points that meet the chosen density rule. Grey points do not belong to a cluster under these settings; they are valid records, not errors or projects without value.')
            map_panel(result,cmap)
            repeated=int(projects.duplicated(['Eastings','Northings'],keep=False).sum())
            copy(f'{repeated:,} selected records share their coordinates with at least one other record. They are retained as separate projects; the analysis does not assume they are duplicate records.')
            diagnostic(projects,radius,minimum)
        with st.container(key='pa_section_cl_02'):sensitivity(projects,radius,minimum)
        with st.container(key='pa_section_cl_03'):profiles(result,cmap)
        with st.container(key='pa_section_cl_art'):
            html('<div class="pa-illustration">'+picture('clustering_terrain_transparent.png')+'<div><div class="pg-kicker">LOOK BEYOND THE DOTS</div><h3>Nearby does not mean connected</h3><div class="pa-copy">The illustration suggests concentrations in the landscape. It is not an analytical map. Habitat links depend on what lies between sites and the needs of particular species, rather than the spacing of project points alone.</div><div class="pa-copy">Compare the calculated groups with Landscape, Nature Recovery and People & Access before drawing conclusions about their wider importance.</div></div></div>')
        with st.container(key='pa_section_cl_optional'):
            with st.expander('Explore similar project characteristics'):characteristics(projects)
        with st.container(key='pa_section_cl_05'):
            heading('05','How should the results inform decisions?','Use clustering to organise questions for further investigation, rather than to rank the success of places.')
            interpretation()
        with st.container(key='pa_section_cl_06'):
            heading('06','Methods and downloads','Keep the selected records and settings together so the result can be reproduced.')
            with st.expander('DBSCAN definitions and equations'):
                st.latex(r'N_{\varepsilon}(p)=\{q:\lVert q-p\rVert_2\leq\varepsilon\}')
                copy('The neighbourhood of point p contains all selected points q within distance epsilon, including p itself. A core point has at least the selected minimum number of points in this neighbourhood.')
                st.latex(r'|N_{\varepsilon}(p)|\geq m')
                copy('Core points can link through chains of neighbours. Border points can join a nearby core group without meeting the minimum count themselves. A cluster can therefore stretch much further than the neighbourhood distance. DBSCAN does not require a preset number of clusters.')
                st.latex(r'\text{Largest-project share (\%)}=100\times\frac{\max_i(v_i)}{\sum_i v_i}')
                copy('The dominance calculation uses available non-negative values within the selected group. It is undefined when the recorded total is zero. Profile totals exclude missing measurements; no missing planting quantities are imputed.')
                copy('The settings comparison changes distance only, with the minimum count held fixed. It is not a comprehensive sensitivity analysis, a prediction, or a statistical hotspot-significance test.')
            export=result.copy();export['_types']=export._types.map(lambda x:' | '.join(x))
            settings={'method':'DBSCAN','crs':'EPSG:27700','distance_m':radius,'minimum_points_including_self':minimum,'years':chosen,'include_2026_partial':partial,'include_undated':undated,'selected_project_count':len(projects),'clusters':len(sizes),'unclustered':int(result.cluster.eq('Unclustered').sum())}
            st.download_button('Download project cluster assignments',export.to_csv(index=False).encode(),file_name='project_clusters.csv',mime='text/csv',key='cl_assignments')
            st.download_button('Download clustering settings',json.dumps(settings,indent=2),file_name='clustering_settings.json',mime='application/json',key='cl_settings')
        html('<section class="pa-footer">'+picture('clustering_valley_footer.png')+'<div><h2>Put the pattern in context</h2><div class="pa-copy">Concentrations show where to look more closely. Local knowledge and environmental and social evidence help explain what those patterns might mean.</div><div class="pa-links"><a href="'+page_link('Landscape')+'" target="_self">Landscape</a><a href="'+page_link('People & Access')+'" target="_self">People & Access</a></div></div></section>')
