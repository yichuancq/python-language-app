# import tkinter as tk
# from tkinter import messagebox
# import threading
# import random
# from flask import Flask, request, jsonify
# from webview import create_window, start
import tkinter as tk
from tkinter import messagebox
import threading
import random
from flask import Flask, request, jsonify
from webview import create_window, start

# Flask后端应用
app = Flask(__name__)

# 生成模拟图书数据 (200条)
books = []
genres = ["小说", "科技", "历史", "哲学", "艺术", "经济", "心理学", "计算机"]
authors = ["张三", "李四", "王五", "赵六", "钱七", "孙八", "周九", "吴十"]

for i in range(1, 201):
    book = {
        "id": i,
        "title": f"图书标题{i}",
        "author": random.choice(authors),
        "year": random.randint(1990, 2023),
        "genre": random.choice(genres),
        "rating": round(random.uniform(3.0, 5.0), 1),
        "description": f"这是一本关于{random.choice(genres)}的图书，由{random.choice(authors)}撰写于{random.randint(1990, 2023)}年。"
    }
    books.append(book)

# 获取分页图书数据
@app.route('/api/books', methods=['GET'])
def get_books():
    page = int(request.args.get('page', 1))
    per_page = 50
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    
    paginated_books = books[start_idx:end_idx]
    total_pages = len(books) // per_page + (1 if len(books) % per_page != 0 else 0)
    
    return jsonify({
        "books": paginated_books,
        "current_page": page,
        "total_pages": total_pages
    })

# 批量删除图书
@app.route('/api/books', methods=['DELETE'])
def delete_books():
    data = request.json
    book_ids = data.get('ids', [])
    
    if not book_ids:
        return jsonify({"success": False, "message": "未选择要删除的图书"})
    
    global books
    books = [book for book in books if book['id'] not in book_ids]
    
    return jsonify({"success": True, "message": f"成功删除{len(book_ids)}本图书"})

