# เอกสารรีวิวสถาปัตยกรรมโค้ดและการออกแบบเชิงวัตถุ (OOP & OOAD Code Review)
**ระบบ Shopea E-Commerce Web Application**

เอกสารฉบับนี้สรุปโครงสร้างไฟล์ Python ทั้งหมดในระบบ โดยอธิบายความรับผิดชอบ หน้าที่ คลาส ซับคลาส การสืบทอด (Inheritance) เมธอด และหลักการออกแบบตามมาตรฐาน **OOP (Object-Oriented Programming)** และ **OOAD (Object-Oriented Analysis & Design)**

---

## 1. ภาพรวมสถาปัตยกรรมระบบ (Architectural Overview)

ระบบแบ่งออกเป็น 4 เลเยอร์หลักตามรูปแบบ **Layered Architecture & Domain-Driven Design (DDD)**:

```mermaid
graph TD
    A[Client / Web Browser] --> B[Presentation Layer: routes/*.py]
    B --> C[Service Layer: services.py]
    C --> D[Domain Model Layer: models.py]
    D --> E[(MongoDB Database)]
    F[Application Setup: main.py, config.py, run.py] -.-> B
    F -.-> C
    F -.-> D
```

1. **Presentation Layer (Controller/Views):** คลาสใน `routes/` ทำหน้าที่ Class-Based Views (CBV) รับ HTTP Request ส่งต่อไปยัง Service แล้วส่ง Template กลับไปแสดงผล
2. **Service Layer (Domain Services):** คลาสใน `services.py` ควบคุม Business Flow, Session และ Use Case ของระบบ
3. **Domain Model Layer (Entities & Aggregates):** คลาสใน `models.py` จัดการโครงสร้างข้อมูล, กฎเกณฑ์ทางธุรกิจ (Business Rules) และความสมบูรณ์ของข้อมูล (Invariants)
4. **Configuration & Bootstrap Layer:** `config.py`, `main.py`, `run.py` ใช้ Design Pattern เช่น Application Factory และ Configuration Hierarchy

---

## 2. เจาะลึกโครงสร้างไฟล์, คลาส, ซับคลาส และเมธอด

### 2.1 [models.py](file:///c:/projects/shopea/models.py) (Domain Models & Database Entities)
ไฟล์ศูนย์กลางของ Business Logic และ Domain Objects

#### (1) คลาส `User`
- **การสืบทอด (Inheritance):** สืบทอดจาก `mongoengine.Document`
- **บทบาทตาม OOAD:** Domain Entity ทำหน้าที่เป็นข้อมูลผู้ใช้งานและควบคุมความปลอดภัยข้อมูลส่วนบุคคล (Encapsulation)
- **Attributes:** `username`, `password_hash`, `role`
- **Methods:**
  - `set_password(password: str) -> None`: เข้ารหัสผ่านด้วยแฮชความปลอดภัยสูง (Werkzeug)
  - `check_password(password: str) -> bool`: ตรวจสอบรหัสผ่านที่ส่งมาเปรียบเทียบกับแฮช
  - `is_admin() -> bool`: ตรวจสอบว่าผู้ใช้งานมีสิทธิ์ระดับ Admin หรือไม่

#### (2) คลาส `Product`
- **การสืบทอด (Inheritance):** สืบทอดจาก `mongoengine.Document`
- **บทบาทตาม OOAD:** Domain Entity แทนตัวสินค้า พร้อมกฎความปลอดภัยในการแก้ไขและการตัดสต็อก
- **Attributes:** `name`, `description`, `price`, `stock`, `image_url`, `seller` (Reference ไปยัง User)
- **Methods:**
  - `can_be_managed_by(user: Optional[User]) -> bool`: กฎการอนุญาต (Authorization Rule) — แก้ไขหรือลบได้เฉพาะเจ้าของสินค้า (seller) หรือ Admin เท่านั้น
  - `has_sufficient_stock(quantity: int) -> bool`: ตรวจสอบว่าจำนวนคงเหลือเพียงพอต่อการสั่งซื้อหรือไม่
  - `reduce_stock(quantity: int) -> bool`: หักสต็อกสินค้าเมื่อมีการสั่งซื้อ พร้อมบันทึกลงฐานข้อมูล
  - `restore_stock(quantity: int) -> None`: คืนค่าสต็อกสินค้ากลับเข้าสู่ระบบ (ใช้ในกรณี Rollback เมื่อ Checkout ไม่สำเร็จ)

