from .donations import bp as donations_bp
from .donors import bp as donors_bp
from .inventory import bp as inventory_bp
from .requests import bp as requests_bp

__all__ = ['donations_bp', 'donors_bp', 'inventory_bp', 'requests_bp']
