# This file builds the Climate page. It explains how tree planting fits
# into the wider climate picture and what the planting records can tell
# us when we talk about carbon.

from pathlib import Path
from html import escape
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from home_page import HOME_STYLE,NAVIGATION,page_link,image_tag
from people_page import STYLE as BASE_STYLE,html,copy,note,figures,draw,display
from scenarios_page import prepare,annual_records,MEASURES

APP=Path(__file__).resolve().parent
PALETTE=['#8765a3','#527fa5','#24664f','#91b269','#3f9294','#b26e52','#b48732']
SOURCES={
 'Council canopy ambition':'https://www.cornwall.gov.uk/council-news/environment-culture-and-planning/forest-for-cornwall-celebrates-two-million-trees-milestone-and-government-funding-boost/',
 'Woodland Carbon Code overview':'https://www.gov.uk/guidance/the-woodland-carbon-code-scheme-for-buyers-and-landowners',
 'Woodland Carbon Code accounting guidance':'https://www.woodlandcarboncode.org.uk/3-carbon-sequestration',
 'Forest Research: urban forests':'https://www.forestresearch.gov.uk/climate-change/advice/urban-forests/',
 'Forest Research: flooding':'https://www.forestresearch.gov.uk/climate-change/risks/flooding/'}
STYLE=BASE_STYLE.replace('people_design','climate_design')+'''<style>
.st-key-climate_design .pa-hero{grid-template-columns:.9fr 1.3fr;min-height:430px;}
.st-key-climate_design .pa-hero-art{height:460px;width:100%;object-fit:contain;}
.cc-ambition{background:#e3ece5;border:1px solid #ccd9cc;border-radius:18px;padding:22px;margin:18px 0;}
.cc-ambition small{color:#387f78;font:700 12px Arial;letter-spacing:.1em;}
.cc-ambition strong{display:block;color:#153d32;font:700 30px/1.2 Arial;margin:12px 0;}
.cc-status{display:inline-block;border-radius:20px;background:#ece7f2;color:#74588a;padding:7px 12px;font:700 12px Arial;margin-bottom:12px;}
.cc-links{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0;}
.cc-links a{display:block;background:#e3ece5;padding:10px 16px;border-radius:24px;color:#153d32!important;text-decoration:none;font:700 13px Arial;}
@media(max-width:850px){.st-key-climate_design .pa-hero{grid-template-columns:1fr;}.st-key-climate_design .pa-hero-art{height:auto;max-height:360px;}}
</style>'''


def picture(name,css=''):
    p=APP/'assets/images'/name
    return image_tag(p if p.is_file() else None,alt='Illustrative Cornish landscape, not measured climate outcomes',css_class=css,lazy='hero' not in css)


def heading(n,title,description):
    html('<div class="pg-kicker">'+n+' · CLIMATE CONTEXT</div><h2>'+escape(title)+'</h2>')
    copy(description)


def cards(entries):
    html('<div class="pa-cards">'+''.join('<article class="pa-card"><div class="pa-card-label">'+label+'</div><div class="pa-card-number">'+f'{i:02d}'+'</div><h3>'+title+'</h3><div class="pa-copy">'+body+'</div></article>' for i,(label,title,body) in enumerate(entries,1))+'</div>')