# 提供HTML文件
@app.route('/')
def index():
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>图书信息管理</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f8f9fa;
            margin: 0;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
            padding: 20px;
        }
        .header {
            margin-bottom: 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .header h1 {
            color: #333;
            margin: 0;
        }
        .toolbar {
            margin-bottom: 15px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .btn {
            padding: 8px 15px;
            background-color: #4a90e2;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            transition: background-color 0.3s;
            font-size: 14px;
        }
        .btn:hover {
            background-color: #3a7bd5;
        }
        .btn-danger {
            background-color: #e74c3c;
        }
        .btn-danger:hover {
            background-color: #c0392b;
        }
        .table-container {
            overflow-x: auto;
        }
        .book-table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }
        .book-table th, .book-table td {
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        .book-table th {
            background-color: #f2f2f2;
            font-weight: 600;
        }
        .book-table tr:hover {
            background-color: #f5f5f5;
        }
        .book-table tr.selected {
            background-color: #e0f2f1;
        }
        .pagination {
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 5px;
            margin-top: 20px;
        }
        .pagination button {
            padding: 8px 12px;
            border: 1px solid #ddd;
            border-radius: 4px;
            background-color: white;
            cursor: pointer;
            transition: background-color 0.3s;
        }
        .pagination button:hover {
            background-color: #f5f5f5;
        }
        .pagination button.active {
            background-color: #4a90e2;
            color: white;
            border-color: #4a90e2;
        }
        .loading {
            text-align: center;
            padding: 20px;
            font-size: 18px;
            color: #666;
        }
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px;
            border-radius: 4px;
            color: white;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            z-index: 100;
            opacity: 0;
            transition: opacity 0.3s;
        }
        .notification.success {
            background-color: #2ecc71;
        }
        .notification.error {
            background-color: #e74c3c;
        }
        .notification.show {
            opacity: 1;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>图书信息管理</h1>
        </div>
        
        <div class="toolbar">
            <div>
                <button id="deleteSelected" class="btn btn-danger">删除选中项</button>
            </div>
            <div>
                <span id="selectionInfo">已选择: 0 本图书</span>
            </div>
        </div>
        
        <div class="table-container">
            <table id="bookTable" class="book-table">
                <thead>
                    <tr>
                        <th><input type="checkbox" id="selectAll"></th>
                        <th>ID</th>
                        <th>书名</th>
                        <th>作者</th>
                        <th>年份</th>
                        <th>类别</th>
                        <th>评分</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td colspan="7" class="loading">加载中...</td>
                    </tr>
                </tbody>
            </table>
        </div>
        
        <div id="pagination" class="pagination"></div>
    </div>

    <div id="notification" class="notification"></div>

    <script>
        let currentPage = 1;
        let totalPages = 1;
        let selectedBooks = new Set();
        
        // 加载图书数据
        async function loadBooks(page = 1) {
            try {
                const response = await fetch(`/api/books?page=${page}`);
                const data = await response.json();
                
                renderBooks(data.books);
                renderPagination(data.current_page, data.total_pages);
                
                currentPage = data.current_page;
                totalPages = data.total_pages;
            } catch (error) {
                showNotification('加载失败，请重试', 'error');
                console.error('Error loading books:', error);
            }
        }
        
        // 渲染图书表格
        function renderBooks(books) {
            const tableBody = document.querySelector('#bookTable tbody');
            tableBody.innerHTML = '';
            
            if (books.length === 0) {
                const emptyRow = document.createElement('tr');
                emptyRow.innerHTML = `<td colspan="7" class="loading">没有找到图书</td>`;
                tableBody.appendChild(emptyRow);
                return;
            }
            
            books.forEach(book => {
                const row = document.createElement('tr');
                const isSelected = selectedBooks.has(book.id);
                row.className = isSelected ? 'selected' : '';
                
                row.innerHTML = `
                    <td><input type="checkbox" class="book-select" data-id="${book.id}" ${isSelected ? 'checked' : ''}></td>
                    <td>${book.id}</td>
                    <td>${book.title}</td>
                    <td>${book.author}</td>
                    <td>${book.year}</td>
                    <td>${book.genre}</td>
                    <td><span style="color: #ff9800; font-weight: bold;">${book.rating}</span></td>
                `;
                
                tableBody.appendChild(row);
                
                // 添加行点击事件
                row.addEventListener('click', (e) => {
                    if (e.target.type !== 'checkbox') {
                        const checkbox = row.querySelector('input[type="checkbox"]');
                        checkbox.checked = !checkbox.checked;
                        toggleBookSelection(book.id, checkbox.checked);
                    }
                });
                
                // 添加复选框点击事件
                const checkbox = row.querySelector('input[type="checkbox"]');
                checkbox.addEventListener('change', () => {
                    toggleBookSelection(book.id, checkbox.checked);
                });
            });
            
            updateSelectionInfo();
        }
        
        // 切换图书选择状态
        function toggleBookSelection(bookId, isSelected) {
            if (isSelected) {
                selectedBooks.add(bookId);
            } else {
                selectedBooks.delete(bookId);
            }
            
            // 更新行样式
            const row = document.querySelector(`.book-select[data-id="${bookId}"]`).closest('tr');
            if (row) {
                row.className = isSelected ? 'selected' : '';
            }
            
            updateSelectionInfo();
        }
        
        // 更新选择信息
        function updateSelectionInfo() {
            const count = selectedBooks.size;
            document.getElementById('selectionInfo').textContent = `已选择: ${count} 本图书`;
            
            // 更新全选框状态
            const checkboxes = document.querySelectorAll('.book-select');
            const allChecked = checkboxes.length > 0 && Array.from(checkboxes).every(cb => cb.checked);
            document.getElementById('selectAll').checked = allChecked;
        }
        
        // 全选/取消全选
        document.getElementById('selectAll').addEventListener('change', function() {
            const isChecked = this.checked;
            const checkboxes = document.querySelectorAll('.book-select');
            
            checkboxes.forEach(checkbox => {
                checkbox.checked = isChecked;
                toggleBookSelection(parseInt(checkbox.dataset.id), isChecked);
            });
        });
        
        // 删除选中的图书
        document.getElementById('deleteSelected').addEventListener('click', async function() {
            if (selectedBooks.size === 0) {
                showNotification('请先选择要删除的图书', 'error');
                return;
            }
            
            if (!confirm(`确定要删除选中的 ${selectedBooks.size} 本图书吗？`)) {
                return;
            }
            
            try {
                const response = await fetch('/api/books', {
                    method: 'DELETE',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ ids: Array.from(selectedBooks) })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    showNotification(data.message, 'success');
                    selectedBooks.clear();
                    loadBooks(currentPage);
                } else {
                    showNotification(data.message, 'error');
                }
            } catch (error) {
                showNotification('删除失败，请重试', 'error');
                console.error('Error deleting books:', error);
            }
        });
        
        // 渲染分页控件
        function renderPagination(currentPage, totalPages) {
            const pagination = document.getElementById('pagination');
            pagination.innerHTML = '';
            
            // 添加首页按钮
            addPageButton(1);
            
            // 添加省略号和页码
            if (totalPages <= 7) {
                // 页数少于等于7，显示所有页码
                for (let i = 2; i < totalPages; i++) {
                    addPageButton(i);
                }
            } else {
                // 页数大于7，显示部分页码
                if (currentPage <= 4) {
                    // 当前页在前4页，显示前5页和最后一页
                    for (let i = 2; i <= 5; i++) {
                        addPageButton(i);
                    }
                    addEllipsis();
                    addPageButton(totalPages);
                } else if (currentPage >= totalPages - 3) {
                    // 当前页在后4页，显示第一页和后5页
                    addPageButton(2);
                    addEllipsis();
                    for (let i = totalPages - 4; i < totalPages; i++) {
                        addPageButton(i);
                    }
                } else {
                    // 当前页在中间，显示第一页、当前页前后各2页、最后一页
                    addPageButton(2);
                    addEllipsis();
                    for (let i = currentPage - 2; i <= currentPage + 2; i++) {
                        addPageButton(i);
                    }
                    addEllipsis();
                    addPageButton(totalPages);
                }
            }
            
            // 添加尾页按钮
            if (totalPages > 1) {
                addPageButton(totalPages);
            }
            
            // 添加页面按钮
            function addPageButton(pageNum) {
                const button = document.createElement('button');
                button.textContent = pageNum;
                button.className = pageNum === currentPage ? 'active' : '';
                button.addEventListener('click', () => loadBooks(pageNum));
                pagination.appendChild(button);
            }
            
            // 添加省略号
            function addEllipsis() {
                const ellipsis = document.createElement('span');
                ellipsis.textContent = '...';
                ellipsis.style.margin = '0 5px';
                pagination.appendChild(ellipsis);
            }
        }
        
        // 显示通知
        function showNotification(message, type) {
            const notification = document.getElementById('notification');
            notification.textContent = message;
            notification.className = `notification ${type}`;
            
            // 显示通知
            setTimeout(() => {
                notification.classList.add('show');
            }, 100);
            
            // 3秒后隐藏通知
            setTimeout(() => {
                notification.classList.remove('show');
            }, 3000);
        }
        
        // 初始化加载
        document.addEventListener('DOMContentLoaded', () => {
            loadBooks();
        });
    </script>
</body>
</html>"""

# 使用webview创建应用窗口
def run_webview_app():
    window = create_window("图书信息管理", "http://127.0.0.1:5000")
    start()

if __name__ == "__main__":
    # 在单独的线程中启动Flask服务器
    server_thread = threading.Thread(target=app.run, kwargs={'host': '127.0.0.1', 'port': 5000, 'debug': False})
    server_thread.daemon = True
    server_thread.start()
    
    # 启动WebView应用
    run_webview_app()    
# # Flask后端应用
# app = Flask(__name__)

# # 生成模拟图书数据 (200条)
# books = []
# genres = ["小说", "科技", "历史", "哲学", "艺术", "经济", "心理学", "计算机"]
# authors = ["张三", "李四", "王五", "赵六", "钱七", "孙八", "周九", "吴十"]

# for i in range(1, 201):
#     book = {
#         "id": i,
#         "title": f"图书标题{i}",
#         "author": random.choice(authors),
#         "year": random.randint(1990, 2023),
#         "genre": random.choice(genres),
#         "rating": round(random.uniform(3.0, 5.0), 1),
#         "description": f"这是一本关于{random.choice(genres)}的图书，由{random.choice(authors)}撰写于{random.randint(1990, 2023)}年。"
#     }
#     books.append(book)

# # 获取分页图书数据
# @app.route('/api/books', methods=['GET'])
# def get_books():
#     page = int(request.args.get('page', 1))
#     per_page = 50
#     start_idx = (page - 1) * per_page
#     end_idx = start_idx + per_page
    
#     paginated_books = books[start_idx:end_idx]
#     total_pages = len(books) // per_page + (1 if len(books) % per_page != 0 else 0)
    
#     return jsonify({
#         "books": paginated_books,
#         "current_page": page,
#         "total_pages": total_pages
#     })

# # 提供HTML文件
# @app.route('/')
# def index():
#     return """<!DOCTYPE html>
# <html lang="zh-CN">
# <head>
#     <meta charset="UTF-8">
#     <meta name="viewport" content="width=device-width, initial-scale=1.0">
#     <title>图书信息展示</title>
#     <style>
#         body {
#             font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
#             background-color: #f8f9fa;
#             margin: 0;
#             padding: 20px;
#         }
#         .container {
#             max-width: 1200px;
#             margin: 0 auto;
#             background-color: white;
#             border-radius: 8px;
#             box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
#             padding: 20px;
#         }
#         .header {
#             text-align: center;
#             margin-bottom: 30px;
#         }
#         .header h1 {
#             color: #333;
#             margin-bottom: 10px;
#         }
#         .header p {
#             color: #666;
#         }
#         .book-list {
#             display: grid;
#             grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
#             gap: 20px;
#             margin-bottom: 30px;
#         }
#         .book-card {
#             border: 1px solid #eee;
#             border-radius: 6px;
#             padding: 15px;
#             transition: transform 0.3s ease;
#         }
#         .book-card:hover {
#             transform: translateY(-5px);
#             box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
#         }
#         .book-title {
#             font-size: 18px;
#             font-weight: bold;
#             color: #333;
#             margin-bottom: 8px;
#         }
#         .book-info {
#             font-size: 14px;
#             color: #666;
#             margin-bottom: 5px;
#         }
#         .book-rating {
#             color: #ff9800;
#             font-weight: bold;
#         }
#         .pagination {
#             display: flex;
#             justify-content: center;
#             align-items: center;
#             gap: 5px;
#             margin-top: 20px;
#         }
#         .pagination button {
#             padding: 8px 12px;
#             border: 1px solid #ddd;
#             border-radius: 4px;
#             background-color: white;
#             cursor: pointer;
#             transition: background-color 0.3s;
#         }
#         .pagination button:hover {
#             background-color: #f5f5f5;
#         }
#         .pagination button.active {
#             background-color: #4a90e2;
#             color: white;
#             border-color: #4a90e2;
#         }
#         .loading {
#             text-align: center;
#             padding: 20px;
#             font-size: 18px;
#             color: #666;
#         }
#     </style>
# </head>
# <body>
#     <div class="container">
#         <div class="header">
#             <h1>图书信息展示</h1>
#             <p>浏览我们丰富的图书收藏，共200本图书，每页显示50本</p>
#         </div>
        
#         <div id="bookList" class="book-list">
#             <div class="loading">加载中...</div>
#         </div>
        
#         <div id="pagination" class="pagination"></div>
#     </div>

#     <script>
#         let currentPage = 1;
#         let totalPages = 1;
        
#         // 加载图书数据
#         async function loadBooks(page = 1) {
#             try {
#                 const response = await fetch(`/api/books?page=${page}`);
#                 const data = await response.json();
                
#                 renderBooks(data.books);
#                 renderPagination(data.current_page, data.total_pages);
                
#                 currentPage = data.current_page;
#                 totalPages = data.total_pages;
#             } catch (error) {
#                 document.getElementById('bookList').innerHTML = 
#                     '<div class="loading" style="color: red;">加载失败，请重试</div>';
#                 console.error('Error loading books:', error);
#             }
#         }
        
#         // 渲染图书列表
#         function renderBooks(books) {
#             const bookList = document.getElementById('bookList');
#             bookList.innerHTML = '';
            
#             if (books.length === 0) {
#                 bookList.innerHTML = '<div class="loading">没有找到图书</div>';
#                 return;
#             }
            
#             books.forEach(book => {
#                 const bookCard = document.createElement('div');
#                 bookCard.className = 'book-card';
#                 bookCard.innerHTML = `
#                     <div class="book-title">${book.title}</div>
#                     <div class="book-info">作者: ${book.author}</div>
#                     <div class="book-info">出版年份: ${book.year}</div>
#                     <div class="book-info">类别: ${book.genre}</div>
#                     <div class="book-info">评分: <span class="book-rating">${book.rating}</span></div>
#                     <div class="book-info" style="font-size: 13px; color: #888;">${book.description}</div>
#                 `;
#                 bookList.appendChild(bookCard);
#             });
#         }
        
#         // 渲染分页控件
#         function renderPagination(currentPage, totalPages) {
#             const pagination = document.getElementById('pagination');
#             pagination.innerHTML = '';
            
#             // 添加首页按钮
#             addPageButton(1);
            
#             // 添加省略号和页码
#             if (totalPages <= 7) {
#                 // 页数少于等于7，显示所有页码
#                 for (let i = 2; i < totalPages; i++) {
#                     addPageButton(i);
#                 }
#             } else {
#                 // 页数大于7，显示部分页码
#                 if (currentPage <= 4) {
#                     // 当前页在前4页，显示前5页和最后一页
#                     for (let i = 2; i <= 5; i++) {
#                         addPageButton(i);
#                     }
#                     addEllipsis();
#                     addPageButton(totalPages);
#                 } else if (currentPage >= totalPages - 3) {
#                     // 当前页在后4页，显示第一页和后5页
#                     addPageButton(2);
#                     addEllipsis();
#                     for (let i = totalPages - 4; i < totalPages; i++) {
#                         addPageButton(i);
#                     }
#                 } else {
#                     // 当前页在中间，显示第一页、当前页前后各2页、最后一页
#                     addPageButton(2);
#                     addEllipsis();
#                     for (let i = currentPage - 2; i <= currentPage + 2; i++) {
#                         addPageButton(i);
#                     }
#                     addEllipsis();
#                     addPageButton(totalPages);
#                 }
#             }
            
#             // 添加尾页按钮
#             if (totalPages > 1) {
#                 addPageButton(totalPages);
#             }
            
#             // 添加页面按钮
#             function addPageButton(pageNum) {
#                 const button = document.createElement('button');
#                 button.textContent = pageNum;
#                 button.className = pageNum === currentPage ? 'active' : '';
#                 button.addEventListener('click', () => loadBooks(pageNum));
#                 pagination.appendChild(button);
#             }
            
#             // 添加省略号
#             function addEllipsis() {
#                 const ellipsis = document.createElement('span');
#                 ellipsis.textContent = '...';
#                 ellipsis.style.margin = '0 5px';
#                 pagination.appendChild(ellipsis);
#             }
#         }
        
#         // 初始化加载
#         document.addEventListener('DOMContentLoaded', () => {
#             loadBooks();
#         });
#     </script>
# </body>
# </html>"""

# # 使用webview创建应用窗口
# def run_webview_app():
#     window = create_window("图书信息展示", "http://127.0.0.1:5000")
#     start()

# if __name__ == "__main__":
#     # 在单独的线程中启动Flask服务器
#     server_thread = threading.Thread(target=app.run, kwargs={'host': '127.0.0.1', 'port': 5000, 'debug': False})
#     server_thread.daemon = True
#     server_thread.start()
    
#     # 启动WebView应用
#     run_webview_app()    