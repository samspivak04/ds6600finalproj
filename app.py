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
from flow import *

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




# Connect to our deployed Neon DB
NEON_DATABASE_URL_POOLED = os.getenv('NEON_DATABASE_URL_POOLED')
NEON_DATABASE_URL_POOLED = NEON_DATABASE_URL_POOLED.replace('postgresql://', 'postgresql+psycopg://')
engine = create_engine(NEON_DATABASE_URL_POOLED, pool_pre_ping=True)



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
                    rowData=swd_df.to_dict('records'),
                    columnDefs=[{"field": i, 'width': 400} for i in swd_df.columns],  # VA school stats
                    )
database_schoolname_chart = dag.AgGrid(
                    rowData=database_schoolname.to_dict('records'),
                    columnDefs=[{"field": i, 'width': 300} for i in database_schoolname.columns],  # large directory with addresses
                    )
#m = va_sd.explore()
# schools_gdf.explore(
#     m=m,
#     color="pink"
# )

# Document data
def pandas_df_to_dbml(self, df: pd.DataFrame, table_name: str) -> str:
    """
    Converts a pandas DataFrame to a DBML string.

    Args:
        df: The pandas DataFrame to convert.
        table_name: The name of the table in the DBML schema.

    Returns:
        A DBML string representing the DataFrame schema.
    """
    dbml_string = f"Table {table_name} {{\n"
    for column_name, column_type in df.dtypes.items():
        dbml_type = self.map_pandas_dtype_to_dbml_type(column_type)
        dbml_string += f"  {column_name} {dbml_type}\n"
    dbml_string += "}\n"
    return dbml_string

def map_pandas_dtype_to_dbml_type(self, dtype) -> str:
    """Maps a pandas dtype to a DBML type."""
    dtype_name = str(dtype)
    if "int" in dtype_name:
        return "int"
    if "float" in dtype_name:
        return "float"
    if "datetime" in dtype_name:
        return "datetime"
    return "varchar"

# dbml
tables = [vadf, swd_df, database_schoolname, geocsv_stops_gdf]
print(pandas_df_to_dbml(vadf, "vadf"))
print(pandas_df_to_dbml(swd_df, "swd_df"))
print(pandas_df_to_dbml(database_schoolname, "database_schoolname"))
print(pandas_df_to_dbml(geocsv_stops_gdf, "geocsv_stops_gdf"))

fig1 = px.scatter_map(schools_gdf, lat="LAT", lon="LON", hover_name="NAME", hover_data=["STREET", "ZIP", "CITY"], map_style = "open-street-map", title="Map of VA Public Schools")  # schools graph
explore1 = dcc.Graph(figure=fig1)

# fig2 = px.scatter_map(va_sd, hover_name="NAME", hover_data=["LOGRADE", "HIGRADE"], map_style = "open-street-map")  # schools graph
# explore2 = dcc.Graph(figure=fig2)

fig3 = px.scatter_map(geocsv_stops_gdf, lat="stop_lat", lon="stop_lon", color="route_long_name_1", hover_name="stop_name", hover_data=["stop_desc", 
"agency_name_1", "route_id_1", "route_long_name_1"], map_style = "open-street-map", title="Map of VA Public Transportation Colored by Route")  # hover_data only columns with none missing...
explore3 = dcc.Graph(figure=fig3)

# fig4 = px.scatter_map(, lat="stop_lat", lon="stop_lon", color="route_long_name_1", hover_name="stop_name", hover_data=["stop_desc", 
# "agency_name_1", "route_id_1", "route_long_name_1"], map_style = "open-street-map", title="Map of VA Schools and Public Transportation Colored by Route")  # hover_data only columns with none missing...
# explore3 = dcc.Graph(figure=fig4)



# App layout
app.layout = [
    html.H1(children='IDEA Accommodations and Special Education Services Finder Dashboard -- Virginia'),
    dcc.Tabs([
            dcc.Tab(label = 'Locations on Maps', children = [dcc.Markdown('''These maps may render differently depending on your device, so scroll and zoom in/out to navigate. Hover over the points for more information.'''), explore1, explore3]),
            dcc.Tab(label = 'School-Specific Information', children = [dcc.Markdown('''This chart may render differently depending on your device, so scroll left, right, up and down for more rows and columns.'''), database_schoolname_chart]),
            dcc.Tab(label = 'Virginia Public Schools Information', children = [dcc.Markdown('''This chart may render differently depending on your device, so scroll left, right, up and down for more rows and columns.'''), swd_chart]),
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
- All the data I used is free and publicly available (albeit hard to find). Users should note that ADA-accessible public transportation is available via the [Jaunt](https://ridejaunt.org/).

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