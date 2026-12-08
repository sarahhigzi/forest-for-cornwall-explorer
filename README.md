# Forest for Cornwall Explorer

Forest for Cornwall Explorer is an interactive dashboard I built for my MSc dissertation in Applied Data Science and Modelling at the University of Exeter. The project was developed in collaboration with Forest for Cornwall and Cornwall Council.

I wanted to understand where tree planting has taken place across Cornwall and what we can learn by looking at it alongside information about the landscape and local communities. The Explorer brings that evidence together in maps and charts so users can look beyond countywide totals and ask more specific questions about individual places.

## Research question

**How is Forest for Cornwall planting distributed across Cornwall’s environmental and socioeconomic landscapes, and how can a spatial dashboard support the identification of future priorities?**

## What you can explore

| Section | What it shows |
| --- | --- |
| Explore | An interactive map of recorded planting projects, with filters and project details. |
| Delivery and Progress | How planting is distributed across Cornwall and how recorded delivery has changed over time, including tree counts, planted area and hedgerow length. |
| Landscape and Nature Recovery | Where projects sit in relation to existing woodland, hedgerows and priority habitats. |
| Water | How planting is distributed across management catchments, operational catchments and river waterbody catchments. |
| People and Access | How planting patterns vary alongside population, deprivation and rural or urban characteristics. |
| Community | What the records show about school and community involvement, including gaps in recording. |
| Clustering and Scenarios | Where recorded projects are concentrated and how future delivery might look under different assumptions. |
| Climate and Methods | The climate context, how the data was prepared and how to interpret the findings. |

## Data and methods

The starting dataset contains **1,371 unique planting projects**. Of these, **1,320 were eligible for spatial analysis** and **1,362 were eligible for year-based analysis**. The two totals differ because mapping requires usable coordinates, while grouping projects by year requires a recorded date.

I cleaned and checked the planting records in Python, then used GeoPandas to link project locations to environmental and socioeconomic datasets. These include Water Framework Directive catchments, the National Forest Inventory, the Priority Habitats Inventory, and small-area statistics on population, deprivation and rural or urban classification.

Missing categorical answers are shown as **Not recorded** where relevant. This keeps gaps in recording separate from a recorded **No**.

## Repository structure

| Path | Contents |
| --- | --- |
| `app/` | The Streamlit dashboard, page code, styling and images. |
| `src/` | Python scripts used to prepare data and carry out the analysis. |
| `data/raw/` | Source datasets. Files tracked through Git LFS are stored separately from the regular Git history. |
| `data/processed/` | Cleaned project records and prepared map layers, including files used by the dashboard. |
| `outputs/` | Analysis tables, summaries and data quality reports. |
| `.streamlit/` | Streamlit configuration. |

## Run the dashboard locally

The project was developed in Python using Conda, Streamlit and GeoPandas. Git LFS is needed to retrieve the raw datasets that are stored through LFS.

With Git LFS installed and access to the repository, run:

```bash
git lfs install
git clone https://github.com/sarahhigzi/forest-for-cornwall-explorer.git
cd forest-for-cornwall-explorer
git lfs pull
```

If you already have the project's `forest-cornwall` Conda environment set up, launch the app from the repository root:

```bash
conda activate forest-cornwall
python -m streamlit run app/app.py --server.port 8501
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

## How to read the results

Project locations are represented as points. A point indicates the recorded location of a project, while the full planting boundary may extend beyond it. Proximity to a habitat or community describes where a project sits and can help identify questions for further investigation. Actual habitat improvements, public access and community benefits require additional evidence.

The scenarios illustrate possible outcomes under stated assumptions. Use them to compare options and identify where further local evidence would help.

## Author

**Sarah Higzi**  
MSc Applied Data Science and Modelling  
University of Exeter