#### (3) คลาส `CartItem`
- **การสืบทอด (Inheritance):** สืบทอดจาก `mongoengine.EmbeddedDocument`
- **บทบาทตาม OOAD:** Value Object ฝังอยู่ใน Cart
- **Attributes:** `product` (Reference ไปยัง Product), `quantity`
- **Methods:**
  - `get_subtotal() -> float`: คำนวณราคาของรายการสินค้านี้ (`product.price * quantity`)
  - `add_quantity(amount: int) -> None`: เพิ่มจำนวนสินค้า

#### (4) คลาส `Cart`
- **การสืบทอด (Inheritance):** สืบทอดจาก `mongoengine.Document`
- **บทบาทตาม OOAD:** Aggregate Root สำหรับตะกร้าสินค้า ทำหน้าที่รวบรวมรายการสินค้าและควบคุมความสอดคล้องของการคำนวณราคา
- **Attributes:** `user` (Reference ไปยัง User), `items` (List ของ CartItem)
- **Methods:**
  - `is_empty() -> bool`: ตรวจสอบว่าตะกร้าว่างหรือไม่
  - `find_item(product_id) -> Optional[CartItem]`: ค้นหารายการสินค้าในตะกร้าตาม ID
  - `add_product(product: Product, quantity: int = 1) -> CartItem`: เพิ่มสินค้าลงตะกร้า หรือบวกจำนวนเพิ่มหากมีอยู่แล้ว
  - `remove_product(product_id) -> bool`: ลบสินค้าชิ้นนั้นออกจากตะกร้า
  - `clear() -> None`: ล้างสินค้าทั้งหมดในตะกร้า
  - `get_total() -> float`: คำนวณยอดเงินรวมสุทธิของสินค้าทุกชิ้นในตะกร้า

#### (5) คลาส `OrderItem`
- **การสืบทอด (Inheritance):** สืบทอดจาก `mongoengine.EmbeddedDocument`
- **บทบาทตาม OOAD:** Value Object ที่ทำ Snapshot ราคาขาย ณ วันเวลาที่เกิดคำสั่งซื้อ ป้องกันปัญหาราคาเปลี่ยนในอนาคต
- **Attributes:** `product`, `quantity`, `price` (ราคาต่อหน่วย ณ เวลาสั่งซื้อ)
- **Methods:**
  - `get_subtotal() -> float`: คำนวณยอดเงินรวมของรายการสั่งซื้อนี้

#### (6) คลาส `Order`
- **การสืบทอด (Inheritance):** สืบทอดจาก `mongoengine.Document`
- **บทบาทตาม OOAD:** Aggregate Root สำหรับคำสั่งซื้อ
- **Attributes:** `user`, `total_amount`, `status`, `items` (List ของ OrderItem)
- **Methods:**
  - `create_from_cart(user: User, cart: Cart) -> Tuple[Optional[Order], Optional[str]]` *(Class/Factory Method)*: สั่งแปลงตะกร้าเป็น Order, ตรวจสอบสต็อก, หักสต็อกสินค้า, มีระบบ Rollback คืนสต็อกทันทีหากชิ้นใดชิ้นหนึ่งไม่พอ และทำการล้างตะกร้าสินค้าเมื่อสั่งซื้อสำเร็จ

---

### 2.2 [services.py](file:///c:/projects/shopea/services.py) (Domain Services Layer)
รวบรวม Business Logic และ Use Cases ที่ไม่ผูกติดกับ Model ชิ้นใดชิ้นหนึ่งโดยตรง

#### (1) คลาส `AuthService`
- **Methods:**
  - `get_current_user() -> Optional[User]`: ดึง User Object จาก Session ปัจจุบัน
  - `register(username, password, confirm_password) -> Tuple[Optional[User], Optional[str]]`: ตรวจสอบความถูกต้องของข้อมูล (Validation), ป้องกันชื่อซ้ำ, และสร้างผู้ใช้ใหม่
  - `login(username, password) -> Tuple[Optional[User], Optional[str]]`: ตรวจสอบรหัสผ่านและสร้าง Session
  - `logout() -> None`: ลบข้อมูลผู้ใช้ใน Session
  - `is_admin(user: Optional[User]) -> bool`: เช็คสถานะสิทธิ์ Admin

#### (2) คลาส `ProductService`
- **Methods:**
  - `get_all() -> List[Product]`: ดึงรายการสินค้าทั้งหมด
  - `search(query: str) -> List[Product]`: ค้นหาสินค้าตามชื่อ (Case-insensitive)
  - `get_by_id(product_id: str) -> Product`: ดึงข้อมูลสินค้าตาม ID (หากไม่พบจะคืน 404 Not Found)
  - `add_product(name, description, price, stock, image_url, seller) -> Product`: สร้างสินค้าใหม่
  - `update_product(product_id, user, name, description, price, stock, image_url) -> Tuple[...]`: ตรวจสอบสิทธิ์ผ่าน `can_be_managed_by` ก่อนทำการอัปเดต
  - `delete_product(product_id, user) -> Tuple[bool, Optional[str]]`: ตรวจสอบสิทธิ์ก่อนลบสินค้า
  - `seed_data() -> None`: เตรียมข้อมูลผู้ใช้ Admin/User และสินค้าตั้งต้น

