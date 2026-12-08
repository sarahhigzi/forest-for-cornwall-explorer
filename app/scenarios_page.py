# This file builds the page for comparing possible future planting
# scenarios. It shows what the results look like under different
# assumptions about how planting could be delivered.

from pathlib import Path
from html import escape
import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from home_page import HOME_STYLE,NAVIGATION,page_link,image_tag
from people_page import STYLE as BASE_STYLE,html,copy,note,figures,draw,display
from community_page import types

APP=Path(__file__).resolve().parent
PARTIAL={2026}
MEASURES={'Trees':('Number of Trees','trees'),'Project area':('Gross Area (Ha)','ha'),'Hedgerow':('Hedgerow Planted (m)','m')}
COLOURS={'Lower change':'#527fa5','Central change':'#3f9294','Higher change':'#8765a3','Constant baseline':'#b48732'}
STYLE=BASE_STYLE.replace('people_design','scenarios_design')+'''<style>
.st-key-scenarios_design .pa-hero{grid-template-columns:.85fr 1.35fr;min-height:430px;}
.st-key-scenarios_design .pa-hero-art{width:100%;height:460px;object-fit:contain;}
.sc-result-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin:20px 0;}
.sc-result{background:#faf9f4;border:1px solid #dce2d2;border-top:4px solid var(--sc-accent);border-radius:20px;padding:24px;min-width:0;}
.sc-result-label{font:700 12px/1.5 Arial;color:var(--sc-accent);letter-spacing:.09em;text-transform:uppercase;margin-bottom:20px;}
.sc-result-value{font:700 clamp(27px,2.8vw,40px)/1.2 Arial;color:#153d32;letter-spacing:-.03em;margin-bottom:18px;overflow-wrap:anywhere;}
.sc-result-current{background:#eaf1e9;}
.sc-result-row{display:flex;justify-content:space-between;gap:16px;font:13px/1.6 Arial;color:#687363;border-top:1px solid #dce2d2;padding:11px 0;}
.sc-result-row strong{color:#153d32;text-align:right;}
.sc-key{display:flex;gap:12px 20px;flex-wrap:wrap;font:13px/1.5 Arial;color:#536354;margin:14px 0;}
.sc-key i{display:inline-block;width:22px;height:3px;vertical-align:middle;margin-right:8px;}
.st-key-scenarios_design .st-key-pa_section_sc_spatial img{height:400px;max-height:none;object-fit:contain;}
@media(max-width:950px){.sc-result-grid{grid-template-columns:1fr;}}
@media(max-width:850px){.st-key-scenarios_design .pa-hero{grid-template-columns:1fr;}.st-key-scenarios_design .pa-hero-art{height:auto;max-height:360px;}}
</style>'''


def heading(n,title,description):
    html('<div class="pg-kicker">'+n+' · SCENARIO EXPLORATION</div><h2>'+escape(title)+'</h2>')
    copy(description)


def picture(name,css=''):
    path=APP/'assets/images'/name
    return image_tag(path if path.is_file() else None,alt='Illustrative Cornish landscape, not a scenario result or priority map',css_class=css,lazy='hero' not in css)


def prepare(data):
    data=data.copy()
    required=['Planting Number','Planting Year',*[v[0] for v in MEASURES.values()]]
    if not set(required).issubset(data):raise ValueError('The audited project records are missing fields needed for the scenario baseline.')
    if data['Planting Number'].isna().any():raise ValueError('A project identifier is missing.')
    data['Planting Number']=data['Planting Number'].astype(str).str.strip()
    if data['Planting Number'].eq('').any() or data['Planting Number'].duplicated().any():raise ValueError('Scenarios require one record per unique project.')
    for field in ['Planting Year',*[v[0] for v in MEASURES.values()]]:
        values=pd.to_numeric(data[field],errors='coerce');data[field]=values.where(np.isfinite(values)&values.ge(0))
    data['Planting Year']=data['Planting Year'].where(data['Planting Year'].mod(1).eq(0))
    data['_types']=data['Woodland Type'].map(types) if 'Woodland Type' in data else [[] for _ in range(len(data))]
    return data


def annual_records(data,years,field):
    rows=[]
    for year in years:
        part=data.loc[data['Planting Year'].eq(year)]
        measured=part[field].dropna()
        # A verified empty type selection within an observed source year is zero,
        # unlike a project year containing records with no measured quantity.
        total=0. if part.empty else measured.sum(min_count=1)
        rows.append({'year':int(year),'projects':len(part),'total':total,'measurements':len(measured),
                     'coverage_pct':100*len(measured)/len(part) if len(part) else np.nan})
    return pd.DataFrame(rows)


