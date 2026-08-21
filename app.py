import os
from flask import Flask
from mongoengine import connect
from config import config
from services.product_service import ProductService


def create_app(config_name: str = None) -> Flask:
    """
    Application factory function.

    Creates and configures the Flask app, registers all blueprints,
    initializes the MongoDB connection, and seeds initial data.

    Args:
        config_name: Key from config dict ('development', 'production').
                     Defaults to FLASK_ENV env var, or 'development'.

    Returns:
        Configured Flask application instance.
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    # Initialize MongoEngine connection
    connect(host=app.config['MONGODB_HOST'])

    # Register blueprints
    _register_blueprints(app)

    # Seed initial data
    with app.app_context():
        ProductService.seed_data()

    return app


def _register_blueprints(app: Flask) -> None:
    """Register all view blueprints with the app."""
    from views.auth_views import auth_bp
    from views.product_views import product_bp
    from views.cart_views import cart_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(cart_bp)


# Entry point
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
