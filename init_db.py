from models import init_db
import os
db_path = os.path.join(os.path.dirname(__file__), 'data', 'app.db')
os.makedirs(os.path.dirname(db_path), exist_ok=True)
init_db(db_path)
print('Initialized DB at', db_path)