def baseline_mean(annual,start,end):
    if start>end:raise ValueError('The baseline start must be no later than its end.')
    if set(range(start,end+1))&PARTIAL:raise ValueError('2026 is partial and cannot be used in the baseline.')
    selected=annual.loc[annual.year.between(start,end)].copy()
    if set(selected.year)!=set(range(start,end+1)) or selected.year.duplicated().any():
        raise ValueError('This baseline includes a year with no annual source record. Choose a continuous recorded period; missing years are not assumed to be zero.')
    if selected.total.isna().any():raise ValueError('At least one baseline year has projects but no valid quantity for this measure. Choose another measure or baseline.')
    return float(selected.total.mean()),selected


def calculate(base,first_year,horizon,growth,factor=1.):
    if not np.isfinite([base,growth,factor]).all() or base<0 or factor<0 or growth< -100 or horizon<1:raise ValueError('Invalid scenario assumptions.')
    values=base*factor*np.power(1+growth/100,np.arange(horizon))
    return pd.DataFrame({'year':range(first_year,first_year+horizon),'annual_delivery':values,'additional_delivery':np.cumsum(values)})


def legend(entries):
    html('<div class="sc-key">'+''.join('<span><i style="background:'+colour+'"></i>'+label+'</span>' for label,colour in entries)+'</div>')


def history_panel(annual,start,end,unit):
    heading('01','Start with the recorded evidence','The baseline is an average of annual recorded totals, rather than the latest year or the largest delivery year.')
    fig=go.Figure(go.Bar(x=[str(y)+' · partial' if y in PARTIAL else str(y) for y in annual.year],y=annual.total,
        marker=dict(color=['#b48732' if y in PARTIAL else '#3f9294' if start<=y<=end else '#527fa5' for y in annual.year],pattern=dict(shape=['/' if y in PARTIAL else '' for y in annual.year])),
        customdata=annual[['projects','measurements']].to_numpy(),hovertemplate='%{x}<br>%{y:,.2f} '+unit+'<br>%{customdata[0]} projects; %{customdata[1]} measurements<extra></extra>'))
    draw(fig,'sc_history','Planting year',f'Recorded delivery ({unit})',380)
    legend([('Selected baseline','#3f9294'),('Other recorded years','#527fa5'),('2026 · partial','#b48732')])
    copy('Only years represented in the source record are shown. Unknown years and missing quantities are not filled with zero. When filtering planting types, a year with source records but no selected projects has a known zero selected total. Project area is gross recorded area, not necessarily newly created woodland.')


def scenario_plot(results,annual,anchor,unit,mode):
    heading('02','Compare possible delivery paths','The lines show what follows from the assumptions you choose. They are conditional calculations, not forecasts or statistical uncertainty intervals.')
    field='annual_delivery' if mode=='Annual delivery' else 'additional_delivery'
    fig=go.Figure()
    if field=='annual_delivery':
        hist=annual.loc[annual.year.ge(max(int(annual.year.min()),anchor-6))]
        # Separate bars keep partial data and missing years visibly distinct.
        fig.add_bar(x=hist.year,y=hist.total,marker=dict(color=['#b48732' if y in PARTIAL else '#24664f' for y in hist.year],pattern=dict(shape=['/' if y in PARTIAL else '' for y in hist.year])),name='Recorded delivery',hovertemplate='%{x}<br>%{y:,.2f} '+unit+' recorded<extra></extra>')
    for name,sub in results.groupby('scenario',sort=False):
        fig.add_trace(go.Scatter(x=sub.year,y=sub[field],name=name,mode='lines+markers',line=dict(color=COLOURS[name],width=3,dash='dot' if name=='Constant baseline' else 'dash'),marker=dict(size=6),hovertemplate=name+'<br>%{x}: %{y:,.2f} '+unit+'<extra></extra>'))
    fig.add_vline(x=anchor+.5,line_color='#91b269',line_dash='dot')
    fig.update_layout(showlegend=False)
    draw(fig,'sc_paths','Year',f'{mode} ({unit})',430)
    legend(([('Recorded delivery','#24664f'),('2026 · partial','#b48732')] if field=='annual_delivery' and 2026 in annual.year.values else [('Recorded delivery','#24664f')] if field=='annual_delivery' else [])+list(COLOURS.items()))
    copy(f'The dotted divider separates recorded years from scenario years, which start in {anchor+1}. The first scenario year uses the chosen starting rate; annual change is applied from the second year. The constant baseline uses the unadjusted baseline mean every year. Identical assumptions produce overlapping lines.')
    if field=='additional_delivery':copy('Additional delivery adds future scenario years only. It starts from zero, and is not added to historical totals that include partial-year records.')


