import numpy as np
import pandas as pd
import os
import psycopg
from sqlalchemy import create_engine

import plotly.express as px
import plotly.figure_factory as ff

import dash
from dash import dcc, html, Dash
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc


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

# Create features we will need (using SQL) that won't change depending on what the user does
myquery = '''
SELECT 
    bioguide_id,
    full_name,
    state,
    district,
    party
FROM members
'''
dropdown_df = pd.read_sql_query(myquery, con=engine)
display_names = [n + ' (' + p + ', ' + s + '-' + str(d) + ')' for n, s, d, p in 
                    zip(dropdown_df['full_name'],
                        dropdown_df['state'],
                        dropdown_df['district'],
                        dropdown_df['party'])]
display_names = [x.replace('.0', '').replace('-nan','') for x in display_names]
dropdown_options = [{'label': y, 'value': x} for x, y in 
                     zip(dropdown_df['bioguide_id'], display_names)]



# Add a custom style sheet to control how the dashboard looks
external_stylesheets = [dbc.themes.CERULEAN]

# Define the Dash app as a Python variable
app = Dash(__name__, external_stylesheets = external_stylesheets)
server = app.server

# Populate the Dashboard's layout
app.layout = html.Div([html.H1('IDEA Accommodations and Special Education Services Finder Dashboard - Virginia'),
        #dcc.Dropdown(id = 'dropdown', options=dropdown_options, value='M001239'),
        html.Div([dcc.Input(id='input-on-submit', type='text'),
            dcc.Button('Submit', id='submit-val'),
            html.Div(id='container-button-basic',
                children='Enter a value and press submit')])
        dcc.Tabs(
            [
                dcc.Tab(label = 'Locations', children = [
                    dcc.Graph(id = 'vote_scatter')
                    ]),
                dcc.Tab(label = 'School-Specific Information', children = [
                    dcc.Graph(id = 'vote_scatter')
                    ]),
                dcc.Tab(label = 'Virginia Public Schools Information', children = [
                    dcc.Graph(id = 'expenditure_pie')
                    ]),
                dcc.Tab(label = 'What Is the IDEA Act?', children = [
                    html.Div([html.Img(id = 'bioimage')], style={'width': '20%', 'float': 'left'}),
                    html.Div([html.Div(id = 'biotable')], style={'width': '80%', 'float': 'right'})]),
                dcc.Tab(label = 'Sources and Acknowledgements', children = [])
                ]
            )
        ]
    )

# Define the callbacks: functions that map a user's action to a result on the dashboard

@app.callback([Output(component_id = 'bioimage', component_property = 'src')], 
              [Input(component_id = 'submit-val', component_property = 'value')])

def get_image(b):
    myquery = f'''
        SELECT image
        FROM members
        WHERE bioguide_id = '{b}'
    '''
    image_url = pd.read_sql_query(myquery, con=engine)['image'][0]
    return [image_url]

@app.callback([Output(component_id = 'vote_scatter', component_property = 'figure')], 
              [Input(component_id = 'dropdown', component_property = 'value')])

def make_scatterplot(b):
    myquery = f'''
        SELECT c.bioguide_id, vc.agree, m.left_right_ideology, m.party, m.state, m.district, m.full_name
        FROM vote_compare vc
        INNER JOIN crosswalk c 
            ON vc.icpsr_comparison_member = c.icpsr
        INNER JOIN members m
            ON c.bioguide_id = m.bioguide_id
        WHERE vc.icpsr_member = (SELECT icpsr
                              FROM crosswalk
                              WHERE bioguide_id='{b}'
                              LIMIT 1)        
    '''
    scatter_data = pd.read_sql_query(myquery, con=engine)
    fig = px.scatter(scatter_data,
                     x = 'left_right_ideology',
                     y = 'agree',
                     hover_name = 'full_name',
                     hover_data = ['state', 'district', 'party'],
                     color = 'party',
                     color_discrete_map = {'Democratic': 'blue', 'Republican':'Red'})
    return [fig]

@app.callback([Output(component_id = 'biotable', component_property = 'children')], 
              [Input(component_id = 'dropdown', component_property = 'value')])

def biotable(b):
    myquery = f'''
        SELECT *
        FROM members
        WHERE bioguide_id='{b}'
    '''
    biodata = pd.read_sql_query(myquery, con=engine)
    biodata = biodata.drop(['bioguide_id', 'image'], axis=1)
    biodata = biodata.T.reset_index()
    biodata.columns = ['','']
    mytable = dbc.Table.from_dataframe(biodata, striped=True, bordered=True, hover=True)
    return [mytable]

@app.callback([Output(component_id = 'expenditure_pie', component_property = 'figure')], 
              [Input(component_id = 'dropdown', component_property = 'value')])

def pie_expenditure(b):
    myquery = f'''
        SELECT e.support_oppose_indicator, SUM(expenditure_amount) AS amount
        FROM expenditures e
        INNER JOIN crosswalk c
            ON e.fec_id = c.fec_id
        WHERE c.bioguide_id = '{b}'
        GROUP BY support_oppose_indicator
    '''
    expenditure_data = pd.read_sql_query(myquery, con=engine)
    expenditure_data['support_oppose_indicator'] = expenditure_data['support_oppose_indicator'].replace({'S': 'Support', 'O': 'Oppose'})
    fig = px.pie(expenditure_data, names='support_oppose_indicator', values='amount')
    return [fig]

# Run the dashboard
if __name__=='__main__':
    app.run(debug=True)