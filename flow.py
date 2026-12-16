# conda install -n ds6600 prefect

from ideadashboard import ideadashboard
from prefect import flow, task
import subprocess
import dotenv
import os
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

idea = ideadashboard()

dotenv.load_dotenv()
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD')

dbms = 'postgresql'
package = 'psycopg'
user = 'postgres'
password = POSTGRES_PASSWORD
host = 'localhost'
port = '5432'
db = 'ideadashboard'

engine = create_engine(f'{dbms}+{package}://{user}:{password}@{host}:{port}/{db}',  connect_args={'connect_timeout': 10})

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


# SQL

schools_gdf = pd.DataFrame(schools_gdf.drop(columns="geometry"))
schools_gdf = schools_gdf.rename(columns={"NCESSCH":"ncesschoolnum"})
#schools_gdf = schools_gdf["ncesschoolnum"].astype(float)
print(schools_gdf.shape, type(schools_gdf))
schools_gdf.to_sql('schools_sql', con=engine, chunksize=4000, index=False, if_exists='replace', method='multi')
print(directorydf.shape, type(directorydf))
directorydf = directorydf.rename(columns={"NCES School Num ":"ncesschoolnum"})
#directorydf = directorydf["ncesschoolnum"].astype(float)
directorydf.to_sql('directory_sql', con=engine, chunksize=4000, index=False, if_exists='replace', method='multi')

# geocsv_stops_gdf = pd.DataFrame(geocsv_stops_gdf.drop(columns="geometry"))
# print(geocsv_stops_gdf.shape, type(geocsv_stops_gdf))
# geocsv_stops_gdf.to_sql('geocsv_stops_sql', con=engine, chunksize=4000, index=False, if_exists='replace', method='multi')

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

# join school addresses and public transportation along lat/lon -- no point in this?
# myquery = f'''
#     SELECT *
#     FROM schools_sql s
#     INNER JOIN geocsv_stops_sql g
#         ON s.LAT = g.stop_lat AND s.LON = g.stop_lon
#     '''
# database_latlon = pd.read_sql_query(myquery, con=engine)
# print(database_latlon)

# join school addresses and directory along school name (PK should be nces id)
myquery = f'''
    SELECT *
    FROM schools_sql s
    INNER JOIN directory_sql d
        ON s.ncesschoolnum = d.ncesschoolnum
    '''
database_schoolname = pd.read_sql_query(myquery, con=engine)
#print(database_schoolname)
# schools_gdf = schools_gdf.drop(columns="geometry")
# schools_gdf = schools_gdf.rename(columns={"NCESSCH":"ncesschoolnum"})
# directorydf = directorydf.rename(columns={"NCES School Num ":"ncesschoolnum"})
# database_schoolname = schools_gdf.merge(
#     directorydf,
#     on="ncesschoolnum",
#     how="inner"
# 

# dbml
tables = [vadf, swd_df, database_schoolname, geocsv_stops_gdf]
print(idea.pandas_df_to_dbml(vadf, 'vadf'))
print(idea.pandas_df_to_dbml(swd_df, 'swd_df'))
print(idea.pandas_df_to_dbml(database_schoolname, 'database_schoolname'))
print(idea.pandas_df_to_dbml(geocsv_stops_gdf, 'geocsv_stops_gdf'))

## Launch docker
@task
def docker_launch():
    result = subprocess.run(['docker', 'compose', 'up', '-d', '--wait', 'postgres'], capture_output=True, text=True)
    print(result.stdout + result.stderr)
    result.check_returncode()

## Create new Postgres DB if ideadashboard DB does not exist (GitHub actions always starts from scratch)
create_new_db = task(idea.create_new_db, name='create_new_db')

## Upload processed data to postgres
data_to_postgres = task(idea.data_to_postgres, name='data_to_postgres')