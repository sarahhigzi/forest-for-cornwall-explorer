# This is the file I run to open the Forest for Cornwall Explorer.
# It sets up the Streamlit app and decides which page to show when
# someone moves around the dashboard.

from pathlib import Path
import base64
import importlib
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
st.set_page_config(page_title='Forest for Cornwall Explorer',layout='wide',initial_sidebar_state='collapsed')
requested_page = st.query_params.get('page','Home')

# Pages with complete layouts run before the legacy navigation and styles.
if requested_page in {'Landscape','Water','Nature Recovery','People & Access','Community','Clustering','Projections','Scenarios','Climate','About & Methods','Methods'}:
    from data import load_all_projects,load_map_projects
    if requested_page in {'About & Methods','Methods'}:
        from methods_page import methods as render
    elif requested_page == 'Climate':
        from climate_page import climate as render
    elif requested_page in {'Projections','Scenarios'}:
        from scenarios_page import scenarios as render
    elif requested_page == 'Clustering':
        from clustering_page import clustering as render
    elif requested_page == 'Community':
        from community_page import community as render
    elif requested_page == 'People & Access':
        from people_page import people as render
    elif requested_page == 'Water':
        from water_page import water as render
    elif requested_page == 'Nature Recovery':
        from nature_page import nature as render
    else:
        from landscape_page import landscape as render
    try:
        all_projects=load_all_projects()
        mapped=load_map_projects()
    except (FileNotFoundError,ValueError) as exc:
        st.error(str(exc));st.stop()
    render(all_projects,mapped)
    st.stop()

if requested_page in {'Delivery','Delivery & Distribution'}:
    from delivery_page import delivery
    delivery()
    st.stop()

from shared_typography import apply_page_typography
if requested_page in {'Home','Explore','Progress'}:
    apply_page_typography()

if requested_page == 'Progress':
    from progress_page import progress,load_progress_records
    try:
        records=load_progress_records()
    except (FileNotFoundError,ValueError) as exc:
        st.error(str(exc));st.stop()
    progress(records)
    apply_page_typography()
    st.stop()

if requested_page in {'Home','Explore'}:
    from home_page import HOME_STYLE
    st.html(HOME_STYLE)
    if requested_page == 'Explore':
        from explore_page import explore,STYLE,EXTRA_STYLE
        st.html(STYLE+EXTRA_STYLE)
        render=explore
    else:
        from home_page import home
        render=home
    from data import load_all_projects,load_map_projects
    try:
        all_projects=load_all_projects()
        mapped=load_map_projects()
    except (FileNotFoundError,ValueError) as exc:
        st.error(str(exc));st.stop()
    render(all_projects,mapped)
    apply_page_typography()
    st.stop()

# Keep the existing page system for the other sections.
from pages import PAGES
from ui import navigation
from data import load_all_projects,load_map_projects

css=''
for filename in ['styles.css','explore_style.css','landscape_style.css','home_style.css']:
    path=APP_DIR/filename
    if path.is_file():
        css+='\n'+path.read_text(encoding='utf-8')
photo=APP_DIR/'assets/images/cornwall_coast.png'
if not photo.is_file():
    photo=APP_DIR/'assets/cornwall_coast.png'
image_value=('url(data:image/png;base64,'+base64.b64encode(photo.read_bytes()).decode()+')') if photo.is_file() else 'none'
st.html('<style>'+css.replace('__HERO_IMAGE__',image_value)+'</style>')

for page_name,module_name,function_name in [('Explore','explore_page','explore'),('Landscape','landscape_page','landscape'),('Progress','progress_page','progress'),('Water','water_page','water'),('Nature Recovery','nature_page','nature')]:
    if (APP_DIR/(module_name+'.py')).is_file():
        module=importlib.import_module(module_name)
        PAGES[page_name]=getattr(module,function_name)

from home_page import home
from future_page import projections,clustering
from delivery_page import delivery
PAGES.update({'Home':home,'Projections':projections,'Clustering':clustering,'Delivery & Distribution':delivery})

if requested_page not in PAGES:
    st.query_params['page']='Home'
    st.rerun()
navigation(requested_page,list(PAGES))
from page_guidance import render_page_guidance
render_page_guidance(requested_page)
summary=APP_DIR/'summary_cards.css'
if summary.is_file():
    st.html('<style>'+summary.read_text(encoding='utf-8')+'</style>')
if requested_page in {'Delivery & Distribution','Projections','Clustering'}:
    PAGES[requested_page]()
    st.stop()
try:
    all_projects=load_all_projects()
    mapped=load_map_projects()
except (FileNotFoundError,ValueError) as exc:
    st.error(str(exc));st.stop()
PAGES[requested_page](all_projects,mapped)
