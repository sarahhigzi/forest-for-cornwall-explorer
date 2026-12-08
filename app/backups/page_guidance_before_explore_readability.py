"""Short page introductions and interpretation notes for the Explorer."""
import streamlit as st

GUIDES={
'Home':(
    'Start here to understand the planting record and choose a question to explore.',
    'The headline figures summarise recorded delivery. Projects without usable coordinates can contribute to totals even though they cannot appear on the map.',
    ['Explore opens the project map. Progress and Delivery & Distribution compare recorded activity. Landscape, Water and People & Access add geographic context.',
     'Trees, gross project area and hedgerow length are separate measurements. Project area is not measured canopy gain.']),
'Explore':(
    'Find individual planting projects and see how their locations relate to catchments and other map layers.',
    'Use the filters to narrow the visible projects. Type a project ID in the searchable selector above the map, choose a suggestion, or click a marker. The information card describes the selected record.',
    ['Each marker is a recorded project location, not the shape or extent of the planted site. Selecting a project focuses the map; it does not remove other filtered projects.',
     'The layer selector adds geographic context. Changing a layer does not establish ecological benefit, public access or planting suitability.',
     'A project can list several planting types or funding sources. Not recorded identifies unavailable information and does not mean No.']),
'Progress':(
    'Compare how much planting activity is recorded and how delivery varies over time.',
    'Read trees, project area, hedgerow length and project counts separately. Use the planting-type and funding views to explore the mix of recorded activity.',
    ['Annual charts omit projects without a recorded planting year. The latest year may be incomplete, so compare it cautiously with full years.',
     'Categories can overlap when a project lists more than one type or funding source. Funding labels describe support, not amounts of money invested.']),
'Landscape':(
    'Explore how planting locations sit within the wider woodland and priority-habitat landscape.',
    'Distance indicators measure straight-line separation from project points to mapped features. The combined view identifies projects near both woodland and priority habitat.',
    ['Shorter distance can help identify landscape relationships to investigate, but it does not demonstrate an ecological corridor or an improvement caused by planting.',
     'Project points do not supply planting footprints, species, survival or wildlife movement. These are needed for stronger connectivity or impact conclusions.']),
'Water':(
    'Explore recorded planting across catchments and inspect the projects associated with each area.',
    'Management, Operational and River waterbody select different catchment layers. Overview compares distribution; Catchment Explorer lets you inspect a selected catchment. The map and figures describe the current selection.',
    ['Catchments group land by drainage context. A planting point inside a catchment does not establish that planting improved river condition or reduced flooding.',
     'Project counts, trees, area and hedgerows are separate delivery measures. Only records with checked catchment assignments contribute to assigned catchment comparisons.',
     'Where shown, the 2022 classification describes the source waterbody context. A missing classification is not a poor water-quality rating. Some coastal labels are descriptive area labels rather than official source names.']),
'Nature Recovery':(
    'See whether recorded planting points lie inside or near mapped priority habitats.',
    'Use the year, planting-type, habitat relationship and distance filters to explore selected projects. Compare their locations with the habitat context and read the associated summaries.',
    ['Inside means a project point intersects a mapped habitat polygon. It does not describe the whole project footprint, habitat quality or a change caused by planting.',
     'Priority Habitats Inventory polygons describe mapped habitats. They are different from Nature Recovery opportunity areas or automatically suitable places to plant.']),
'People & Access':(
    'Investigate how recorded planting is distributed across communities with different population and deprivation characteristics.',
    'Use Overview, Deprivation and Population to compare local areas. Access & evidence contains population-proximity estimates, health deprivation context and the access analyses supported by verified sources.',
    ['LSOAs are statistical areas. Population and deprivation describe the area, not the circumstances of individual participants.',
     'Rates account for population size; counts show the amount of recorded activity. A nearby planting point is not proof of public access or a measured health benefit.',
     'Estimated residents near planting assume population is spread evenly within each LSOA. Overlapping project buffers are merged to avoid counting the same residential area repeatedly.']),
'Climate':(
    'Place recorded planting delivery in the context of climate action and resilience.',
    'The figures show delivered quantities that can support discussion of climate-related activity. Use Projections to explore conditional future delivery assumptions.',
    ['Recorded trees and project area are not verified carbon removals. Species, age, survival, management and baseline conditions would be needed for a carbon model.',
     'No reduction in flooding, urban heat or council emissions is established by the planting record alone.']),
'Community':(
    'Explore recorded school and community involvement in planting projects.',
    'Compare the involvement answers and recorded participation quantities to understand what the source documents about engagement.',
    ['Missing answers remain unknown and are not treated as No. Quantities such as volunteers or volunteer hours depend on what was recorded.',
     'Participation records are different from representative public consultation or evidence of changes in wellbeing.']),
'Opportunities':(
    'Explore where different kinds of environmental and community evidence may overlap.',
    'Use the existing context to identify questions or areas for further investigation, rather than treating the page as an approved planting plan.',
    ['An area without recorded projects is not automatically a gap in provision or a suitable planting site. Land ownership, access, habitat sensitivity and local knowledge also matter.',
     'Any future ranking needs agreed criteria, verified inputs and sensitivity testing.']),
'About & Methods':(
    'Understand the sources, calculations and limitations behind the Explorer.',
    'Use this page to check the distinction between recorded delivery, spatial context, model assumptions and evidence of impact.',
    ['Original source geometry is used for analytical area calculations where verified. Simplified boundaries are used for web-map display.',
     'Missing measurements are not invented, and recorded zeros are retained. Downloads should be interpreted with their measurement coverage and selection settings.']),
'Projections':(
    'Ask what future delivery would look like under explicit, adjustable assumptions.',
    'Choose the measures and baseline, then adjust starting delivery, annual change, delays or capacity limits. Compare annual and cumulative additional delivery, keeping units separate.',
    ['An incomplete latest year is excluded from the baseline by default and remains year-to-date evidence. It is not automatically annualised.',
     'Lower and higher comparisons are selected assumptions, not confidence intervals. These scenarios do not predict carbon removal, canopy gain, land availability or where planting will occur.']),
'Clustering':(
    'Discover concentrations of project locations or records with similar selected characteristics.',
    'Nearby project locations uses geographic density. Similar project characteristics groups comparable project records; Similar local areas gives each LSOA equal weight. Choose variables and settings, then compare the map, sizes and profiles.',
    ['Same-colour projects in characteristic-based groups can be far apart. Group descriptions show medians; individual records can differ.',
     'Group IDs are labels, not rankings. Grey points outside a density cluster are valid records that do not meet the selected local density rule.',
     'Changing filters, variables or parameters can change groups. Clusters do not establish habitat connectivity, planting success or site suitability.']),
'Delivery & Distribution':(
    'Answer the delivery questions: what was recorded, which projects and types contributed most, where activity occurred and how comparisons change with population or area.',
    'Use the shared year, planting-type and funding filters, then switch between Planting mix, Largest projects, Catchments, Delivery over time, Funding and types, and People and area rates.',
    ['All audited projects can contribute to delivery totals; maps and geographic rates use records with the required checked assignments. Their coverage is stated separately.',
     'Multi-type or multi-funding projects can contribute to several category links. Those category totals overlap and cannot be added as unique project totals.',
     'Projects per 10,000 residents use the fixed 2024 population. Projects per km² use original LSOA boundary areas. Neither is a participation or public-access measure.'])
}


def render_page_guidance(page):
    guide=GUIDES.get(page)
    if guide is None:return
    purpose,reading,limits=guide
    st.markdown('''<style>
.st-key-page_guidance_intro{margin:8px 0 18px;padding:14px 18px;background:#edf2e8;border-left:3px solid #91B79B;border-radius:0 9px 9px 0}
.st-key-page_guidance_intro p{font-family:var(--font,Arial,sans-serif);font-size:14px;line-height:1.65;color:#45614d;margin:0}
</style>''',unsafe_allow_html=True)
    with st.container(key='page_guidance_intro'):
        st.write(purpose)
    with st.expander('About this page · what it shows and how to read it'):
        st.write(reading)
        for item in limits:st.markdown('- '+item)
