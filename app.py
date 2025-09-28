import os
from flask import Flask
from routes import register_routes
from models import init_db

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
    # Language selection ('en' or 'he')
    app.config['APP_LANG'] = os.environ.get('APP_LANG', 'en')
    # Database path
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'app.db')
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    app.config['DATABASE'] = db_path

    # initialize db file if not exists
    if not os.path.exists(db_path):
        init_db(db_path)

    register_routes(app)
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
