# conda install -n ds6600 prefect

from ideadashboard import ideadashboard
from prefect import flow, task
import subprocess

idea = ideadashboard()

## Launch docker
@task
def docker_launch():
    result = subprocess.run(['docker', 'compose', 'up', '-d', '--wait', 'postgres'], capture_output=True, text=True)
    print(result.stdout + result.stderr)
    result.check_returncode()

## Create new Postgres DB if contrans DB does not exist (GitHub actions always starts from scratch)
create_new_db = task(idea.create_new_db, name='create_new_db')

## Upload processed data to postgres
data_to_postgres = task(idea.data_to_postgres, name='data_to_postgres')