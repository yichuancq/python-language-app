from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
import re
from datetime import datetime
import random
import string

app = Flask(__name__)

# 配置数据库
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '123456'
app.config['MYSQL_DB'] = 'notebook_db'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

# 初始化MySQL
mysql = MySQL(app)

# 会话密钥
app.secret_key = 'your_secret_key'

# 生成随机经纬度
def generate_coordinates():
    lat = round(random.uniform(-90, 90), 6)
    lng = round(random.uniform(-180, 180), 6)
    return (lat, lng)

# 生成随机字符串
def random_string(length=10):
    return ''.join(random.choice(string.ascii_letters) for i in range(length))

# 初始化数据库
def init_db():
    try:
        # 创建用户表
        with app.app_context():
            cursor = mysql.connection.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    username VARCHAR(255) NOT NULL,
                    gender ENUM('male', 'female', 'other') NOT NULL,
                    status TINYINT NOT NULL DEFAULT 1,
                    email VARCHAR(255) NOT NULL UNIQUE
                )
            ''')
            
            # 创建笔记本表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS notebooks (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    title VARCHAR(255) NOT NULL,
                    content TEXT NOT NULL,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL,
                    parent_id INT DEFAULT NULL,
                    latitude DECIMAL(10, 6) NOT NULL,
                    longitude DECIMAL(10, 6) NOT NULL,
                    user_id INT NOT NULL,
                    status TINYINT NOT NULL DEFAULT 1,
                    FOREIGN KEY (user_id) REFERENCES users(id),
                    FOREIGN KEY (parent_id) REFERENCES notebooks(id)
                )
            ''')
            mysql.connection.commit()
    except Exception as e:
        print(f"Error initializing database: {e}")

# 创建模拟数据
def create_sample_data():
    try:
        with app.app_context():
            cursor = mysql.connection.cursor()
            
            # 检查是否需要添加模拟数据
            cursor.execute('SELECT COUNT(*) as count FROM users')
            user_count = cursor.fetchone()['count']
            
            if user_count == 0:
                # 添加5个模拟用户
                genders = ['male', 'female', 'other']
                for i in range(1, 6):
                    username = f'user{i}'
                    gender = random.choice(genders)
                    email = f'user{i}@example.com'
                    cursor.execute('INSERT INTO users (username, gender, email) VALUES (%s, %s, %s)', 
                                  (username, gender, email))
                
                mysql.connection.commit()
                
                # 为每个用户添加10个笔记本
                cursor.execute('SELECT id FROM users')
                users = cursor.fetchall()
                
                for user in users:
                    user_id = user['id']
                    main_notebooks = []
                    
                    # 创建5个主笔记本
                    for j in range(5):
                        title = f'Main Notebook {j+1} for User {user_id}'
                        content = f'Content for main notebook {j+1} of user {user_id}'
                        now = datetime.now()
                        lat, lng = generate_coordinates()
                        
                        cursor.execute('''
                            INSERT INTO notebooks (title, content, created_at, updated_at, 
                                                  latitude, longitude, user_id)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ''', (title, content, now, now, lat, lng, user_id))
                        
                        notebook_id = cursor.lastrowid
                        main_notebooks.append(notebook_id)
                    
                    # 为每个主笔记本创建子笔记本
                    for main_id in main_notebooks:
                        for k in range(2):
                            title = f'Sub Notebook {k+1} for Main {main_id}'
                            content = f'Content for sub notebook {k+1} of main {main_id}'
                            now = datetime.now()
                            lat, lng = generate_coordinates()
                            
                            cursor.execute('''
                                INSERT INTO notebooks (title, content, created_at, updated_at, 
                                                      parent_id, latitude, longitude, user_id)
                                VALUES (%s, %s, %s, %s, %s, %s, %s)
                            ''', (title, content, now, now, main_id, lat, lng, user_id))
                
                mysql.connection.commit()
    except Exception as e:
        print(f"Error creating sample data: {e}")

# 初始化应用
with app.app_context():
    init_db()
    create_sample_data()

# 登录页面
@app.route('/')
def login():
    return render_template('login.html')