def climate(all_projects,mapped=None):
    st.html(HOME_STYLE+STYLE)
    try:
        from shared_typography import apply_page_typography
    except ImportError:pass
    else:apply_page_typography()
    links=''.join('<a class="ffc-nav'+(' ffc-active' if page=='Climate' else '')+'" href="'+page_link(page)+'" target="_self">'+escape(label)+'</a>' for label,page in NAVIGATION)
    html('<aside id="ffc-sidebar"><a class="ffc-brand" href="'+page_link('Home')+'" target="_self"><span class="ffc-brand-mark"></span><strong>FOREST FOR<br>CORNWALL</strong><small>EXPLORER</small></a><nav>'+links+'</nav></aside>')
    with st.container(key='climate_design'):
        html('<div class="pa-crumb">Forest for Cornwall &nbsp; › &nbsp; Climate</div><section class="pa-hero"><div><div class="pg-kicker">TREES. PEOPLE. THRIVING PLACES.</div><h1>Planting in a<br>changing climate</h1><div class="pa-copy">Read recorded delivery alongside climate ambitions, and distinguish the amount planted from evidence of climate outcomes.</div></div>'+picture('climate_context_hero.png','pa-hero-art')+'</section>')
        try:data=prepare(all_projects)
        except ValueError as error:st.error(str(error));return
        with st.container(key='pa_section_cc_01'):
            heading('01','Put the ambition beside the right evidence','A policy target and a delivery total can use different definitions. Establish comparability before calculating a percentage of progress.')
            html('<div class="cc-ambition"><small>PROGRAMME AMBITION · POLICY CONTEXT</small><strong>8,000 hectares of new tree canopy by 2035</strong><div class="pa-copy">Cornwall Council states this ambition in its programme announcement, referring to the Grow Nature Action Plan.</div><a href="'+SOURCES['Council canopy ambition']+'" target="_blank" rel="noopener">Read the Council announcement</a></div>')
            note('The workbook’s gross project area is not a verified measurement of new canopy. This page therefore does not divide project hectares by 8,000 or present a target-completion gauge.')
            cards([('MITIGATION','Carbon removed and stored','Trees can contribute to carbon removal as they grow. The amount and timing depend on the woodland, site and management; a planting total alone is not a carbon estimate.'),('ADAPTATION','Living with changing conditions','Shade, evaporation and changes to water movement can help address heat and rainfall. Their effects depend on location, tree condition and the surrounding landscape.'),('RESILIENCE','Keep the trees thriving','Site suitability, species diversity and long-term care matter because trees themselves can face drought, flooding, pests and disease. Delivery needs to be followed by establishment and management.')])
            st.markdown('[Context: Forest Research on urban forests]('+SOURCES['Forest Research: urban forests']+') · [Flooding and tree resilience]('+SOURCES['Forest Research: flooding']+')')
        with st.container(key='pa_section_cc_02'):
            heading('02','What delivery is recorded?','Compare the original delivery units separately. These charts describe recorded activity, not tonnes of carbon removed or measured climate protection.')
            measure=st.radio('Delivery measure',list(MEASURES),horizontal=True,key='cc_measure')
            years=sorted(data['Planting Year'].dropna().astype(int).unique().tolist())
            chosen=st.multiselect('Planting years',years,default=years,format_func=lambda y:'2026 (partial)' if y==2026 else str(y),key='cc_years')
            partial=st.toggle('Include partial year (2026)',True,key='cc_partial')
            undated=st.checkbox('Include undated projects in summary totals',True,key='cc_undated')
            selected=data.loc[data['Planting Year'].isin(chosen)|(data['Planting Year'].isna()&undated)].copy()
            if not partial:selected=selected.loc[selected['Planting Year'].ne(2026)]
            if selected.empty:st.info('No records match this delivery selection. Adjust the filters.');return
            field,unit=MEASURES[measure]
            values=selected[field]
            figures([('Selected projects',f'{len(selected):,}'),('Recorded total',display(values.sum(min_count=1),1)+' '+unit),('Available measurements',f'{values.notna().sum():,}'),('Undated projects',f'{selected["Planting Year"].isna().sum():,}')])
            included_years=[y for y in chosen if partial or y!=2026]
            annual=annual_records(selected,included_years,field)
            if len(annual):
                fig=go.Figure(go.Bar(x=[str(y)+' · partial' if y==2026 else str(y) for y in annual.year],y=annual.total,
                    marker=dict(color=['#b48732' if y==2026 else PALETTE[i%len(PALETTE)] for i,y in enumerate(annual.year)],pattern=dict(shape=['/' if y==2026 else '' for y in annual.year])),
                    customdata=annual[['projects','measurements']].to_numpy(),hovertemplate='%{x}<br>%{y:,.2f} '+unit+'<br>%{customdata[0]} project records<br>%{customdata[1]} measured values<extra></extra>'))
                draw(fig,'cc_delivery_years','Planting year',f'Recorded {measure.lower()} ({unit})',390)
            copy('Summary totals follow the year and undated-record controls. The annual chart excludes undated projects. Missing measurements are omitted from sums; recorded zeros remain zero. Blank values do not establish an absence of planting.')
            if selected['Planting Year'].eq(2026).any():note('2026 is a partial reporting year. Its hatched bar is not a complete annual total and has not been annualised. The records describe planting dates, not when climate benefits were achieved.')
            st.subheader('How complete are the delivery measurements?')
            fields=[v[0] for v in MEASURES.values()]
            labels=list(MEASURES)
            coverage=[100*selected[f].notna().mean() for f in fields]
            fig=go.Figure(go.Bar(x=coverage,y=labels,orientation='h',marker_color=['#3f9294','#8765a3','#b48732'],
                customdata=[int(selected[f].notna().sum()) for f in fields],hovertemplate='%{y}<br>%{x:.1f}% with a valid measurement<br>%{customdata:,} records<extra></extra>'))
            fig.update_xaxes(range=[0,100],ticksuffix='%')
            draw(fig,'cc_coverage','Selected records with a valid value (%)',None,270)
            copy('Coverage includes valid zero values. A complete numeric field does not verify canopy area, tree survival or the accuracy of every entry; it shows whether a value is available for this comparison.')
            st.download_button('Download selected delivery evidence',selected.drop(columns=['_types']).to_csv(index=False).encode(),file_name='climate_delivery_evidence.csv',mime='text/csv',key='cc_delivery_csv')
        with st.container(key='pa_section_cc_03'):
            heading('03','What would a carbon estimate require?','Carbon storage is the amount held at a point in time. Carbon sequestration concerns removal over time. Neither can be read directly from the number planted.')
            html('<span class="cc-status">Carbon outcomes · not calculated</span>')
            cards([('SITE AND TREES','Describe the planting','Species or woodland type, establishment date, planted area and spacing help define a suitable model. A point coordinate or mixed project label is not enough on its own.'),('ESTABLISHMENT','Check what survived','Survival, growth and later management affect the carbon held. Follow-up observations are needed to assess how trees develop after delivery.'),('ACCOUNTING','Define the comparison','A carbon assessment must specify the time period, baseline and relevant sources of emissions or removals. It needs a recognised method with evidence supporting its assumptions.')])
            copy('The Woodland Carbon Code is the UK voluntary carbon standard for woodland creation. Its framework includes prediction, monitoring and independent validation and verification. Inclusion in Forest for Cornwall is not evidence that a project is registered, validated or has verified carbon units.')
            st.markdown('[Woodland Carbon Code overview]('+SOURCES['Woodland Carbon Code overview']+') · [Carbon accounting guidance]('+SOURCES['Woodland Carbon Code accounting guidance']+')')
            with st.expander('Understand the quantities and equations'):
                st.latex(r'\Delta C=C_{t_2}-C_{t_1},\qquad \text{Average stock change per year}=\frac{\Delta C}{t_2-t_1}')
                copy('C is a carbon stock measured in a consistent carbon unit. The change between two dates describes a stock difference; dividing by the elapsed years gives an average stock-change rate. This simplified definition is not a full carbon-credit calculation and is not applied to these delivery records.')
                st.latex(r'\text{Comparable target progress (\%)}=100\times\frac{\text{Verified additional canopy area}}{\text{Target additional canopy area}}')
                copy('The numerator and target must share the same area definition, boundary, reference period and treatment of overlap. The workbook’s gross project area does not supply a verified numerator, so this equation is explanatory only.')
                st.latex(r'\text{Measurement coverage (\%)}=100\times\frac{\text{Selected records with a valid value}}{\text{All selected records}}')
                copy('This is the coverage measure used in the chart. It assesses availability, not field verification or completeness of climate outcomes.')
        with st.container(key='pa_section_cc_image'):
            html('<div class="pa-illustration">'+picture('climate_woodland_context.png')+'<div><div class="pg-kicker">FROM DELIVERY TO OUTCOMES</div><h3>Planting is the beginning of the evidence</h3><div class="pa-copy">The record tells us what was reported at delivery. Later surveys could show whether trees established, how canopy changed and whether the planting is helping with a local climate concern.</div><div class="pa-copy">A large delivery total and a strong climate outcome are different questions. Keeping that distinction visible helps the council decide what to monitor next.</div></div></div>')
        with st.container(key='pa_section_cc_04'):
            heading('04','Bring the wider evidence together','Use the other pages to explore the conditions around planting. These comparisons can frame monitoring questions, without treating proximity or delivery as measured climate benefit.')
            cards([('WATER','Investigate the catchment','Examine planting position alongside soils, drainage and land management. Water-flow or water-quality observations would be needed to evaluate water-related outcomes.'),('PEOPLE','Understand who could benefit','Consider nearby population and existing provision, then investigate access, use and residents’ experiences. Nearby planting alone does not establish that people receive shade or other benefits.'),('SCENARIOS','Test delivery assumptions','Explore conditional future quantities while keeping survival, carbon and land availability separate. Scenario totals are not forecasts of climate mitigation.')])
            html('<div class="cc-links">'+''.join('<a href="'+page_link(page)+'" target="_self">'+label+'</a>' for label,page in [('Water','Water'),('People & Access','People & Access'),('Scenarios','Projections'),('Nature Recovery','Nature Recovery')])+'</div>')
        with st.container(key='pa_section_cc_sources'):
            heading('05','Sources and interpretation','Policy context and general mechanisms come from the official sources below. Dashboard totals come from the supplied audited project records.')
            for name,url in SOURCES.items():st.markdown('['+name+']('+url+')')
            copy('Sources checked 8 December 2026. The Council announcement can cover a different reporting date or scope from the workbook. Its programme figures are not substituted for the dataset totals. This page does not assess current tree condition, accredited carbon status, verified canopy growth or progress towards organisational or Cornwall-wide net zero.')
        html('<section class="pa-footer">'+picture('climate_coastal_canopy_header.png')+'<div><h2>Plan for the life of the planting</h2><div class="pa-copy">Use delivery records to locate activity, and plan the follow-up evidence needed to understand establishment and longer-term outcomes.</div><div class="pa-links"><a href="'+page_link('Projections')+'" target="_self">Explore scenarios</a><a href="'+page_link('About & Methods')+'" target="_self">Methods and data</a></div></div></section>')
