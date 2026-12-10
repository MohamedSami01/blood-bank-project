import gzip
import os
from datetime import timedelta

from flask import Flask, request, send_from_directory

from extensions import db
from routes.donations import bp as donations_bp
from routes.donors import bp as donors_bp
from routes.inventory import bp as inventory_bp
from routes.requests import bp as requests_bp
from utils import optimized_photo_filename


BASE_DIR = os.path.dirname(__file__)
STATIC_FOLDER = os.path.join(BASE_DIR, 'static')


def create_app():
    app = Flask(__name__, static_folder=None)
    app.config.update(
        SECRET_KEY='dev-secret',
        SQLALCHEMY_DATABASE_URI='sqlite:///bloodbank.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SEND_FILE_MAX_AGE_DEFAULT=timedelta(days=365),
    )

    db.init_app(app)
    app.jinja_env.filters['optimized_photo_filename'] = optimized_photo_filename

    app.register_blueprint(donors_bp)
    app.register_blueprint(donations_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(requests_bp)

    @app.route('/static/<path:filename>', endpoint='static')
    def serve_static(filename):
        return send_from_directory(STATIC_FOLDER, filename)

    @app.after_request
    def compress_response(response):
        if (
            response.status_code < 200
            or response.status_code >= 300
            or 'gzip' in (response.headers.get('Content-Encoding') or '').lower()
            or 'gzip' not in (request.headers.get('Accept-Encoding') or '').lower()
            or not response.headers.get('Content-Type', '').startswith(
                ('text/', 'application/javascript', 'application/json')
            )
        ):
            return response

        response.direct_passthrough = False
        payload = response.get_data()
        if len(payload) < 500:
            return response

        response.set_data(gzip.compress(payload, compresslevel=6))
        response.headers['Content-Encoding'] = 'gzip'
        response.headers['Content-Length'] = str(len(response.get_data()))
        response.vary.add('Accept-Encoding')
        return response

    with app.app_context():
        db.create_all()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
