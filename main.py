import os
from typing import Optional
from flask import Flask
from mongoengine import connect

from config import config, DevelopmentConfig
from models import User, Product, CartItem, Cart, OrderItem, Order
from services import AuthService, ProductService, CartService
from utils import allowed_file
from routes import auth_bp, product_bp, cart_bp


def create_app(config_name: Optional[str] = None) -> Flask:
    """
    ฟังก์ชันโรงงานสำหรับประกอบแอปพลิเคชัน (Application Factory Pattern)
    กำหนดค่าระบบ ลงทะเบียนบลูพริ้นต์ เชื่อมต่อฐานข้อมูล และสร้างข้อมูลตั้งต้น
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    cfg = config.get(config_name, DevelopmentConfig)
    app.config.from_object(cfg)
    cfg.init_app(app)

    upload_folder = os.path.join(app.root_path, 'static', 'uploads')
    os.makedirs(upload_folder, exist_ok=True)
    app.config['UPLOAD_FOLDER'] = upload_folder
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

    # เชื่อมต่อกับฐานข้อมูล
    try:
        connect(host=app.config['MONGODB_HOST'])
    except Exception as e:
        print(f"บันทึกการเชื่อมต่อฐานข้อมูล {e}")

    # ลงทะเบียนโมดูลบลูพริ้นต์เข้าสู่ระบบ
    app.register_blueprint(auth_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(cart_bp)

    # สร้างข้อมูลตั้งต้นเข้าสู่ระบบ
    with app.app_context():
        ProductService.seed_data()

    return app


# ตัวแทนหลักของแอปพลิเคชันสำหรับรัน
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
