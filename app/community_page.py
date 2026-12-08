# This file builds the Community page. It shows what the planting
# records say about school and community involvement, including where
# involvement was not recorded.

from pathlib import Path
from html import escape
import ast
import re
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import folium
from folium.plugins import MarkerCluster
import streamlit as st
from streamlit_folium import st_folium
from home_page import HOME_STYLE,NAVIGATION,page_link,image_tag
from people_page import STYLE as PEOPLE_STYLE,html,copy,note,figures,draw,display

APP=Path(__file__).resolve().parent
FOREST,TEAL,BLUE,PURPLE,GOLD,CLAY='#24664f','#3f9294','#527fa5','#8765a3','#b48732','#b26e52'
PALETTE=[PURPLE,BLUE,FOREST,'#91b269',TEAL,CLAY,GOLD,'#9d89b2']
ANSWERS=['Yes','No','Not recorded']
ANSWER_COLOURS={'Yes':TEAL,'No':CLAY,'Not recorded':'#bdc5b9'}
GROUPS={'School and community':PURPLE,'School Yes; no community Yes recorded':BLUE,'Community Yes; no school Yes recorded':TEAL,'Both answers No':'#8d9d81','No Yes; at least one answer missing':'#b5b8b1'}
STYLE=PEOPLE_STYLE.replace('people_design','community_design')+'''<style>
.st-key-community_design .pa-hero{grid-template-columns:.8fr 1.4fr;gap:12px;min-height:460px;}
.st-key-community_design .pa-hero-art{height:480px;width:100%;object-fit:contain;}
.cm-quantity-total{font:700 40px/1.2 Arial;color:#153d32;margin:22px 0;}
.st-key-community_design .st-key-pa_section_cm_image .pa-illustration{grid-template-columns:1fr;gap:26px;}
.st-key-community_design .st-key-pa_section_cm_image .pa-illustration>img{width:100%;height:440px;max-height:none;object-fit:cover;object-position:center 50%;border-radius:18px;}
.st-key-community_design .st-key-pa_section_cm_image .pa-illustration>div{padding:0 8px 6px;}
.cm-legend{display:flex;gap:10px 20px;flex-wrap:wrap;font:13px/1.6 Arial;color:#536354;margin:14px 0;}
.cm-legend i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:7px;}
.st-key-community_design .pa-profile h3{font-size:21px!important;}
@media(max-width:850px){.st-key-community_design .pa-hero{grid-template-columns:1fr;}.st-key-community_design .pa-hero-art{height:auto;max-height:390px;}.st-key-community_design .st-key-pa_section_cm_image .pa-illustration>img{height:300px;}}
</style>'''


def image(name,css='',alt='Illustrative community landscape; not a record of a project'):
    p=APP/'assets/images'/name
    return image_tag(p if p.is_file() else None,alt=alt,css_class=css,lazy='hero' not in css)


def heading(number,title,description):
    html('<div class="pg-kicker">'+number+' · COMMUNITY EVIDENCE</div><h2>'+escape(title)+'</h2>')
    copy(description)


def answer(value):
    if pd.isna(value) or str(value).strip().casefold() in {'','not recorded','nan','none','<na>'}:
        return 'Not recorded'
    clean=str(value).strip().casefold()
    if clean in {'yes','no'}:return clean.capitalize()
    raise ValueError('An involvement answer is not recognised: '+str(value)+'. Check the source before comparing it.')


def types(value):
    if isinstance(value,str):
        try:
            value=ast.literal_eval(value) if value.strip().startswith('[') else re.split(r'[,;|]',value)
        except (ValueError,SyntaxError):value=[value]
    if not isinstance(value,(list,tuple,set)):return []
    return sorted({str(v).strip() for v in value if str(v).strip().casefold() not in {'','not recorded','none','nan','<na>'}})


