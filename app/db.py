import os

import psycopg
from psycopg.rows import dict_row



def get_connection():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL environment variable is not set")
    return psycopg.connect(url, row_factory =dict_row)