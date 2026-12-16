import numpy as np
import pandas as pd
pd.options.mode.copy_on_write = True
import requests
import json
from dotenv import load_dotenv
import os
import time
import yaml
import psycopg
from sqlalchemy import create_engine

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
class ideadashboard:
    # ENV variables and user agent
    def __init__(self):
        dotenv.load_dotenv(override=True)
        self.POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD')
        #self.congresskey = os.getenv('congresskey')
        #self.feckey = os.getenv('feckey')
        self.botname = 'ideadashboard'
        self.version = '0.0'
        self.github = 'https://github.com/samspivak04/ds6600finalproj'
        self.useragent = f'{self.botname}/{self.version} ({self.github}) python-requests/{requests.__version__}'
        self.headers = {'User-Agent': self.useragent}
        self.engine = f'postgresql+psycopg://postgres:{self.POSTGRES_PASSWORD}@localhost:5432/ideadashboard'
        self.db_url = os.getenv('NEON_DATABASE_URL_UNPOOLED')
        self.neon_engine = create_engine(self.db_url.replace('postgresql://', 'postgresql+psycopg://'), pool_pre_ping=True)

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

# Upload to Docker DB
    
    #Create new contrans DB
    def create_new_db(self):
        dbserver = psycopg.connect(
            user = 'postgres',
            password = self.POSTGRES_PASSWORD,
            host = 'localhost',
            port = '5432')
        dbserver.autocommit = True
        cursor = dbserver.cursor()
        try:
            cursor.execute('CREATE DATABASE ideadashboard')
        except:
            cursor.execute('DROP DATABASE ideadashboard')
            cursor.execute('CREATE DATABASE ideadashboard')


    #docker compose up
    def data_to_postgres(self):
        engine = create_engine(self.engine)
        # tables = ['bills', 'committee_members', 'committees', 'crosswalk',
        #           'expenditures', 'members', 'terms', 'vote_compare']
        # for t in tables:
        #     data = pd.read_csv(f'data/processed/{t}.csv')
        #     data.to_sql(f'{t}', con=engine, index=False, chunksize=1000, if_exists='replace')