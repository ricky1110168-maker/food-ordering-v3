import os
from pathlib import Path
from flask import Flask, send_from_directory, redirect
from app.db import db, configure_db
from app.models import MenuItem
from app.routes import api

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"

def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY", "local-dev-only-change-me")
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false").lower() == "true",
    )
    configure_db(app)
    app.register_blueprint(api)
    with app.app_context():
        db.create_all()
        if MenuItem.query.count() == 0:
            seeds = [
                ("雞腿飯", 100, "主餐", "🍗"),
                ("排骨飯", 90, "主餐", "🍱"),
                ("牛肉麵", 120, "主餐", "🍜"),
                ("雞塊", 50, "點心", "🍗"),
                ("薯條", 40, "點心", "🍟"),
                ("紅茶", 30, "飲料", "🧋"),
                ("奶茶", 40, "飲料", "🥤"),
                ("布丁", 35, "甜點", "🍮"),
            ]
            for name, price, category, emoji in seeds:
                db.session.add(MenuItem(name=name, price=price, category=category, emoji=emoji))
            db.session.commit()

    @app.get("/")
    def home():
        return send_from_directory(FRONTEND, "index.html")

    @app.get("/admin")
    def admin():
        return send_from_directory(FRONTEND, "admin.html")

    @app.get("/<path:filename>")
    def assets(filename):
        return send_from_directory(FRONTEND, filename)

    return app

app = create_app()
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
