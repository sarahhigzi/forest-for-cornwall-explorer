# This file builds the Methods page. It explains how the original
# records became maps and comparisons, where the data came from and
# what its limits are. It also shows how the dashboard could be evaluated.

from pathlib import Path
from html import escape
import json
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from home_page import HOME_STYLE,NAVIGATION,page_link,image_tag
from people_page import STYLE as BASE_STYLE,html,copy,note,figures,draw,display

APP=Path(__file__).resolve().parent
ROOT=APP.parent
QUESTION='How can spatial data analysis and interactive visualisation be used to evaluate the environmental and social distribution of Forest for Cornwall tree-planting projects and support evidence-based decision-making for future nature recovery and community benefit?'
STYLE=BASE_STYLE.replace('people_design','methods_design')+'''<style>
.st-key-methods_design .pa-hero{grid-template-columns:1.1fr 1fr;min-height:460px;}
.st-key-methods_design .pa-hero-art{height:490px;object-fit:contain;width:100%;}
.mt-question{border-left:4px solid #cddd79;padding:4px 0 4px 18px;margin:20px 0;color:#536354;font:14px/1.7 Arial;}
.mt-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin:20px 0;}
.mt-step{border:1px solid #dce2d2;border-top:4px solid var(--accent);border-radius:18px;background:#faf9f4;padding:22px;min-width:0;}
.mt-step-label{font:700 11px Arial;letter-spacing:.12em;color:var(--accent);margin-bottom:18px;}
.mt-step-title{font:700 20px/1.3 Arial;color:#153d32;margin-bottom:12px;}
.mt-badge{display:inline-block;font:12px/1.5 Arial;background:#e3ece5;border-radius:20px;padding:5px 10px;color:#387f78;}
.mt-badge-pending{background:#f2eadc;color:#9b772e;}
.mt-source{background:#faf9f4;border:1px solid #dce2d2;border-radius:16px;padding:20px;margin:14px 0;}
.mt-source-label{font:700 12px Arial;letter-spacing:.08em;color:#387f78;margin-bottom:10px;}
.mt-source-title{font:700 20px/1.4 Arial;color:#153d32;}
.mt-task{display:grid;grid-template-columns:45px 1fr;gap:16px;border-top:1px solid #dce2d2;padding:20px 0;}
.mt-task-number{width:36px;height:36px;border-radius:50%;background:#e3ece5;color:#387f78;display:grid;place-items:center;font:14px Arial;}
.mt-task strong{font:700 18px/1.4 Arial;color:#153d32;}
.mt-small{font:12px/1.6 Arial;color:#687363;}
@media(max-width:950px){.mt-grid{grid-template-columns:1fr;}}
@media(max-width:850px){.st-key-methods_design .pa-hero{grid-template-columns:1fr;}.st-key-methods_design .pa-hero-art{height:360px;}}
</style>'''

SOURCES=[
 ('Project delivery records','Forest for Cornwall planting workbook','Dates and reference periods recorded in the supplied workbook','Projects, trees, gross area, hedgerow length and involvement answers. Recorded project area is not verified canopy; participation answers are not measured benefits.'),
 ('Woodland','National Forest Inventory England','2024 source used in the project','Mapped woodland polygons support nearest-distance comparisons. Small trees, hedgerows and trees outside the woodland definition may be omitted.'),
 ('Habitats','Priority Habitats Inventory England','Prepared source snapshot; consult its metadata for survey and download dates','Intersections and distance refer to mapped habitats. Inventory coverage does not establish condition, recovery or suitability for new trees.'),
 ('Water','WFD catchments and waterbody context','Cycle 3 boundaries and prepared classification records','Point assignments identify management, operational and river-waterbody catchments. Membership does not measure flood or water-quality effects.'),
 ('Population and settlement','ONS LSOAs, population and rural–urban classification','LSOA boundaries 2021; population 2024; rural–urban classification 2021','Area population is not a participant count. Simplified display boundaries and uniform within-area population allocation limit proximity estimates.'),
 ('Deprivation','English Indices of Deprivation','2025 source used in the project','National deciles: 1 most deprived, 10 least deprived. Area-level indicators do not describe every resident or establish unfairness by themselves.'),
 ('Access and tree context','Paths, greenspace entrances and trees outside woodland','Availability depends on verified local inputs','Results should appear only when source configuration and preparation are complete. Nearby paths or greenspace do not prove access to a planting site.')]

