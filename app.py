import numpy as np
import pandas as pd
import geopandas as gpd
import os
import psycopg
from sqlalchemy import create_engine
import pygris

import plotly.express as px
import plotly.figure_factory as ff

import dash
from dash import dcc, html, Dash
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc
import dash_ag_grid as dag
import zipfile
import dotenv


# # Vision for Project
# what i want:
# - step 1: locations
#     - input: zip code
#     - output: map with school districts highlighted, public transportation pointers, school pointers
# - step 2: school info
#     - input: click on school
#     - output: directory, NCES, swd
# - step 3: public transit info
#     - input: click on public transportation
#     - output: stop, route
# - step 4: VA public schools info
#     - input: click on "VA public schools" tab
#     - output: statistics, relevant pages
# - step 5: sources
#     - input: click on "sources and acknowledgements" tab
#     - output: link to github, liscence, and sources w brief description of what they were used for, acknowledgements + gao
# - step 6: IDEA act
#     - input: click on "What is the IDEA Act?" tab
#     - output: redirect to idea act page of government website

dotenv.load_dotenv()
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD')

dbms = 'postgresql'
package = 'psycopg'
user = 'postgres'
password = POSTGRES_PASSWORD
host = 'localhost'
port = '5432'
db = 'ideadashboard'

engine = create_engine(f'{dbms}+{package}://{user}:{password}@{host}:{port}/{db}')


# Connect to our deployed Neon DB
NEON_DATABASE_URL_POOLED = os.getenv('NEON_DATABASE_URL_POOLED')
NEON_DATABASE_URL_POOLED = NEON_DATABASE_URL_POOLED.replace('postgresql://', 'postgresql+psycopg://')
engine = create_engine(NEON_DATABASE_URL_POOLED, pool_pre_ping=True)

# Incorporate data
with zipfile.ZipFile("finalprojdata.zip") as zipf:
    with zipf.open("finalprojdata/2025-26 Educational Environment Final(1)(1).xlsx") as va_stats:
        vadf = pd.read_excel(va_stats, skiprows=4)  # VA statistics... not specific to school
    with zipf.open("finalprojdata/2024-25 SWD Participation and Performance Report.xlsx") as swd:
        swd_df = pd.read_excel(swd, skiprows=2)  # need to skip the first two rows and the last row
    with zipf.open("finalprojdata/EDGE_GEOCODE_PUBLICSCH_2425.xlsx") as geocode_schools:
        geocode_schoolsdf = pd.read_excel(geocode_schools)  # addresses
    with zipf.open("finalprojdata/Public_School_report.csv") as directory:
        directorydf = pd.read_csv(directory, skiprows=[0, 1, 301, 987, 1257, 1552, 2744])  # some of the rows had too many fields
        # VA schools with addresses!!!!
    with zipf.open("finalprojdata/tl-dataset-US-2026-11-01T11_23_32-stops.csv") as geocsv_stops1:
        geocsv_stops = pd.read_csv(geocsv_stops1)
    
    
    #print(content.decode())

# specific to school

swd_df = swd_df[swd_df['Level Type'] == 'School']  # it's not 'VA' it's 'VA ' # VA statistics specific to school

#https://nces.ed.gov/programs/edge/Geographic/SchoolLocations

geocode_schoolsdf = geocode_schoolsdf.loc[geocode_schoolsdf['STATE'] == 'VA']  # filter to Virginia
schools_gdf = gpd.GeoDataFrame(
    geocode_schoolsdf, geometry=gpd.points_from_xy(geocode_schoolsdf.LON, geocode_schoolsdf.LAT), crs="EPSG:4326"
)

va_sd = pygris.school_districts(state = "VA", cb = True, cache = True)  # school districts with geometry

# VA public transportation
#geocsv_stops = pd.read_csv('tl-dataset-US-2026-11-01T11_23_32-stops.csv')
geocsv_stops = geocsv_stops[geocsv_stops['adm1_name'] == 'Virginia']  # filter to only the stops in Virginia
geocsv_stops = geocsv_stops.drop(columns=['feed_id', 'feed_version_sha1', 'feed_version_fetched_at', 'departure_count_dow1', 'departure_count_dow1_dir0',
       'departure_count_dow1_dir1', 'departure_count_dow2',
       'departure_count_dow2_dir0', 'departure_count_dow2_dir1',
       'departure_count_dow3', 'departure_count_dow3_dir0',
       'departure_count_dow3_dir1', 'departure_count_dow4',
       'departure_count_dow4_dir0', 'departure_count_dow4_dir1',
       'departure_count_dow5', 'departure_count_dow5_dir0',
       'departure_count_dow5_dir1', 'departure_count_dow6',
       'departure_count_dow6_dir0', 'departure_count_dow6_dir1',
       'departure_count_dow7', 'departure_count_dow7_dir0',
       'departure_count_dow7_dir1', 'adm0_name', 'adm0_iso', 'adm1_name', 'adm1_iso', 'stop_onestop_id'])  # drop not inplace??