def prepare(all_projects,mapped):
    data=all_projects.copy()
    aliases={'Planting Number':'id','planting_number':'id','Planting Year':'year','planting_year':'year',
             'School Involvement?':'school','school_involvement':'school','Community Involvement?':'community','community_involvement':'community',
             'Number Of Schoolchildren':'children','Number Of Volunteers':'volunteers','Volunteer Hours':'hours'}
    for old,new in aliases.items():
        if new not in data and old in data:data=data.rename(columns={old:new})
    if not {'id','school','community'}.issubset(data):raise ValueError('The project records need unique project IDs and school/community involvement fields.')
    if data.id.isna().any():raise ValueError('A project identifier is missing.')
    data['id']=data.id.astype(str).str.strip()
    if data.id.eq('').any() or data.id.duplicated().any():raise ValueError('Project identifiers must be unique and non-empty.')
    for field in ['school','community']:data[field]=data[field].map(answer)
    for field in ['year','children','volunteers','hours']:
        v=pd.to_numeric(data[field],errors='coerce') if field in data else pd.Series(np.nan,index=data.index)
        data[field]=v.where(np.isfinite(v)&v.ge(0))
    data['year']=data.year.where(data.year.mod(1).eq(0))
    raw=next((f for f in ['planting_types','Woodland Type','woodland_type_recorded'] if f in data),None)
    data['_types']=data[raw].map(types) if raw else [[] for _ in range(len(data))]
    data['_area']='Area not assigned'
    data['_mapped']=False
    geo=mapped.copy()
    if 'planting_number' in geo:
        if geo.planting_number.isna().any():raise ValueError('A mapped project identifier is missing.')
        geo['id']=geo.planting_number.astype(str).str.strip()
        if geo.id.duplicated().any():raise ValueError('Mapped projects contain repeated identifiers.')
        geo=geo.set_index('id')
        data['_mapped']=data.id.isin(geo.index)
        if 'planting_types' in geo:
            lookup=geo.planting_types.map(types).to_dict()
            data['_types']=[lookup.get(i,t) for i,t in zip(data.id,data._types)]
        area=next((f for f in ['management_name','lsoa_name'] if f in geo),None)
        if area:data['_area']=data.id.map(geo[area]).fillna('Area not assigned').astype(str)
        for c in ['latitude','longitude']:
            if c in geo:data[c]=pd.to_numeric(data.id.map(geo[c]),errors='coerce')
    data['_any']=data.school.eq('Yes')|data.community.eq('Yes')
    data['_group']=np.select([data.school.eq('Yes')&data.community.eq('Yes'),data.school.eq('Yes'),data.community.eq('Yes'),data.school.eq('No')&data.community.eq('No')],list(GROUPS)[:4],default=list(GROUPS)[4])
    return data


