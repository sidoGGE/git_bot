import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

def get_conn():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        database=os.getenv("DB_NAME")
    )

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    # Users and subscription
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id BIGINT PRIMARY KEY,
        username VARCHAR(255),
        started_at DATE,
        sub_until DATE NULL
    )
    """)
    # Menu items
    cur.execute("""
    CREATE TABLE IF NOT EXISTS menu_items (
        id INT AUTO_INCREMENT PRIMARY KEY,
        category VARCHAR(100) NOT NULL,
        name VARCHAR(100) NOT NULL,
        description VARCHAR(255),
        price DECIMAL(10,2) NOT NULL,
        image_url TEXT
    )
    """)
    # Orders
    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id BIGINT NOT NULL,
        total DECIMAL(10,2) NOT NULL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    # Order items
    cur.execute("""
    CREATE TABLE IF NOT EXISTS order_items (
        id INT AUTO_INCREMENT PRIMARY KEY,
        order_id INT NOT NULL,
        item_id INT NOT NULL,
        quantity INT NOT NULL,
        price_at DECIMAL(10,2) NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id),
        FOREIGN KEY (item_id) REFERENCES menu_items(id)
    )
    """)
    conn.commit()
    conn.close()

def seed_menu_if_needed():
    from datetime import datetime
    if os.getenv("SEED_MENU", "false").lower() != "true":
        return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM menu_items")
    count = cur.fetchone()[0]
    if count > 0:
        conn.close()
        return

    # Royalty-free images (replace as you prefer)
    items = [
        # Burgers
        ("Burgers", "Big Classic", "Double beef, cheese, sauce", 650.00,
         "https://images.unsplash.com/photo-1550547660-d9450f859349"),
        ("Burgers", "Chicken Deluxe", "Crispy chicken, lettuce, mayo", 590.00,
         "https://images.unsplash.com/photo-1568901346375-23c9450c58cd"),
        ("Burgers", "Cheese Burger", "Beef patty, cheese, pickles", 450.00,
         "https://images.unsplash.com/photo-1550547660-1d6300f6c1b9"),
        # Sides
        ("Sides", "French Fries", "Golden crispy fries", 250.00,
         "https://images.unsplash.com/photo-1541599188778-cdc73298e8f8"),
        ("Sides", "Chicken Nuggets 6pc", "Crispy nuggets", 420.00,
         "https://images.unsplash.com/photo-1604908554023-268f9b7e9a1a"),
        # Drinks
        ("Drinks", "Coca-Cola 33cl", "Chilled soft drink", 180.00,
         "https://images.unsplash.com/photo-1551024709-8f23befc6cf7"),
        ("Drinks", "Orange Juice", "Freshly squeezed taste", 220.00,
         "https://images.unsplash.com/photo-1551024709-4afc87d5d0b4"),
        # Desserts
        ("Desserts", "Chocolate Sundae", "Soft serve, chocolate sauce", 300.00,
         "https://images.unsplash.com/photo-1505253716362-afaea1f1cf54"),
        ("Desserts", "Apple Pie", "Warm apple filling", 280.00,
         "https://images.unsplash.com/photo-1519681393784-d120267933ba"),
    ]
    cur.executemany("""
      INSERT INTO menu_items (category, name, description, price, image_url)
      VALUES (%s, %s, %s, %s, %s)
    """, items)
    conn.commit()
    conn.close()