def result_cards(results,reference,target,unit,rates):
    heading('03','Read the totals alongside the assumptions','These are additional recorded-delivery equivalents over the scenario period. They do not estimate surviving trees, habitat quality or benefits to residents.')
    cards=[]
    for name in ['Lower change','Central change','Higher change']:
        sub=results.loc[results.scenario.eq(name)];last=sub.iloc[-1];difference=last.additional_delivery-reference
        cards.append('<article class="sc-result'+(' sc-result-current' if name=='Central change' else '')+'" style="--sc-accent:'+COLOURS[name]+'"><div class="sc-result-label">'+name+'</div><div class="sc-result-value">'+display(last.additional_delivery,1)+' <span style="font-size:15px">'+unit+'</span></div><div class="sc-result-row"><span>Additional by '+str(target)+'</span><strong>'+f'{len(sub)} years'+'</strong></div><div class="sc-result-row"><span>Annual change</span><strong>'+f'{rates[name]:+.1f}%'+'</strong></div><div class="sc-result-row"><span>Difference from constant</span><strong>'+f'{difference:+,.1f} {unit}'+'</strong></div></article>')
    html('<div class="sc-result-grid">'+''.join(cards)+'</div>')
    fig=go.Figure(go.Bar(x=['Lower change','Central change','Higher change','Constant baseline'],
        y=[float(results.loc[results.scenario.eq(name),'additional_delivery'].iloc[-1]) for name in ['Lower change','Central change','Higher change','Constant baseline']],
        marker_color=[COLOURS[n] for n in ['Lower change','Central change','Higher change','Constant baseline']]))
    draw(fig,'sc_final_totals',None,f'Additional delivery by {target} ({unit})',350)


def sensitivity(base,first,horizon,factor,central,unit):
    heading('04','Which assumptions change the result most?','Test the central annual-change assumption alongside different starting delivery rates. These alternatives are chosen tests, not probabilities or confidence limits.')
    changes=sorted(set([max(-100,central-10),central,central+10]))
    factors=sorted(set([max(0,factor*.75),factor,factor*1.25]))
    rows=[]
    for q in factors:
        rows.append([calculate(base,first,horizon,g,q).additional_delivery.iloc[-1] for g in changes])
    fig=go.Figure(go.Heatmap(x=[f'{g:+.1f}%' for g in changes],y=[f'{q*100:.0f}% of baseline' for q in factors],z=rows,
        colorscale=[[0,'#f4e09d'],[.5,'#d299a0'],[1,'#613f78']],colorbar=dict(title=unit,thickness=12),
        hovertemplate='Annual change: %{x}<br>Starting rate: %{y}<br>%{z:,.1f} '+unit+' additional delivery<extra></extra>'))
    draw(fig,'sc_sensitivity','Annual change assumption','First-year delivery rate',370)
    note('A larger total can come from starting at a higher rate, sustaining delivery for longer, or assuming faster growth. The result alone cannot tell us whether the land, funding or staff needed to achieve it will be available.')


def spatial_context():
    heading('05','Where could future planting be considered?','Delivery scenarios ask how much might be recorded under chosen assumptions. Deciding where to plant requires a separate assessment of environmental opportunities, constraints and community priorities.')
    html('<div class="pa-illustration">'+picture('scenarios_spatial_transparent.png')+'<div><div class="pg-kicker">A SEPARATE SPATIAL QUESTION</div><h3>A bigger total does not choose a suitable site</h3><div class="pa-copy">Existing woodland, habitats, deprivation and catchments can help frame local questions. Their overlap does not automatically make land suitable for trees or confirm that communities would benefit.</div><div class="pa-copy">This artwork is illustrative. No calculated priority score, planting allocation or verified opportunity-area result is shown here.</div></div></div>')
    cards=[('ENVIRONMENT','Check what is already there','Protect habitats that need open ground, check site conditions and investigate what a planting proposal could connect.'),('COMMUNITIES','Understand local priorities','Use population and deprivation as area context, then investigate access, existing provision and residents’ views.'),('DELIVERY','Check what is feasible','Landowner agreement, land availability, funding and long-term care are needed before an apparent opportunity can become a deliverable project.')]
    html('<div class="pa-cards">'+''.join('<article class="pa-card"><div class="pa-card-label">'+label+'</div><div class="pa-card-number">'+f'{i:02d}'+'</div><h3>'+title+'</h3><div class="pa-copy">'+body+'</div></article>' for i,(label,title,body) in enumerate(cards,1))+'</div>')