TASKS=[
 ('Find a project','Locate a specified project and explain what its point represents.','Correct record located; distinguishes point from planting boundary.'),
 ('Compare places','Compare project distribution across two catchments or local areas.','Uses the correct measure and explains the denominator.'),
 ('Interpret missing information','Explain a Not recorded involvement answer and a zero-project area.','Does not interpret missing as No or zero as no trees.'),
 ('Read proximity','Explain a population-near-planting estimate.','Recognises straight-line proximity and uniform population assumptions; does not claim public access.'),
 ('Test clustering','Change distance or minimum points and interpret the new result.','Understands setting-dependent groups and avoids claims of ecological connectivity.'),
 ('Test a scenario','Change a baseline or annual-change assumption.','Identifies the assumptions, partial 2026 and the distinction between scenario and forecast.')]


def picture(name,css=''):
    p=APP/'assets/images'/name
    return image_tag(p if p.is_file() else None,alt='Illustrative spatial layers, not measured analysis results',css_class=css,lazy='hero' not in css)


def heading(n,title,description):
    html('<div class="pg-kicker">'+n+' · METHODS & EVIDENCE</div><h2>'+escape(title)+'</h2>')
    copy(description)


def counts(all_projects,mapped):
    dates=pd.to_numeric(all_projects.get('Planting Year',pd.Series(np.nan,index=all_projects.index)),errors='coerce')
    dates=dates.where(np.isfinite(dates)&dates.mod(1).eq(0))
    return [('Delivery records',f'{len(all_projects):,}'),('Mapped project records',f'{len(mapped):,}'),('Records with a year',f'{dates.notna().sum():,}'),('Records without a year',f'{dates.isna().sum():,}')]


