from flask import Flask, request, jsonify, render_template, send_from_directory
import sqlite3
import os
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__, static_folder='.', static_url_path='')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max upload size

# Ensure the upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database initialization
def init_db():
    conn = sqlite3.connect('orders.db')
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT NOT NULL,
        address TEXT NOT NULL,
        product_type TEXT NOT NULL,
        materials TEXT,
        price REAL NOT NULL,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS order_files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        file_name TEXT NOT NULL,
        file_path TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (order_id) REFERENCES orders (id)
    )
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/submit_order', methods=['POST'])
def submit_order():
    try:
        # Check if the post request has the file part
        if 'files' not in request.files:
            return jsonify({'success': False, 'message': 'No file part'})
        
        files = request.files.getlist('files')
        
        # Extract form data
        full_name = request.form.get('fullName')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        product_type = request.form.get('productType')
        materials = request.form.get('materials')
        price = request.form.get('totalPrice')
        notes = request.form.get('notes')
        
        # Insert order into database
        conn = sqlite3.connect('orders.db')
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO orders (full_name, email, phone, address, product_type, materials, price, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (full_name, email, phone, address, product_type, materials, price, notes))
        order_id = cursor.lastrowid
        
        # Save files and insert file info into database
        for file in files:
            if file.filename == '':
                continue
            
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            file_size = os.path.getsize(file_path)
            
            cursor.execute('''
            INSERT INTO order_files (order_id, file_name, file_path, file_size)
            VALUES (?, ?, ?, ?)
            ''', (order_id, filename, file_path, file_size))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Order submitted successfully'})
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/admin')
def admin():
    conn = sqlite3.connect('orders.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM orders ORDER BY created_at DESC")
    orders = cursor.fetchall()
    
    # Get files for each order
    for order in orders:
        cursor.execute("SELECT * FROM order_files WHERE order_id = ?", (order['id'],))
        order['files'] = cursor.fetchall()
    
    conn.close()
    
    return render_template('admin.html', orders=orders)

@app.route('/order/<int:order_id>')
def order_details(order_id):
    conn = sqlite3.connect('orders.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order = cursor.fetchone()
    
    if order is None:
        return "Order not found", 404
    
    cursor.execute("SELECT * FROM order_files WHERE order_id = ?", (order_id,))
    order['files'] = cursor.fetchall()
    
    conn.close()
    
    return render_template('order_details.html', order=order)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)