def comparison_controls(data,prefix):
    years=sorted(data['Planting Year'].dropna().astype(int).unique().tolist())
    full=[y for y in years if y not in PARTIAL]
    if not full:return None
    left,right=st.columns(2,gap='large')
    with left:
        start=st.selectbox('Baseline starts',full,index=max(0,len(full)-3),key=prefix+'_start')
        end=st.selectbox('Baseline ends',full,index=len(full)-1,key=prefix+'_end')
    with right:
        horizon=st.slider('Future scenario years',1,20,5,key=prefix+'_horizon')
        growth=st.number_input('Annual delivery change (%)',min_value=-100.,max_value=100.,value=0.,step=5.,key=prefix+'_growth')
    copy('This tab has its own controls. 2026 is partial and excluded from the baseline; future delivery starts after the latest source year. The first future year equals the baseline mean, with annual change applied from year two.')
    return years,start,end,horizon,growth


def compare_types(data):
    heading('TYPE COMPARISON','Explore different planting types','Compare the recorded planting categories, including woodland, agroforestry, orchards and hedgerows where available. These categories describe planting forms, not individual tree species.')
    control=comparison_controls(data,'sct')
    if control is None:return
    years,start,end,horizon,growth=control
    measure=st.radio('Compare the same measure across types',list(MEASURES),horizontal=True,key='sct_measure')
    options=sorted({t for vals in data._types for t in vals})
    defaults=[t for t in ['Woodland','Agroforestry','Hedgerow','Orchard'] if t in options]
    selected=st.multiselect('Planting types to compare',options,default=defaults or options[:3],key='sct_types')
    if not selected:copy('Choose at least one planting type.');return
    field,unit=MEASURES[measure];rows=[];baselines=[]
    for name in selected:
        subset=data.loc[data._types.map(lambda vals:name in vals)]
        try:base,history=baseline_mean(annual_records(subset,years,field),start,end)
        except ValueError as error:st.info(name+': '+str(error));continue
        scenario=calculate(base,max(years)+1,horizon,growth).assign(planting_type=name,unit=unit)
        rows.append(scenario)
        baselines.append({'Planting type':name,'Baseline annual mean':base,'Projects in baseline':int(history.projects.sum()),'Available measurements':int(history.measurements.sum())})
    if not rows:return
    result=pd.concat(rows,ignore_index=True)
    palette=['#8765a3','#527fa5','#24664f','#91b269','#3f9294','#b26e52','#b48732']
    with st.container(key='pa_section_sct_curves'):
        st.subheader('Additional delivery by planting type')
        fig=go.Figure()
        for i,(name,part) in enumerate(result.groupby('planting_type',sort=False)):
            fig.add_scatter(x=part.year,y=part.additional_delivery,name=name,mode='lines+markers',line=dict(color=palette[i%len(palette)],width=3))
        fig.update_layout(showlegend=False)
        draw(fig,'sct_paths','Scenario year',f'Additional recorded delivery ({unit})',400)
        legend([(name,palette[i%len(palette)]) for i,name in enumerate(result.planting_type.unique())])
        last=result.groupby('planting_type',sort=False).tail(1)
        fig=go.Figure(go.Bar(x=last.additional_delivery,y=last.planting_type,orientation='h',marker_color=[palette[i%len(palette)] for i in range(len(last))]))
        draw(fig,'sct_totals',f'Additional delivery by {max(years)+horizon} ({unit})',None,max(330,40*len(last)+100))
        note('A mixed project can appear in more than one type comparison. These are overlapping views of whole projects, so totals across types must not be added together. A higher total can reflect more recorded delivery in the baseline, not greater ecological value.')
    with st.expander('Read the baseline behind each type'):
        for row in baselines:
            copy(f'{row["Planting type"]}: {row["Baseline annual mean"]:,.1f} {unit}/year; {row["Projects in baseline"]:,} project records and {row["Available measurements"]:,} measured values across the baseline.')
    st.download_button('Download planting-type scenarios',result.to_csv(index=False).encode(),file_name='planting_type_scenarios.csv',mime='text/csv',key='sct_download')