geocsv_stops_gdf = gpd.GeoDataFrame(
    geocsv_stops, geometry=gpd.points_from_xy(geocsv_stops.stop_lon, geocsv_stops.stop_lat), crs="EPSG:4326"
)

# Add a custom style sheet to control how the dashboard looks
external_stylesheets = [dbc.themes.CERULEAN]

# Define the Dash app as a Python variable
app = Dash(__name__, external_stylesheets = external_stylesheets)
server = app.server

# app = Dash()

# # Requires Dash 2.17.0 or later
# app.layout = [html.Div(children='Hello World')]

# Graphs, Charts, etc.
swd_chart = dag.AgGrid(
                    rowData=swd_df.to_dict('records'),  # not readable header!!!!!!!!!!
                    columnDefs=[{"field": i, 'width': 300} for i in swd_df.columns],  # VA school stats
                    )
directory_chart = dag.AgGrid(
                    rowData=directorydf.to_dict('records'),  # not readable header!!!!!!!!!!
                    columnDefs=[{"field": i, 'width': 300} for i in directorydf.columns],  # VA school stats
                    )
#m = va_sd.explore()
# schools_gdf.explore(
#     m=m,
#     color="pink"
# )
fig1 = px.scatter_map(schools_gdf, lat="LAT", lon="LON", hover_name="NAME", hover_data=["STREET", "ZIP", "CITY"], map_style = "open-street-map", title="Map of VA Public Schools (Hover for Info)")  # schools graph
explore1 = dcc.Graph(figure=fig1)

# fig2 = px.scatter_map(va_sd, hover_name="NAME", hover_data=["LOGRADE", "HIGRADE"], map_style = "open-street-map")  # schools graph
# explore2 = dcc.Graph(figure=fig2)

fig3 = px.scatter_map(geocsv_stops_gdf, lat="stop_lat", lon="stop_lon", color="route_long_name_1", hover_name="stop_name", hover_data=["stop_desc", 
"agency_name_1", "route_id_1", "route_long_name_1"], map_style = "open-street-map", title="Map of VA Public Transportation Colored by Route (Hover for Info)")  # hover_data only columns with none missing...
explore3 = dcc.Graph(figure=fig3)

# Put the Data into One Database
# myquery = f'''
#     SELECT c.bioguide_id, vc.agree, m.left_right_ideology, m.party, m.state, m.district, m.full_name
#     FROM vote_compare vc
#     INNER JOIN crosswalk c 
#         ON vc.icpsr_comparison_member = c.icpsr
#     INNER JOIN members m
#         ON c.bioguide_id = m.bioguide_id
#     WHERE vc.icpsr_member = (SELECT icpsr
#                             FROM crosswalk
#                             WHERE bioguide_id='{b}'
#                             LIMIT 1)        
#     '''
# database_schoolname = pd.read_sql_query(myquery, con=engine)
# join school addresses and public transportation along lat/lon


# join school addresses and directory along school name (PK should be nces id)
# myquery = f'''
#     SELECT *
#     FROM schools_gdf sgdf
#     INNER JOIN directorydf ddf 
#         ON sgdf.NCESSCH = ddf.[NCES School Num ]     
#     '''
# database_schoolname = pd.read_sql_query(myquery, con=engine)
# schools_gdf = schools_gdf.drop(columns="geometry")
# schools_gdf = schools_gdf.rename(columns={"NCESSCH":"ncesschoolnum"})
# directorydf = directorydf.rename(columns={"NCES School Num ":"ncesschoolnum"})
# database_schoolname = schools_gdf.merge(
#     directorydf,
#     on="ncesschoolnum",
#     how="inner"
# )


