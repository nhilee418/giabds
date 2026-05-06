from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator
from datetime import datetime, timedelta
import os


local_crawler = os.path.join(os.path.dirname(__file__), "run.py")

default_args = {
    'owner': 'admin',
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'daily_crawler',
    default_args=default_args,
    description= 'Chạy script crawl hàng ngày',
    schedule = '0 0 * * *',
    start_date=datetime(2026, 5, 6),
    catchup=False
) as dag:
    crawl_task = BashOperator(
        task_id='execute_crawl_script',
        bash_command=f'cd \code\crawling && {local_crawler}'
    )
  