def approach(all_projects,mapped):
    heading('01','A reproducible route from records to evidence','The analysis follows four questions: what was delivered, what surrounds it, how it relates to communities, and how the evidence can inform future discussion.')
    figures(counts(all_projects,mapped))
    copy('These figures come from the records loaded in the app. Spatial comparisons use the mapped set; delivery summaries can include records excluded from spatial analysis. Each page reports its filters and relevant measurement coverage.')
    methods=[('PREPARATION','Prepare the records','Keep one record per project, standardise fields and units, check coordinates and dates, and retain missing values and recorded zeros as different states.'),('SPATIAL JOINS','Assign points to areas','Compare each recorded point with mapped polygons to identify a containing area. Assignment is about the point, not the full planted footprint.'),('PROXIMITY','Measure nearby features','Measure straight-line distance to the nearest mapped woodland or habitat. The result depends on the source definition and the features included.'),('POPULATION','Estimate residents nearby','Merge project-point buffers before intersecting them with LSOAs. Allocate population by the fraction of each area covered, assuming uniform distribution.'),('CLUSTERING','Explore concentrations','DBSCAN uses projected coordinates and an explicit distance/minimum-point rule. Optional K-means compares standardised complete records by characteristics.'),('SCENARIOS','Test conditional futures','Average a continuous recorded baseline, then apply chosen delivery-rate assumptions. Keep different units separate and exclude partial 2026 from baselines.')]
    palette=['#83965a','#387f78','#b48732','#527fa5','#8765a3','#b26e52']
    html('<div class="mt-grid">'+''.join('<article class="mt-step" style="--accent:'+palette[i]+'"><div class="mt-step-label">'+f'{i+1:02d} · '+label+'</div><div class="mt-step-title">'+title+'</div><div class="pa-copy">'+body+'</div></article>' for i,(label,title,body) in enumerate(methods))+'</div>')
    with st.container(key='pa_section_mt_definitions'):
        heading('02','Read the definitions behind the indicators','These definitions explain the indicators used across the dashboard. They do not turn spatial relationships into causal effects.')
        with st.expander('Coordinate systems, point joins and distances'):
            copy('Projected British National Grid coordinates (EPSG:27700) are used for metre-based distance and buffer operations. Longitude/latitude (EPSG:4326) is used for web-map display. Display simplification is not a replacement for the original boundary geometry.')
            st.latex(r'd(p,H)=\min_{h\in H}\|p-h\|_2')
            copy('This is the shortest straight-line distance from recorded point p to a mapped feature in H. It is not a walking route. Zero distance alone should not substitute for a prepared inside/outside habitat flag; boundary treatment follows the relevant preparation script.')
        with st.expander('Population, deprivation and involvement denominators'):
            st.latex(r'\text{Projects per 10,000 residents}=10,000\frac{\sum_i C_i}{\sum_i P_i}')
            copy('Use the same eligible areas for project count C and population P; require a valid count and positive population. Add counts and populations before dividing. This measures distribution, not benefit per person.')
            st.latex(r'\widehat N(r)=\sum_i P_i\frac{A(L_i\cap B_r)}{A(L_i)}')
            copy('B is the union of buffers at radius r. Merging overlap avoids counting the same area repeatedly. Uniform population allocation can overestimate or underestimate residents near projects, particularly where homes are clustered.')
            st.latex(r'\text{Involvement among answered records}=100\frac{N_{Yes}}{N_{Yes}+N_{No}}')
            copy('Missing answers are excluded from this percentage and reported separately. A project involving both schools and communities must be counted once in a combined project total.')
        with st.expander('Clustering and sensitivity'):
            st.latex(r'N_{\varepsilon}(p)=\{q:\|q-p\|_2\leq\varepsilon\},\quad |N_{\varepsilon}(p)|\geq m')
            copy('A DBSCAN core point has at least m points in its distance neighbourhood, including itself. Chains of core points can form groups wider than epsilon. Unclustered points remain valid records. The page compares alternative distances with a fixed minimum; this is a limited sensitivity check, not a statistical hotspot-significance test.')
            copy('Optional K-means uses complete records and standardises varying selected numeric features to mean zero and unit variance. Groups need not be geographically close. Outliers, correlated variables and complete-case exclusion affect interpretation.')
        with st.expander('Scenario calculations and partial years'):
            st.latex(r'B=\frac{1}{n}\sum D_y,\quad F_t=Bq(1+g/100)^{t-1},\quad A_T=\sum_{t=1}^{T}F_t')
            copy('B is baseline annual delivery; q adjusts the first-year rate; g is assumed annual change. Additional delivery sums future years only. Every baseline year needs a recorded source period. Partial 2026 is excluded, with no annualisation. A verified empty type selection in an observed source year differs from a missing quantity.')
            copy('Scenarios do not model carbon removal, tree survival, funding or land capacity. Gross project area is not verified new canopy, so it cannot support a canopy-target progress percentage on its own.')


def sources_tab():
    heading('SOURCES','Know what each dataset represents','Source reference dates, download dates and processing dates are different. The descriptions below identify reference periods used in this project; consult the original source metadata and preparation outputs for exact snapshot dates.')
    for label,title,period,limit in SOURCES:
        html('<article class="mt-source"><div class="mt-source-label">'+label.upper()+'</div><div class="mt-source-title">'+title+'</div><div class="pa-copy">'+period+'</div><div class="pa-copy">'+limit+'</div></article>')
    with st.container(key='pa_section_mt_limits'):
        heading('LIMITS','What the evidence cannot establish','Recorded delivery, mapped context and realised outcomes are different forms of evidence.')
        note('Project points are not verified planting boundaries. The maps cannot establish tree survival, public access, wildlife movement or the views and wellbeing of participants. These require additional observations or engagement.')
        copy('Comparisons also depend on scale: a pattern across LSOAs can differ from a pattern across catchments. Population and deprivation describe areas, not individual residents. Sources from different dates should not be interpreted as a simultaneous survey.')
        copy('Planting labels and funding categories can overlap. Multi-label charts count projects under each relevant label; their bars should not be added together. Funding support is not the same as a measured investment amount. Recorded zeros remain zero, and unknown answers remain unknown.')