# 登录验证
@app.route('/authenticate', methods=['POST'])
def authenticate():
    email = request.form['email']
    
    cursor = mysql.connection.cursor()
    cursor.execute('SELECT * FROM users WHERE email = %s AND status = 1', (email,))
    user = cursor.fetchone()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return redirect(url_for('dashboard'))
    else:
        flash('Invalid email. Please try again.')
        return redirect(url_for('login'))

# 登出
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    return redirect(url_for('login'))

# 仪表盘
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    # 获取用户的顶级笔记本
    cursor = mysql.connection.cursor()
    cursor.execute('''
        SELECT * FROM notebooks 
        WHERE user_id = %s AND parent_id IS NULL AND status = 1
        ORDER BY created_at DESC
    ''', (user_id,))
    notebooks = cursor.fetchall()
    
    return render_template('dashboard.html', notebooks=notebooks)

@app.route('/add_notebook', methods=['GET', 'POST'])
def add_notebook():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        parent_id = request.form.get('parent_id') or None
        lat, lng = generate_coordinates()
        now = datetime.now()
        
        cursor = mysql.connection.cursor()
        try:
            if parent_id:
                # 验证父笔记本属于当前用户
                cursor.execute('SELECT id FROM notebooks WHERE id = %s AND user_id = %s', 
                              (parent_id, user_id))
                parent = cursor.fetchone()
                if not parent:
                    flash('Invalid parent notebook selection')
                    return redirect(url_for('add_notebook'))
                
                # 有父节点的情况
                cursor.execute('''
                    INSERT INTO notebooks (title, content, created_at, updated_at, 
                                          parent_id, latitude, longitude, user_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ''', (title, content, now, now, parent_id, lat, lng, user_id))
            else:
                # 无父节点的情况 - 确保占位符数量与参数数量一致
                cursor.execute('''
                    INSERT INTO notebooks (title, content, created_at, updated_at, 
                                          parent_id, latitude, longitude, user_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ''', (title, content, now, now, None, lat, lng, user_id))
            
            mysql.connection.commit()
            flash('Notebook added successfully')
            return redirect(url_for('dashboard'))
        except Exception as e:
            mysql.connection.rollback()
            flash(f'Error adding notebook: {str(e)}')
            return redirect(url_for('add_notebook'))
    
    # 获取用户的顶级笔记本作为可能的父笔记本选项
    cursor = mysql.connection.cursor()
    cursor.execute('''
        SELECT id, title FROM notebooks 
        WHERE user_id = %s AND parent_id IS NULL AND status = 1
        ORDER BY created_at DESC
    ''', (user_id,))
    parent_options = cursor.fetchall()
    
    return render_template('add_notebook.html', parent_options=parent_options)

# 查看笔记本
@app.route('/view_notebook/<int:id>')
def view_notebook(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    cursor = mysql.connection.cursor()
    cursor.execute('SELECT * FROM notebooks WHERE id = %s AND user_id = %s AND status = 1', 
                  (id, user_id))
    notebook = cursor.fetchone()
    
    if not notebook:
        flash('Notebook not found')
        return redirect(url_for('dashboard'))
    
    # 获取子笔记本
    cursor.execute('SELECT * FROM notebooks WHERE parent_id = %s AND status = 1 ORDER BY created_at DESC', 
                  (id,))
    children = cursor.fetchall()
    
    return render_template('view_notebook.html', notebook=notebook, children=children)

# 搜索笔记本
@app.route('/search', methods=['GET', 'POST'])
def search_notebook():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    if request.method == 'POST':
        query = request.form['query']
        
        cursor = mysql.connection.cursor()
        cursor.execute('''
            SELECT * FROM notebooks 
            WHERE user_id = %s AND status = 1 AND 
            (title LIKE %s OR content LIKE %s)
            ORDER BY created_at DESC
        ''', (user_id, f'%{query}%', f'%{query}%'))
        notebooks = cursor.fetchall()
        
        return render_template('search_results.html', notebooks=notebooks, query=query)
    
    return render_template('search.html')

if __name__ == '__main__':
    app.run(debug=True)


# 模拟用户
# user1@example.com
# user2@example.com
# user3@example.com
# user4@example.com
# user5@example.com