def scenarios(all_projects,mapped=None):
    st.html(HOME_STYLE+STYLE)
    try:
        from shared_typography import apply_page_typography
    except ImportError:pass
    else:apply_page_typography()
    links=''.join('<a class="ffc-nav'+(' ffc-active' if page=='Projections' else '')+'" href="'+page_link(page)+'" target="_self">'+escape(label)+'</a>' for label,page in NAVIGATION)
    html('<aside id="ffc-sidebar"><a class="ffc-brand" href="'+page_link('Home')+'" target="_self"><span class="ffc-brand-mark"></span><strong>FOREST FOR<br>CORNWALL</strong><small>EXPLORER</small></a><nav>'+links+'</nav></aside>')
    with st.container(key='scenarios_design'):
        html('<div class="pa-crumb">Forest for Cornwall &nbsp; › &nbsp; Scenarios</div><section class="pa-hero"><div><div class="pg-kicker">TREES. PEOPLE. THRIVING PLACES.</div><h1>Test possible<br>futures</h1><div class="pa-copy">Choose a recorded baseline and explore how different delivery assumptions change future totals. These are scenarios, not forecasts.</div></div>'+picture('scenarios_future_hero.png','pa-hero-art')+'</section>')
        try:data=prepare(all_projects)
        except ValueError as error:st.error(str(error));return
        delivery_tab,type_tab=st.tabs(['Delivery scenarios','Compare planting types'])
        with delivery_tab:delivery_scenarios(data)
        with type_tab:compare_types(data)