def workflow_tab():
    heading('WORKFLOW','From source files to interpretation','These stages describe the current implementation. Availability below is checked in this app’s files; it is not a claim that a dissertation chapter or external validation has been completed.')
    stages=[('Data foundations','Audited delivery records and eligibility checks.','data/processed/planting_all_audited.csv'),('Delivery analysis','Recorded years, measures, types and funding support.','outputs/progress_analysis/by_year_cumulative.csv'),('Landscape and water','Prepared woodland, habitat and catchment context.','outputs/waterbody_classification/planting_with_waterbody_classification.csv'),('People and access','Area comparisons and exploratory population proximity.','outputs/people_access/people_access_analysis_report.json'),('Community','School/community answers and recorded quantities.','outputs/participation_profiles/participation_profiles_report.json'),('Clustering','Interactive spatial and characteristic groups.','app/clustering_page.py'),('Scenarios','Conditional delivery assumptions and comparisons.','app/scenarios_page.py'),('Climate context','Policy context and limits of canopy/carbon interpretation.','app/climate_page.py'),('App evaluation','Task-based user evaluation and feedback synthesis.',None)]
    for i,(title,description,relative) in enumerate(stages,1):
        present=bool(relative and (ROOT/relative).is_file())
        status='Output or implementation detected' if present else 'User evaluation not established here' if relative is None else 'Referenced file not detected here'
        html('<div class="mt-task"><div class="mt-task-number">'+str(i)+'</div><div><strong>'+title+'</strong><div class="pa-copy">'+description+'</div><span class="mt-badge'+('' if present else ' mt-badge-pending')+'">'+status+'</span></div></div>')
    with st.expander('Prepared reports available for review'):
        paths=['app_data/app_project_data_report.json','app_data/app_lsoa_layer_report.json','landscape_communities/landscape_communities_report.json','people_access/people_access_analysis_report.json']
        for relative in paths:
            p=ROOT/'outputs'/relative
            if p.is_file():
                report=json.loads(p.read_text());checks=report.get('checks',{})
                copy(relative+': '+str(len(checks))+' recorded checks; '+str(sum(v is True for v in checks.values()))+' explicitly true. Report existence and recorded checks do not verify that every current display is correct.')
            else:copy(relative+': not detected in this installation.')


def evaluation_tab():
    heading('EVALUATION','Test understanding as well as navigation','The following is an evaluation plan, not completed participant evidence. Software checks on sample records do not establish that council users understand the indicators or find the app useful.')
    for i,(task,description,success) in enumerate(TASKS,1):
        html('<div class="mt-task"><div class="mt-task-number">'+str(i)+'</div><div><strong>'+task+'</strong><div class="pa-copy">'+description+'</div><div class="mt-small">Look for: '+success+'</div></div></div>')
    with st.container(key='pa_section_mt_evaluation'):
        heading('MEASURES','Record what happened','Use consistent tasks and preserve the distinction between technical accuracy, usability and interpretation.')
        copy('For each task, record completion, time, help requested, misunderstandings and feedback. Ask users to explain the result in their own words, then compare that explanation with the indicator definition. Review displayed totals and exports against the underlying calculations separately.')
        copy('Before claiming evaluation findings, document who took part, how they were recruited, consent arrangements, task conditions and how feedback was analysed. Report the sample and limitations. No responses or evaluation scores are fabricated here.')
        st.download_button('Download blank evaluation task sheet',pd.DataFrame([{'task':t,'instruction':d,'success_criterion':s,'completed':'','time_seconds':'','help_requested':'','interpretation_notes':'','feedback':''} for t,d,s in TASKS]).to_csv(index=False).encode(),file_name='dashboard_evaluation_tasks.csv',mime='text/csv',key='mt_eval_csv')


