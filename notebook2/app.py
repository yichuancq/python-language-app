from flask import Flask, render_template, request, redirect, url_for, session
from flask_mysqldb import MySQL
import MySQLdb.cursors
import re
from datetime import datetime
import secrets
import os

app = Flask(__name__)

# 配置数据库
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '123456'
app.config['MYSQL_DB'] = 'notebook_db'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'


# 初始化MySQL
mysql = MySQL(app)

# 生成安全的会话密钥
app.secret_key = secrets.token_hex(16)

# 确保中文显示正常
app.config['MYSQL_CHARSET'] = 'utf8mb4'

# 主页路由
@app.route('/')
def index():
    if 'loggedin' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

# 登录路由
@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ''
    if request.method == 'POST' and 'email' in request.form and 'password' in request.form:
        email = request.form['email']
        # 简单密码验证（实际应用中应使用哈希密码）
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE email = %s AND status = 1', (email,))
        user = cursor.fetchone()
        if user:
            session['loggedin'] = True
            session['id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            msg = '邮箱或密码不正确！'
    return render_template('login.html', msg=msg)

# 登出路由
@app.route('/logout')
def logout():
    session.pop('loggedin', None)
    session.pop('id', None)
    session.pop('username', None)
    return redirect(url_for('index'))

# 注册路由（简化版）
@app.route('/register', methods=['GET', 'POST'])
def register():
    msg = ''
    if request.method == 'POST' and 'username' in request.form and 'email' in request.form:
        username = request.form['username']
        email = request.form['email']
        gender = request.form['gender'] if 'gender' in request.form else 'other'
        
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
        user = cursor.fetchone()
        
        if user:
            msg = '邮箱已存在！'
        elif not re.match(r'[^@]+@[^@]+\.[^@]+', email):
            msg = '邮箱格式不正确！'
        else:
            cursor.execute('INSERT INTO users (username, gender, email) VALUES (%s, %s, %s)', (username, gender, email,))
            mysql.connection.commit()
            msg = '注册成功！请登录。'
            return redirect(url_for('login'))
    elif request.method == 'POST':
        msg = '请填写所有必填字段！'
    return render_template('register.html', msg=msg)

#仪表盘路由
@app.route('/dashboard')
def dashboard():
    if 'loggedin' in session:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # 获取用户的所有笔记本，并左连接父笔记本信息
        cursor.execute('''
            SELECT 
                n.*, 
                p.title AS parent_title 
            FROM 
                notebooks n 
            LEFT JOIN 
                notebooks p ON n.parent_id = p.id 
            WHERE 
                n.user_id = %s AND n.status = 1 
            ORDER BY 
                n.created_at DESC
        ''', (session['id'],))
        notebooks = cursor.fetchall()
        
        # 获取顶级笔记本（没有父节点的笔记本）
        cursor.execute('''
            SELECT * FROM notebooks 
            WHERE user_id = %s AND parent_id IS NULL AND status = 1 
            ORDER BY created_at DESC
        ''', (session['id'],))
        top_level_notebooks = cursor.fetchall()
        
        return render_template(
            'dashboard.html', 
            username=session['username'], 
            notebooks=notebooks, 
            top_level_notebooks=top_level_notebooks
        )
    return redirect(url_for('login'))
# # 仪表盘路由
# @app.route('/dashboard')
# def dashboard():
#     if 'loggedin' in session:
#         cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
#         cursor.execute('SELECT * FROM notebooks WHERE user_id = %s AND status = 1 ORDER BY created_at DESC', (session['id'],))
#         notebooks = cursor.fetchall()
        
#         # 获取顶级笔记本（没有父节点的笔记本）
#         cursor.execute('SELECT * FROM notebooks WHERE user_id = %s AND parent_id IS NULL AND status = 1 ORDER BY created_at DESC', (session['id'],))
#         top_level_notebooks = cursor.fetchall()
        
#         return render_template('dashboard.html', username=session['username'], notebooks=notebooks, top_level_notebooks=top_level_notebooks)
#     return redirect(url_for('login'))


# 添加笔记本路由
@app.route('/add_notebook', methods=['GET', 'POST'])
def add_notebook():
    if 'loggedin' in session:
        # 获取URL参数中的parent_id
        parent_id = request.args.get('parent_id', type=int)

        if request.method == 'POST' and 'title' in request.form and 'content' in request.form:
            title = request.form['title']
            content = request.form['content']
            parent_id = request.form['parent_id'] if 'parent_id' in request.form and request.form['parent_id'] != '' else None
            latitude = request.form['latitude'] if 'latitude' in request.form and request.form['latitude'] != '' else 0.0
            longitude = request.form['longitude'] if 'longitude' in request.form and request.form['longitude'] != '' else 0.0
            created_at = datetime.now()
            updated_at = datetime.now()
            
            cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
            cursor.execute('INSERT INTO notebooks (title, content, created_at, updated_at, parent_id, latitude, longitude, user_id) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)', 
                          (title, content, created_at, updated_at, parent_id, latitude, longitude, session['id'],))
            mysql.connection.commit()
            
            return redirect(url_for('dashboard'))
        
        # 获取所有父笔记本选项
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT id, title FROM notebooks WHERE user_id = %s AND status = 1 ORDER BY created_at DESC', (session['id'],))
        parent_options = cursor.fetchall()
        # 传递父ID 方法
        return render_template('add_notebook.html', parent_id=parent_id,  parent_options=parent_options)
    return redirect(url_for('login'))

# 编辑笔记本路由
@app.route('/edit_notebook/<int:id>', methods=['GET', 'POST'])
def edit_notebook(id):
    if 'loggedin' in session:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM notebooks WHERE id = %s AND user_id = %s AND status = 1', (id, session['id'],))
        notebook = cursor.fetchone()
        
        if not notebook:
            return "笔记本不存在或已删除！"
        
        if request.method == 'POST' and 'title' in request.form and 'content' in request.form:
            title = request.form['title']
            content = request.form['content']
            parent_id = request.form['parent_id'] if 'parent_id' in request.form and request.form['parent_id'] != '' else None
            latitude = request.form['latitude'] if 'latitude' in request.form and request.form['latitude'] != '' else notebook['latitude']
            longitude = request.form['longitude'] if 'longitude' in request.form and request.form['longitude'] != '' else notebook['longitude']
            updated_at = datetime.now()
            
            cursor.execute('UPDATE notebooks SET title = %s, content = %s, updated_at = %s, parent_id = %s, latitude = %s, longitude = %s WHERE id = %s AND user_id = %s', 
                          (title, content, updated_at, parent_id, latitude, longitude, id, session['id'],))
            mysql.connection.commit()
            
            return redirect(url_for('dashboard'))
        
        # 获取所有父笔记本选项
        cursor.execute('SELECT id, title FROM notebooks WHERE user_id = %s AND status = 1 AND id != %s ORDER BY created_at DESC', (session['id'], id,))
        parent_options = cursor.fetchall()
        
        return render_template('edit_notebook.html', notebook=notebook, parent_options=parent_options)
    return redirect(url_for('login'))

# 删除笔记本路由
@app.route('/delete_notebook/<int:id>')
def delete_notebook(id):
    if 'loggedin' in session:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # 检查笔记本是否存在且属于当前用户
        cursor.execute('SELECT * FROM notebooks WHERE id = %s AND user_id = %s AND status = 1', (id, session['id'],))
        notebook = cursor.fetchone()
        
        if not notebook:
            return "笔记本不存在或已删除！"
        
        # 逻辑删除（将状态设置为0）
        cursor.execute('UPDATE notebooks SET status = 0 WHERE id = %s AND user_id = %s', (id, session['id'],))
        mysql.connection.commit()
        
        # 同时删除所有子笔记本
        cursor.execute('UPDATE notebooks SET status = 0 WHERE parent_id = %s AND user_id = %s', (id, session['id'],))
        mysql.connection.commit()
        
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

# 查看笔记本详情路由
@app.route('/view_notebook/<int:id>')
def view_notebook(id):
    if 'loggedin' in session:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM notebooks WHERE id = %s AND user_id = %s AND status = 1', (id, session['id'],))
        notebook = cursor.fetchone()
        
        if not notebook:
            return "笔记本不存在或已删除！"
        
        # 获取父笔记本信息
        if notebook['parent_id']:
            cursor.execute('SELECT id, title FROM notebooks WHERE id = %s AND user_id = %s AND status = 1', (notebook['parent_id'], session['id'],))
            parent_notebook = cursor.fetchone()
        else:
            parent_notebook = None
        
        # 获取子笔记本信息
        cursor.execute('SELECT id, title, created_at FROM notebooks WHERE parent_id = %s AND user_id = %s AND status = 1 ORDER BY created_at DESC', (id, session['id'],))
        child_notebooks = cursor.fetchall()
        
        return render_template('view_notebook.html', notebook=notebook, parent_notebook=parent_notebook, child_notebooks=child_notebooks)
    return redirect(url_for('login'))

# 搜索笔记本路由
@app.route('/search', methods=['GET'])
def search():
    if 'loggedin' in session:
        keyword = request.args.get('keyword', '')
        
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        query = "SELECT * FROM notebooks WHERE user_id = %s AND status = 1 AND (title LIKE %s OR content LIKE %s)"
        cursor.execute(query, (session['id'], f'%{keyword}%', f'%{keyword}%',))
        notebooks = cursor.fetchall()
        
        return render_template('search_results.html', keyword=keyword, notebooks=notebooks)
    return redirect(url_for('login'))

# 获取某个笔记本下的所有子笔记本（递归）
@app.route('/sub_notebooks/<int:id>')
def sub_notebooks(id):
    if 'loggedin' in session:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # 获取根笔记本
        cursor.execute('SELECT * FROM notebooks WHERE id = %s AND user_id = %s AND status = 1', (id, session['id'],))
        root_notebook = cursor.fetchone()
        
        if not root_notebook:
            return "笔记本不存在或已删除！"
        
        # 递归获取所有子笔记本
        sub_notebook_list = []
        
        def get_children(parent_id, level=1):
            cursor.execute('SELECT * FROM notebooks WHERE parent_id = %s AND user_id = %s AND status = 1 ORDER BY created_at DESC', (parent_id, session['id'],))
            children = cursor.fetchall()
            for child in children:
                child['level'] = level
                sub_notebook_list.append(child)
                get_children(child['id'], level + 1)
        
        get_children(id)
        
        return render_template('sub_notebooks.html', root_notebook=root_notebook, sub_notebooks=sub_notebook_list)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)    