def delivery_scenarios(data):
    years=sorted(data['Planting Year'].dropna().astype(int).unique().tolist())
    full=[y for y in years if y not in PARTIAL]
    if not full:st.info('A recorded baseline outside the partial year is needed before a scenario can be calculated.');return
    anchor=max(years)
    with st.container(key='pa_section_sc_controls'):
        heading('SETUP','Choose a baseline and assumptions','Change one delivery measure at a time so trees, hectares and hedgerow metres remain separate.')
        left,right=st.columns(2,gap='large')
        with left:
            measure=st.radio('Delivery measure',list(MEASURES),horizontal=True,key='sc_measure')
            chosen_types=st.multiselect('Planting types (leave empty for all)',sorted({t for vals in data._types for t in vals}),key='sc_types')
            start=st.selectbox('Baseline starts',full,index=max(0,len(full)-3),key='sc_start')
            end=st.selectbox('Baseline ends',full,index=len(full)-1,key='sc_end')
            horizon=st.slider('Future scenario years',1,20,5,key='sc_horizon')
        with right:
            factor=st.slider('First-year delivery (% of baseline mean)',0,200,100,10,key='sc_factor')/100
            low=st.number_input('Lower annual change (%)',min_value=-100.,max_value=100.,value=-10.,step=5.,key='sc_low')
            central=st.number_input('Central annual change (%)',min_value=-100.,max_value=100.,value=0.,step=5.,key='sc_central')
            high=st.number_input('Higher annual change (%)',min_value=-100.,max_value=100.,value=10.,step=5.,key='sc_high')
        note('2026 is partial and is excluded from all baseline choices. Its recorded delivery remains visible in the history chart. “Complete-year baseline” refers to the reporting period, not proof that every planting quantity is complete.')
        copy('A project listing several selected planting types is included once. These controls select whole project records; they do not divide a mixed project’s trees or area between its planting labels.')
    if not low<=central<=high:st.info('Keep the lower change no greater than the central change, and the central change no greater than the higher change.');return
    selected=data.loc[data._types.map(lambda vals:bool(set(vals)&set(chosen_types)))].copy() if chosen_types else data.copy()
    field,unit=MEASURES[measure]
    annual=annual_records(selected,years,field)
    try:base,baseline=baseline_mean(annual,start,end)
    except ValueError as error:st.info(str(error));return
    if base==0:note('The selected baseline total is zero. Percentage growth applied to a zero starting rate remains zero; choose another baseline or planting selection to explore positive delivery.')
    target=anchor+horizon
    rates={'Lower change':low,'Central change':central,'Higher change':high,'Constant baseline':0.}
    results=pd.concat([calculate(base,anchor+1,horizon,growth,1. if name=='Constant baseline' else factor).assign(scenario=name) for name,growth in rates.items()],ignore_index=True)
    reference=base*horizon
    figures([('Baseline annual mean',display(base,1)+' '+unit),('First scenario year',str(anchor+1)),('Target year',str(target)),('Selected dated projects',f'{selected["Planting Year"].notna().sum():,}')])
    copy(f'{len(selected):,} of {len(data):,} project records match the type selection; {selected["Planting Year"].isna().sum():,} are undated and excluded from annual totals. Starting scenario delivery is {base*factor:,.1f} {unit} per year. Amounts can be fractional because this is a rate-based calculation, not a list of planned projects.')
    with st.container(key='pa_section_sc_history'):history_panel(annual,start,end,unit)
    with st.container(key='pa_section_sc_paths'):
        mode=st.radio('Scenario view',['Annual delivery','Additional delivery since scenario start'],horizontal=True,key='sc_view')
        scenario_plot(results,annual,anchor,unit,mode)
    with st.container(key='pa_section_sc_results'):result_cards(results,reference,target,unit,rates)
    with st.container(key='pa_section_sc_sensitivity'):sensitivity(base,anchor+1,horizon,factor,central,unit)
    with st.container(key='pa_section_sc_spatial'):spatial_context()
    with st.container(key='pa_section_sc_methods'):
        heading('06','Calculations, coverage and downloads','Keep the assumptions with the results so another user can understand and reproduce the scenario.')
        with st.expander('How the calculation works'):
            st.latex(r'B=\frac{1}{n}\sum_{y=a}^{b}D_y,\qquad F_t=Bq(1+g/100)^{t-1},\qquad A_T=\sum_{t=1}^{T}F_t')
            copy('B is the mean annual recorded delivery over every baseline year. q is the starting-rate multiplier, g is the assumed annual percentage change, and t starts at one in the first future year. F is annual future delivery; A is additional delivery across future years only. The constant comparison fixes q=1 and g=0.')
            copy('The source period must contain every year in the selected baseline. Years missing from the whole source record are not treated as zero. Within a known source year, no selected projects gives a zero selected total; projects with no valid measure give an unknown total and cannot form that measure’s baseline.')
            copy('No survival, growth of individual trees, land availability, funding, capacity, permanence or carbon model is included. These calculations cannot establish progress towards net zero, woodland cover, habitat connectivity or realised community benefits.')
        with st.expander('Baseline measurement coverage'):
            for row in baseline.itertuples():
                copy(f'{row.year}: {row.total:,.2f} {unit}, {row.projects:,} selected projects, {row.measurements:,} available measurements'+(f' ({row.coverage_pct:.1f}% coverage).' if pd.notna(row.coverage_pct) else '; no selected projects.'))
            copy('Valid recorded zeros are included. Missing measurements are excluded from the recorded sums, so incomplete coverage can understate delivery. No unknown quantities are estimated.')
        settings={'model':'conditional compound delivery','measure':measure,'unit':unit,'baseline_start':start,'baseline_end':end,'baseline_mean':base,'first_future_year':anchor+1,'horizon':horizon,'target_year':target,'starting_rate_multiplier':factor,'annual_changes_pct':rates,'selected_planting_types':chosen_types,'partial_years_excluded_from_baseline':sorted(PARTIAL),'confidence_intervals':False}
        st.download_button('Download scenario results',results.assign(unit=unit).to_csv(index=False).encode(),file_name='scenario_results.csv',mime='text/csv',key='sc_download_results')
        st.download_button('Download assumptions',json.dumps(settings,indent=2),file_name='scenario_assumptions.json',mime='application/json',key='sc_download_assumptions')
        st.download_button('Download baseline and coverage',baseline.to_csv(index=False).encode(),file_name='scenario_baseline.csv',mime='text/csv',key='sc_download_baseline')
    html('<section class="pa-footer">'+picture('scenarios_landscape_footer.png')+'<div><h2>Use the result to ask better questions</h2><div class="pa-copy">What would need to change to sustain this delivery rate, and where could planting be appropriate? Read the scenario alongside the environmental and community evidence.</div><div class="pa-links"><a href="'+page_link('Nature Recovery')+'" target="_self">Nature Recovery</a><a href="'+page_link('People & Access')+'" target="_self">People & Access</a></div></div></section>')
