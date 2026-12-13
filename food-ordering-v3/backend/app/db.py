import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def configure_db(app):
    url = os.environ.get("DATABASE_URL", "sqlite:///restaurant.db")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    app.config["SQLALCHEMY_DATABASE_URI"] = url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
