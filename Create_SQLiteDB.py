import sqlite3

# Create database (if it doesn't exist)
connection = sqlite3.connect("sales.db")

cursor = connection.cursor()

# Create Customers table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS Customers (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT,
        age INTEGER
    )
""")

# Create Orders table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS Orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER,
        product TEXT,
        price REAL,
        FOREIGN KEY (customer_id) REFERENCES Customers(id)
    )
""")

# Create Products table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS Products (
        product_id INTEGER PRIMARY KEY,
        name TEXT,
        price REAL,
        stock INTEGER
    )
""")

connection.commit()
connection.close()

print("Database created successfully!")