#### (3) คลาส `CartService`
- **Methods:**
  - `get_or_create_cart(user: User) -> Cart`: ดึงตะกร้าเดิม หรือสร้างตะกร้าใหม่ให้ผู้ใช้
  - `add_item(user, product_id, quantity) -> Tuple[...]`: ตรวจสอบสินค้าและสต็อก ก่อนเพิ่มเข้าสู่ตะกร้า
  - `remove_item(user, product_id) -> bool`: ลบสินค้าออกจากตะกร้าของผู้ใช้
  - `checkout(user: User) -> Tuple[...]`: ดำเนินการชำระเงินและเปลี่ยนสถานะตะกร้าเป็น Order ผ่าน `Order.create_from_cart`

---

### 2.3 [routes/](file:///c:/projects/shopea/routes/) (Presentation Controllers - Class-Based Views)
ทุก Controller ในโฟลเดอร์นี้สืบทอดจาก `flask.views.MethodView` ทำหน้าที่แยก HTTP Method (GET, POST) อย่างเป็นระเบียบ

| ไฟล์ | คลาส Controller | สืบทอดจาก | Methods | หน้าที่การทำงาน |
| :--- | :--- | :--- | :--- | :--- |
| [routes/index_view.py](file:///c:/projects/shopea/routes/index_view.py) | `IndexView` | `MethodView` | `get()` | จัดการหน้าแรก แสดงสินค้า Flash Sale หมวดหมู่ และค้นหาสินค้า |
| [routes/product_detail_view.py](file:///c:/projects/shopea/routes/product_detail_view.py) | `ProductDetailView` | `MethodView` | `get(product_id)` | แสดงรายละเอียดสินค้า และตรวจสอบว่าผู้ใช้ปัจจุบันมีสิทธิ์จัดการสินค้าหรือไม่ (`can_manage`) |
| [routes/add_product_view.py](file:///c:/projects/shopea/routes/add_product_view.py) | `AddProductView` | `MethodView` | `_require_user()`, `get()`, `post()` | ฟอร์มเพิ่มสินค้าใหม่ อัปโหลดไฟล์รูปภาพ และเรียก `ProductService.add_product` |
| [routes/edit_product_view.py](file:///c:/projects/shopea/routes/edit_product_view.py) | `EditProductView` | `MethodView` | `get(product_id)`, `post(product_id)` | ฟอร์มแก้ไขสินค้า ตรวจสอบสิทธิ์การเป็นเจ้าของสินค้า |
| [routes/edit_product_view.py](file:///c:/projects/shopea/routes/edit_product_view.py) | `DeleteProductView` | `MethodView` | `post(product_id)` | รับคำขอลบสินค้า |
| [routes/auth_views.py](file:///c:/projects/shopea/routes/auth_views.py) | `RegisterView` | `MethodView` | `get()`, `post()` | แสดงและประมวลผลฟอร์มสมัครสมาชิก |
| [routes/auth_views.py](file:///c:/projects/shopea/routes/auth_views.py) | `LoginView` | `MethodView` | `get()`, `post()` | แสดงและประมวลผลฟอร์มเข้าสู่ระบบ |
| [routes/auth_views.py](file:///c:/projects/shopea/routes/auth_views.py) | `LogoutView` | `MethodView` | `post()` | ประมวลผลการออกจากระบบ |
| [routes/cart_views.py](file:///c:/projects/shopea/routes/cart_views.py) | `CartView` | `MethodView` | `get()` | แสดงรายการสินค้าในตะกร้า |
| [routes/cart_views.py](file:///c:/projects/shopea/routes/cart_views.py) | `AddToCartView` | `MethodView` | `post(product_id)` | จัดการเพิ่มสินค้าลงตะกร้า หรือปุ่ม "ซื้อสินค้าเลย" (Buy Now) |
| [routes/cart_views.py](file:///c:/projects/shopea/routes/cart_views.py) | `CheckoutView` | `MethodView` | `post()` | ประมวลผลคำสั่งซื้อ Checkout |
| [routes/cart_views.py](file:///c:/projects/shopea/routes/cart_views.py) | `RemoveFromCartView` | `MethodView` | `post(product_id)` | ลบรายการสินค้าออกจากตะกร้า |

- **[routes/product_routes.py](file:///c:/projects/shopea/routes/product_routes.py):** จุดรวม Blueprint ของสินค้า ทำหน้าที่ผูก Route URL ต่าง ๆ เช่น `/product/<id>`, `/add_product`, `/product/<id>/edit` เข้ากับ Class View ข้างต้น
- **[routes/\_\_init\_\_.py](file:///c:/projects/shopea/routes/__init__.py):** สรุปการ Export ทุก Blueprint และ View Classes เพื่อให้เรียกใช้งานได้สะดวก

---

### 2.4 [config.py](file:///c:/projects/shopea/config.py) (Configuration Hierarchy)
ใช้หลักการ Inheritance เพื่อกำหนดค่าสภาพแวดล้อมที่แตกต่างกัน

```mermaid
classDiagram
    class Config {
        +SECRET_KEY
        +init_app(app)
    }
    class DevelopmentConfig {
        +DEBUG = True
        +MONGODB_HOST
    }
    class ProductionConfig {
        +DEBUG = False
        +MONGODB_HOST
    }
    Config <|-- DevelopmentConfig : สืบทอด (Inheritance)
    Config <|-- ProductionConfig : สืบทอด (Inheritance)
```

- **`Config` (Base Class):** กำหนดค่าพื้นฐานร่วมกัน เช่น `SECRET_KEY`, `init_app()`
- **`DevelopmentConfig` (Subclass):** สืบทอดจาก `Config` เพื่อเปิด `DEBUG = True` และชี้ฐานข้อมูลไปที่ `DEV_MONGO_URI`
- **`ProductionConfig` (Subclass):** สืบทอดจาก `Config` เพื่อปิดโหมดดีบัก และชี้ไปยัง Production Database

---

### 2.5 [main.py](file:///c:/projects/shopea/main.py) & [run.py](file:///c:/projects/shopea/run.py) (Bootstrap & Execution)
- **[main.py](file:///c:/projects/shopea/main.py):**
  - **ฟังก์ชัน `create_app(config_name)`:** นำ **Application Factory Pattern** มาใช้งาน ทำหน้าที่สร้าง instance ของ `Flask`, โหลดคอนฟิก, สร้างโฟลเดอร์สำหรับ upload, เชื่อมต่อ MongoDB (`connect()`), ลงทะเบียน Blueprints ทั้งหมด (`auth_bp`, `product_bp`, `cart_bp`) และเรียก `seed_data()`
- **[run.py](file:///c:/projects/shopea/run.py):**
  - จุดรันโปรแกรมหลัก ตรวจจับสภาพแวดล้อม และมีระบบเปิดเบราว์เซอร์อัตโนมัติเฉพาะใน Process หลัก (`WERKZEUG_RUN_MAIN`)

---

### 2.6 [utils.py](file:///c:/projects/shopea/utils.py) (Helper Functions)
- **ฟังก์ชัน `allowed_file(filename: str) -> bool`:** ฟังก์ชันตรวจสอบนามสกุลไฟล์รูปภาพ (`png`, `jpg`, `jpeg`, `gif`, `webp`)

---

## 3. สรุปความสอดคล้องกับหลัก OOP และ OOAD

| หลักการ (Principle) | จุดที่ถูกนำมาใช้ในโค้ด |
| :--- | :--- |
| **Encapsulation** | การห่อหุ้มตรรกะการคำนวณและกฎความปลอดภัยไว้ในตัว Model เอง (เช่น `User.check_password`, `Product.can_be_managed_by`, `Cart.get_total`) ข้อมูลจะไม่ถูกแก้ไขอย่างผิดกฎจากภายนอก |
| **Inheritance** | - Models สืบทอดจาก `Document` และ `EmbeddedDocument`<br>- Views ทั้งหมดสืบทอดจาก `MethodView`<br>- คอนฟิก `DevelopmentConfig`, `ProductionConfig` สืบทอดจาก `Config` |
| **Polymorphism** | เมธอด `get()` และ `post()` ในแต่ละ `MethodView` ถูกเรียกใช้งานตามมาตรฐานของ Flask Dispatching |
| **Single Responsibility (SRP)** | - Route/View รับผิดชอบแค่ Presentation และ HTTP Request<br>- Service รับผิดชอบ Use Case และ Transaction Flow<br>- Model รับผิดชอบข้อมูลและ Data Invariant |
| **Aggregate Root Pattern** | `Cart` จัดการ `CartItem`, `Order` จัดการ `OrderItem` มีการดูแลสต็อกและการ Rollback อย่างเป็นระบบ |
