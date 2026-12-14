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
# NEON_DATABASE_URL_POOLED = os.getenv('NEON_DATABASE_URL_POOLED')
# NEON_DATABASE_URL_POOLED = NEON_DATABASE_URL_POOLED.replace('postgresql://', 'postgresql+psycopg://')
# engine = create_engine(NEON_DATABASE_URL_POOLED, pool_pre_ping=True)

# Incorporate data
with zipfile.ZipFile("file.zip", "r") as zipf:
    with zipf.read('2025-26 Educational Environment Final(1)(1).xlsx') as va_stats:
        vadf = pd.read_excel(va_stats, skiprows=4)
    with zipf.read('2024-25 SWD Participation and Performance Report.xlsx') as swd:
        swd_df = pd.read_excel(swd, skiprows=2)  # need to skip the first two rows and the last row
    with zipf.read('EDGE_GEOCODE_PUBLICSCH_2425.xlsx') as geocode_schools:
        geocode_schoolsdf = pd.read_excel(geocode_schools)  # addresses
    with zipf.read('Public_School_report.csv') as directory:
        directorydf = pd.read_csv(directory, skiprows=[0, 1, 301, 987, 1257, 1552, 2744])  # some of the rows had too many fields
        # VA schools with addresses!!!!
    with zipf.read('tl-dataset-US-2026-11-01T11_23_32-stops.csv') as geocsv_stops1:
        geocsv_stops = pd.read_csv(geocsv_stops1)
    
    
    #print(content.decode())

# VA statistics... not specific to school


# specific to school

swd_df = swd_df[swd_df['Level Type'] == 'School']  # it's not 'VA' it's 'VA ' # VA statistics specific to school

#https://nces.ed.gov/programs/edge/Geographic/SchoolLocations

geocode_schoolsdf = geocode_schoolsdf.loc[geocode_schoolsdf['STATE'] == 'VA']  # filter to Virginia
schools_gdf = gpd.GeoDataFrame(
    geocode_schoolsdf, geometry=gpd.points_from_xy(geocode_schoolsdf.LON, geocode_schoolsdf.LAT), crs="EPSG:4326"
)

va_sd = pygris.school_districts(state = "VA", cb = True, cache = True)  # school districts with geometry



# VA public transportation
geocsv_stops = pd.read_csv('tl-dataset-US-2026-11-01T11_23_32-stops.csv')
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

app = Dash()

# # Requires Dash 2.17.0 or later
# app.layout = [html.Div(children='Hello World')]

# App layout
app.layout = [
    html.Div(children='IDEA Accommodations and Special Education Services Finder Dashboard -- Virginia'),
    dag.AgGrid(
        rowData=swd_df.to_dict('records'),
        columnDefs=[{"field": i} for i in swd_df.columns]  # VA school stats
    )
]

if __name__ == '__main__':
    app.run(debug=True)