def status_chart(data,field,title):
    st.subheader(title)
    counts=data[field].value_counts().reindex(ANSWERS,fill_value=0)
    fig=go.Figure()
    for status in ANSWERS:
        fig.add_bar(x=[100*counts[status]/len(data)],y=['Projects'],orientation='h',name=status,marker_color=ANSWER_COLOURS[status],
                    customdata=[counts[status]],hovertemplate=status+': %{customdata:,} projects (%{x:.1f}%)<extra></extra>')
    fig.update_layout(template='none',barmode='stack',height=190,showlegend=True,font=dict(family='Arial',size=14,color='#153d32'),
                      paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',margin=dict(l=15,r=20,t=10,b=65),legend=dict(orientation='h',y=-.4))
    fig.update_xaxes(range=[0,100],ticksuffix='%',showgrid=False);fig.update_yaxes(visible=False)
    st.plotly_chart(fig,width='stretch',theme=None,key='cm_status_'+field,config={'displayModeBar':False})
    known=int(data[field].isin(['Yes','No']).sum());yes=int(counts['Yes'])
    copy(f'{yes:,} Yes · {int(counts["No"]):,} No · {int(counts["Not recorded"]):,} Not recorded. Among {known:,} projects with a Yes or No answer, '+(f'{100*yes/known:.1f}% record involvement.' if known else 'no percentage can be calculated.'))


def overview(data):
    heading('01','What involvement was recorded?','School and community involvement are separate questions. A project can involve both, so the two Yes totals must not be added to estimate unique projects.')
    left,right=st.columns(2,gap='large')
    with left:status_chart(data,'school','School involvement')
    with right:status_chart(data,'community','Community involvement')
    note('Not recorded means the answer is missing, not that involvement did not happen. A Yes records involvement, but does not tell us how many people took part or what they gained.')


def overlap_panel(data):
    left,right=st.columns(2,gap='large')
    with left:
        st.subheader('Where the answers overlap')
        table=pd.crosstab(data.school,data.community).reindex(index=ANSWERS,columns=ANSWERS,fill_value=0)
        fig=go.Figure(go.Heatmap(z=table.to_numpy(),x=ANSWERS,y=ANSWERS,colorscale=[[0,'#f4ead6'],[.5,'#79aaa6'],[1,PURPLE]],
                  text=table.to_numpy(),texttemplate='%{text:,}',hovertemplate='School: %{y}<br>Community: %{x}<br>%{z:,} projects<extra></extra>',colorbar=dict(title='Projects',thickness=12)))
        draw(fig,'cm_overlap','Community involvement','School involvement',350)
    with right:
        st.subheader('Count each project once')
        both=int((data.school.eq('Yes')&data.community.eq('Yes')).sum())
        html('<div class="pa-profile"><h3>'+f'{int(data._any.sum()):,} projects with at least one Yes'+'</h3><div class="pa-copy">'+f'{both:,} record both school and community involvement. Counting these twice would make the reach of the programme appear larger than the project records show.'+'</div></div>')
        copy('The grid keeps all nine answer combinations visible. For example, School Yes and Community Not recorded still confirms school involvement; it does not establish whether community involvement was absent.')


def years_panel(data):
    heading('02','How has recorded involvement changed?','Compare the number of projects reporting involvement with the percentage of answered records. A change in recording completeness can change the apparent pattern.')
    dated=data.loc[data.year.notna()]
    if dated.empty:copy('No dated projects match these filters.');return
    years=sorted(dated.year.astype(int).unique());labels=[str(y)+' · partial' if y==2026 else str(y) for y in years]
    mode=st.radio('Year comparison',['Projects with Yes','Yes among answered records (%)'],horizontal=True,key='cm_year_measure')
    fig=go.Figure()
    for field,label,col in [('school','School',BLUE),('community','Community',PURPLE)]:
        ys=[];custom=[]
        for year in years:
            sub=dated.loc[dated.year.eq(year),field];yes=int(sub.eq('Yes').sum());known=int(sub.isin(['Yes','No']).sum())
            ys.append(yes if mode=='Projects with Yes' else 100*yes/known if known else None)
            custom.append([yes,known,int(sub.eq('Not recorded').sum())])
        fig.add_bar(x=labels,y=ys,name=label,marker=dict(color=col,pattern=dict(shape=['/' if y==2026 else '' for y in years])),customdata=custom,
                    hovertemplate=label+' · %{x}<br>%{customdata[0]} Yes / %{customdata[1]} answered<br>%{customdata[2]} missing<extra></extra>')
    draw(fig,'cm_years','Planting year',mode,400)
    copy(f'{len(data)-len(dated):,} selected projects are undated and excluded from the annual chart. School and community bars can include the same project.')
    if 2026 in years:note('2026 is a partial reporting year. Hatched bars show the records available, not a complete annual total or a forecast. Even the answered-record percentage can change as more projects are recorded.')


def types_panel(data):
    heading('03','Which planting types record involvement?','Look at the planting labels attached to projects with a school or community Yes. A large count may reflect how common that planting type is across the programme.')
    mode=st.radio('Planting-type comparison',['Projects with involvement','Share of projects with involvement (%)'],horizontal=True,key='cm_type_measure')
    work=data[['_types','_any']].explode('_types').dropna(subset=['_types'])
    if work.empty:copy('No named planting types are available for this selection.');return
    summary=work.groupby('_types').agg(projects=('_any','size'),yes=('_any','sum'))
    summary['share']=100*summary.yes/summary.projects
    summary=summary.nlargest(10,'projects').sort_values('yes' if mode=='Projects with involvement' else 'share')
    fig=go.Figure(go.Bar(x=summary.yes if mode=='Projects with involvement' else summary.share,y=summary.index,orientation='h',
          marker_color=[PALETTE[i%len(PALETTE)] for i in range(len(summary))],customdata=summary[['yes','projects']].to_numpy(),
          hovertemplate='%{y}<br>%{customdata[0]} with at least one Yes / %{customdata[1]} projects listing this type<extra></extra>'))
    draw(fig,'cm_types',mode,None,max(370,42*len(summary)+100))
    copy('The ten most common named types in the selection are shown. Projects with several planting labels appear under each label, so these bars must not be added together. The percentage uses every project listing that type, including those with a missing involvement answer; it describes recorded Yes coverage, not the rate among answered records.')
    copy(f'{data._types.map(len).eq(0).sum():,} selected projects have no named planting type and are excluded from this chart only.')


def map_panel(data):
    heading('04','Where is involvement recorded?','Explore the locations of selected projects. The map uses recorded points, while the figures and charts also retain selected projects without usable coordinates.')
    if not {'latitude','longitude'}.issubset(data):copy('Mapped coordinates are not available for these records.');return
    valid=data.loc[data.latitude.between(-90,90)&data.longitude.between(-180,180)]
    show=st.checkbox('Show only projects with a school or community Yes',value=True,key='cm_map_yes')
    shown=valid.loc[valid._any] if show else valid
    m=folium.Map(location=[50.35,-4.85],zoom_start=9,tiles='OpenStreetMap',control_scale=True,prefer_canvas=True)
    cluster=MarkerCluster(name='Recorded projects').add_to(m)
    for _,row in shown.iterrows():
        colour=GROUPS[row['_group']]
        popup='Project '+escape(str(row.id))+'<br>School: '+row.school+'<br>Community: '+row.community+'<br>Year: '+('Not recorded' if pd.isna(row.year) else str(int(row.year)))
        folium.CircleMarker([row.latitude,row.longitude],radius=5,color='#faf9f4',weight=.8,fill=True,fill_color=colour,fill_opacity=.95,popup=folium.Popup(popup,max_width=260),tooltip='Project '+escape(str(row.id))).add_to(cluster)
    st_folium(m,height=490,use_container_width=True,returned_objects=[],key='cm_map')
    html('<div class="cm-legend">'+''.join('<span><i style="background:'+c+'"></i>'+escape(label)+'</span>' for label,c in GROUPS.items() if shown['_group'].eq(label).any())+'</div>')
    copy(f'{len(shown):,} project points are shown. {len(data)-len(valid):,} selected records lack usable mapped coordinates and remain in the other comparisons. The map-only switch does not filter the charts. Cluster numbers count points, not participants.')
    note('A project recorded here does not mean every nearby resident was involved. The map can help locate activity and possible gaps in the record; it cannot establish public access, consultation or community satisfaction.')


def quantities(data):
    heading('05','What participation quantities are available?','These fields add detail to the Yes/No answers, but they use different units. Recorded attendance counts are not necessarily unique people across projects.')
    cards=[]
    for index,(field,label,title) in enumerate([('children','SCHOOL PARTICIPATION','Schoolchildren recorded'),('volunteers','COMMUNITY PARTICIPATION','Volunteers recorded'),('hours','RECORDED CONTRIBUTION','Volunteer hours recorded')],1):
        v=data[field].dropna()
        details=f'{len(v):,} projects with a value; {int(v.gt(0).sum()):,} with a positive value; {int(v.eq(0).sum()):,} recorded zeros. {len(data)-len(v):,} values unavailable.'
        cards.append('<article class="pa-card"><div class="pa-card-label">'+label+'</div><div class="pa-card-number">'+f'{index:02d}'+'</div><h3>'+title+'</h3><div class="cm-quantity-total">'+display(v.sum(min_count=1))+'</div><div class="pa-copy">'+details+'</div></article>')
    html('<div class="pa-cards">'+''.join(cards)+'</div>')
    copy('These totals add the values as recorded. The same person could be counted by more than one project, while a zero may depend on how the workbook was completed. Hours are a separate measure of recorded contribution and should not be combined with people counts. No missing quantities are estimated.')
    measure=st.radio('Recorded quantity over time',['Schoolchildren','Volunteers','Volunteer hours'],horizontal=True,key='cm_quantity_measure')
    field={'Schoolchildren':'children','Volunteers':'volunteers','Volunteer hours':'hours'}[measure]
    dated=data.loc[data.year.notna()]
    if len(dated):
        sums=dated.groupby('year')[field].sum(min_count=1)
        available=dated.groupby('year')[field].count()
        years=sums.index.astype(int).tolist()
        fig=go.Figure(go.Bar(x=[str(y)+' · partial' if y==2026 else str(y) for y in years],y=sums.tolist(),
            marker=dict(color=[GOLD if y==2026 else PALETTE[i%len(PALETTE)] for i,y in enumerate(years)],pattern=dict(shape=['/' if y==2026 else '' for y in years])),
            customdata=available.tolist(),hovertemplate='%{x}<br>%{y:,.0f} recorded '+measure.lower()+'<br>%{customdata} projects with a value<extra></extra>'))
        draw(fig,'cm_quantity_years','Planting year','Recorded '+measure.lower(),370)
        copy('Quantities are grouped by the project’s planting year, which may differ from when people took part. Missing quantities are excluded, recorded zeros remain zero, and years with no available values are left blank. A larger total can reflect more recorded activity or different reporting practices.')


def next_steps():
    heading('06','What would tell us more about community benefit?','The records show reported involvement. Understanding its value needs evidence about the experience and what happens afterwards.')
    cards=[('PARTICIPATION','Who took part?','Consistent attendance records could show how many schools, groups and people were involved, while distinguishing repeat attendance from new participants.'),
           ('EXPERIENCE','What did people think?','Feedback from pupils, teachers and local groups could explain what they valued, what made taking part difficult and what they would change.'),
           ('FOLLOW-UP','Did involvement continue?','Later conversations or surveys could examine continued use, learning and care for the trees. These would add evidence that a Yes in the workbook cannot provide.')]
    html('<div class="pa-cards">'+''.join('<article class="pa-card"><div class="pa-card-label">'+label+'</div><div class="pa-card-number">'+f'{i:02d}'+'</div><h3>'+title+'</h3><div class="pa-copy">'+body+'</div></article>' for i,(label,title,body) in enumerate(cards,1))+'</div>')
    note('A small project with meaningful, lasting involvement may matter to a community in ways that a large planting total cannot show. The dashboard can make the recorded activity visible; local feedback is needed to understand what it meant.')


def methods(data):
    heading('07','Methods and selected records','Read the calculations alongside their denominators. Downloads retain the selected project records without turning missing answers into No.')
    with st.expander('How the involvement measures are calculated'):
        st.latex(r'\text{Yes among answered records (\%)}=100\times\frac{N_{Yes}}{N_{Yes}+N_{No}}')
        copy('Only explicit Yes and No answers enter this percentage. Missing answers are shown separately; excluding them does not establish what those projects would have reported.')
        st.latex(r'N_{\text{at least one Yes}}=N_{School\ Yes}+N_{Community\ Yes}-N_{Both\ Yes}')
        copy('Subtract the overlap so a project involving both schools and communities is counted once. These are project counts, not participant counts.')
        st.latex(r'\text{Answer completeness (\%)}=100\times\frac{N_{Yes}+N_{No}}{N_{Selected\ projects}}')
        for field,label in [('school','School'),('community','Community')]:
            copy(f'{label} answer completeness: {100*data[field].isin(["Yes","No"]).mean():.1f}% for this selection.')
        copy('Comparisons describe the selected delivery records. They do not measure wellbeing changes, public consultation or the quality of involvement. Planting dates can predate later participation, and project points are not planting boundaries.')
    export=data.copy();export['_types']=export._types.map(lambda x:' | '.join(x))
    st.download_button('Download selected community records',export.to_csv(index=False).encode(),file_name='community_selected_projects.csv',mime='text/csv',key='cm_download')


def community(all_projects,mapped):
    st.html(HOME_STYLE+STYLE)
    try:
        from shared_typography import apply_page_typography
    except ImportError:pass
    else:apply_page_typography()
    links=''.join('<a class="ffc-nav'+(' ffc-active' if page=='Community' else '')+'" href="'+page_link(page)+'" target="_self">'+escape(label)+'</a>' for label,page in NAVIGATION)
    html('<aside id="ffc-sidebar"><a class="ffc-brand" href="'+page_link('Home')+'" target="_self"><span class="ffc-brand-mark"></span><strong>FOREST FOR<br>CORNWALL</strong><small>EXPLORER</small></a><nav>'+links+'</nav></aside>')
    with st.container(key='community_design'):
        html('<div class="pa-crumb">Forest for Cornwall &nbsp; › &nbsp; Community</div><section class="pa-hero"><div><div class="pg-kicker">TREES. PEOPLE. THRIVING PLACES.</div><h1>The people<br>behind the planting</h1><div class="pa-copy">Explore recorded school and community involvement, and consider what would help explain the experience behind the numbers.</div></div>'+image('community_people_hero.png','pa-hero-art')+'</section>')
        try:data=prepare(all_projects,mapped)
        except ValueError as error:st.error(str(error));return
        with st.expander('Choose the records to explore'):
            years=sorted(data.year.dropna().astype(int).unique().tolist())
            chosen=st.multiselect('Planting years',years,default=years,format_func=lambda y:'2026 (partial)' if y==2026 else str(y),key='cm_year_filter')
            partial=st.toggle('Include partial year (2026)',True,key='cm_partial')
            undated=st.checkbox('Include undated projects',True,key='cm_undated')
            selected_types=st.multiselect('Planting types',sorted({v for vals in data._types for v in vals}),key='cm_types_filter')
            selected_areas=st.multiselect('Recorded areas',sorted(data._area.unique()),key='cm_areas_filter')
            copy('Leave types and areas empty to include all. Area labels use management catchments where available, otherwise the prepared local-area name. Unassigned records remain available as a separate category.')
        selected=data.loc[data.year.isin(chosen)|(data.year.isna()&undated)].copy()
        if not partial:selected=selected.loc[selected.year.ne(2026)]
        if selected_types:selected=selected.loc[selected._types.map(lambda vals:bool(set(vals)&set(selected_types)))]
        if selected_areas:selected=selected.loc[selected._area.isin(selected_areas)]
        if selected.empty:st.info('No projects match these filters. Adjust the selection to explore the records.');return
        figures([('Selected projects',f'{len(selected):,}'),('School Yes',f'{selected.school.eq("Yes").sum():,}'),('Community Yes',f'{selected.community.eq("Yes").sum():,}'),('At least one Yes',f'{selected._any.sum():,}')])
        copy(f'{len(selected):,} of {len(data):,} delivery records selected. Charts and quantities follow these filters. All artwork is illustrative, not evidence of a recorded event or location.')
        panels=[('01',lambda:overview(selected)),('01_overlap',lambda:overlap_panel(selected)),('02',lambda:years_panel(selected)),('03',lambda:types_panel(selected)),('04',lambda:map_panel(selected)),('05',lambda:quantities(selected))]
        for key,render in panels:
            with st.container(key='pa_section_cm_'+key):render()
        with st.container(key='pa_section_cm_image'):
            html('<div class="pa-illustration">'+image('community_sapling_hero_v2.png')+'<div><div class="pg-kicker">BEHIND A RECORDED YES</div><h3>Involvement has a story</h3><div class="pa-copy">The workbook can record that people were involved. It cannot explain whether they helped choose the site, learnt something new, returned to care for the trees or felt that their views were heard.</div><div class="pa-copy">The illustration provides context only. Feedback and follow-up would help connect the recorded involvement with the aims of future projects.</div></div></div>')
        with st.container(key='pa_section_cm_06'):next_steps()
        with st.container(key='pa_section_cm_07'):methods(selected)
        html('<section class="pa-footer">'+image('community_coastal_footer.png',alt='Illustrative Cornish coastal landscape')+'<div><h2>Make the record the start of a conversation</h2><div class="pa-copy">Use these comparisons to ask where involvement has been reported, where information is missing and whose views could help shape future delivery.</div><div class="pa-links"><a href="'+page_link('People & Access')+'" target="_self">Explore People & Access</a><a href="'+page_link('About & Methods')+'" target="_self">Read the methods</a></div></div></section>')
