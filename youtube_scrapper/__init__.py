import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config.settings import DevelopmentConfig

db = SQLAlchemy()

def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__, template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'web', 'templates'))
    app.config.from_object(config_class)

    db.init_app(app)

    from web.routes import main_bp
    app.register_blueprint(main_bp)

    return app