def methods(all_projects,mapped):
    st.html(HOME_STYLE+STYLE)
    try:
        from shared_typography import apply_page_typography
    except ImportError:pass
    else:apply_page_typography()
    nav=''.join('<a class="ffc-nav'+(' ffc-active' if page=='About & Methods' else '')+'" href="'+page_link(page)+'" target="_self">'+escape(label)+'</a>' for label,page in NAVIGATION)
    html('<aside id="ffc-sidebar"><a class="ffc-brand" href="'+page_link('Home')+'" target="_self"><span class="ffc-brand-mark"></span><strong>FOREST FOR<br>CORNWALL</strong><small>EXPLORER</small></a><nav>'+nav+'</nav></aside>')
    with st.container(key='methods_design'):
        html('<div class="pa-crumb">Forest for Cornwall &nbsp; › &nbsp; Methods</div><section class="pa-hero"><div><div class="pg-kicker">TREES. PEOPLE. THRIVING PLACES.</div><h1>Behind<br>the evidence</h1><div class="pa-copy">Understand how the records become maps and comparisons, what the results can establish and how the dashboard can be evaluated.</div><div class="mt-question"><strong>Research question</strong><br>'+escape(QUESTION)+'</div></div>'+picture('methods_layers_transparent.png','pa-hero-art')+'</section>')
        a,b,c,d=st.tabs(['Methods','Sources & limitations','Research workflow','App evaluation'])
        with a:approach(all_projects,mapped)
        with b:sources_tab()
        with c:workflow_tab()
        with d:evaluation_tab()
        with st.container(key='pa_section_mt_downloads'):
            heading('DOCUMENTATION','Take the definitions with the evidence','Downloads below are generated from this page. Each analysis page also provides its own record or settings downloads where implemented.')
            documentation='# Forest for Cornwall Explorer — Methods\n\n'+QUESTION+'\n\nResearch: Sarah Higzi, MSc Applied Data Science and Modelling, University of Exeter.\n\n'+ '\n\n'.join(title+'\n'+period+'\n'+limit for _,title,period,limit in SOURCES)+'\n\nKey limits: project points are not planting boundaries; proximity is not access, connectivity or benefit. Missing is not zero or No. 2026 is partial and excluded from scenario baselines. User evaluation remains a plan until participant evidence is collected.\n'
            st.download_button('Download methods and source notes (Markdown)',documentation,file_name='methods_and_sources.md',mime='text/markdown',key='mt_doc')
            st.download_button('Download source definitions (CSV)',pd.DataFrame(SOURCES,columns=['theme','source','reference_period','interpretation']).to_csv(index=False).encode(),file_name='source_definitions.csv',mime='text/csv',key='mt_sources_csv')
            manifest={'record_counts':dict(counts(all_projects,mapped)),'partial_year':2026,'distance_crs':'EPSG:27700','display_crs':'EPSG:4326','evaluation_status':'Plan only; no participant findings established by this page','note':'Source reference periods and definitions appear in the source CSV. This is not a complete software environment lockfile or source provenance manifest.'}
            st.download_button('Download method assumptions (JSON)',json.dumps(manifest,indent=2),file_name='method_assumptions.json',mime='application/json',key='mt_json')
        html('<section class="pa-footer">'+picture('methods_landscape_context_photo.png')+'<div><h2>Make the limits part of the evidence</h2><div class="pa-copy">A useful dashboard makes both its findings and their boundaries understandable. Read the assumptions alongside every comparison and use local evidence to investigate the questions that remain.</div><div class="pa-links"><a href="'+page_link('Explore')+'" target="_self">Explore the records</a><a href="'+page_link('Projections')+'" target="_self">Test scenarios</a></div></div></section>')