# App layout
app.layout = [
    html.H1(children='IDEA Accommodations and Special Education Services Finder Dashboard -- Virginia'),
    dcc.Tabs([
            dcc.Tab(label = 'Locations on Maps', children = [explore1, explore3]),
            dcc.Tab(label = 'School-Specific Information', children = [directory_chart]),
            dcc.Tab(label = 'Virginia Public Schools Information', children = [swd_chart]),
            dcc.Tab(label = 'What Is the IDEA Act?', children = [dcc.Markdown('''
            # The **Individuals with Disabilities Education Act (IDEA)** ensures a free appropriate public education and special education services for eligible children with disabilities in the US. For more information about IDEA and how to find services, please visit:
            - [Virginia Department of Education on the IDEA Act](https://www.doe.virginia.gov/programs-services/federal-programs/individuals-with-disabilities-education-act)
            - [US Department of Education on the IDEA Act](https://www.ed.gov/laws-and-policy/individuals-disabilities/individuals-disabilities-education-act-idea?afd_azwaf_tok=eyJraWQiOiI3NDBDNkY2RkQwRkExOENBMDkwQTk3Nzk0N0M2NEY3NThDQzZBM0IxNzA2RTY2RTBCMkI0QjcyMjBBODQ5RjA4IiwiYWxnIjoiUlMyNTYifQ.eyJhdWQiOiJ3d3cuZWQuZ292IiwiZXhwIjoxNzk3MzA5NTczLCJpYXQiOjE3OTczMDk1NjMsImlzcyI6InRpZXIxLTY4NDY1YzdjN2YtcXB6cjYiLCJzdWIiOiIyNjo4MzAzOjQxMTQ6ZGUyNzpiZDU5OjExYjg6YjVjNzpiZjI2IiwiZGF0YSI6eyJ0eXBlIjoiaXNzdWVkIiwicmVmIjoiMjAyNjEyMTVUMDQzOTIzWi0xNjg0NjVjN2M3ZnFwenI2aEMxSUFEOWR2ODAwMDAwMDE2czAwMDAwMDAwMDJrMnUiLCJiIjoiWjA4alFPT1MxNFhFU0tKNFV5RXpCWVFRTTRLQnpLZGJJcXc2SzJxb3ZkZyIsImgiOiJCSHk4REk2Rzgyb0p5X2U0VDVaN3lfYzhodU5zdGtKWGVhWHBXNUJrZmdnIn19.WM6KFBO__bTbqNxxXye2SV4pnKO-QyRpQKvauucrGcZ0tQ1-7b9kHGG7hd21hWyPhCgyG8PLeL3WjrPGBK5hFtsCdkpHTS2Xj6DEoS3LXKgPC1drgPMzHIwsFVAbY_9bNnseFJrAF5QgOS67ptiRUJOCXkpE91x20onyKpNF8rtU3XzltbIPEhE9h-cTtd51eMddyAY6vhLttGsD-eQ2EdADlKFAHK7LxqDBIzGvfn_5rfEPBfYpWHODEsmbkFwRS3CD7xKEbelWZh9VqU_7clGYQMFn2CWY2bqoP7av4vUtYZbS8bAld83Nrjf95ed5v-yLXHvaLOcCRhm2_Poqag.WF3obl2IDtqgvMFRqVdYkD5s)
''')]),
            dcc.Tab(label = 'Sources and Acknowledgements', children = [dcc.Markdown('''
# Data Sources:
- Virginia Department of Education
- US Department of Education
- National Center for Education Statistics
- OpenStreetMap
- Pygris
- [Census.gov](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-geodatabase-file.html)
All the data I used is free and publicly available (albeit hard to find). Users should note that ADA-accessible public transportation is available via the [Jaunt](https://ridejaunt.org/).

# Websites Used for Coding Help and Documentation:
- <GeeksforGeeks.org>
- <StackOverflow.com>
- <RealPython.com>
- <https://plotly.com/python/maps/>
- <https://www.markdownlang.com/basic/links.html>

# Specific Sources and Coding Tutorials:
- <https://py.geocompx.org/08-mapping>
- <https://stackoverflow.com/questions/61122875/geopandas-how-to-read-a-csv-and-convert-to-a-geopandas-dataframe-with-polygons>
- <https://towardsdatascience.com/public-transport-accessibility-in-python-dbdeee99f36f/>
- <https://dash.plotly.com/tutorial>
- <https://dash.plotly.com/dash-ag-grid/column-sizing>
- <https://dash.plotly.com/dash-html-components>
- <https://plotly.com/python/tile-county-choropleth/>
- <https://www.sqlshack.com/how-to-write-sql-queries-with-spaces-in-column-names/>

# Generative AI for Coding Help and Git Troubleshooting:
- GitHub Copilot
- Microsoft Copilot

# GitHub Repository for this Project:
- <https://github.com/samspivak04/ds6600finalproj>

# Special Thanks To:
- Neeltje Kackar, UVA
- Samia Mahmood, UVA
- Shiraz Robinson II, UVA
- Ali Rivera, UVA
- Jenn Huck, UVA
- Dr. John Kropko, UVA
- Dr. Jess Reia, UVA
''')])
            ])
]

if __name__ == '__main__':
    app.run(debug=True)