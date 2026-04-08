import mysql.connector
from mysql.connector import Error


def create_connection():
    try:
        connection = mysql.connector.connect(
            host='localhost',
            database='dbtest',
            user='root',
            password='123456'
        )
        if connection.is_connected():
            print('成功连接到 MySQL 数据库')
            return connection
    except Error as e:
        print(f"连接数据库时出现错误: {e}")
        return None


def create_table(connection):
    create_table_query = """
    CREATE TABLE IF NOT EXISTS products (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(255) NOT NULL,
        price DECIMAL(10, 2) NOT NULL,
        quantity INT NOT NULL
    )
    """
    try:
        cursor = connection.cursor()
        cursor.execute(create_table_query)
        connection.commit()
        print("商品表创建成功")
    except Error as e:
        print(f"创建表时出现错误: {e}")


def add_product(connection, name, price, quantity):
    insert_query = "INSERT INTO products (name, price, quantity) VALUES (%s, %s, %s)"
    try:
        cursor = connection.cursor()
        cursor.execute(insert_query, (name, price, quantity))
        connection.commit()
        print("商品添加成功")
    except Error as e:
        print(f"添加商品时出现错误: {e}")


def get_all_products(connection):
    select_query = "SELECT * FROM products"
    try:
        cursor = connection.cursor()
        cursor.execute(select_query)
        products = cursor.fetchall()
        for product in products:
            print(f"ID: {product[0]}, 名称: {product[1]}, 价格: {product[2]}, 数量: {product[3]}")
    except Error as e:
        print(f"查询商品时出现错误: {e}")


def update_product(connection, product_id, name, price, quantity):
    update_query = "UPDATE products SET name = %s, price = %s, quantity = %s WHERE id = %s"
    try:
        cursor = connection.cursor()
        cursor.execute(update_query, (name, price, quantity, product_id))
        connection.commit()
        print("商品信息更新成功")
    except Error as e:
        print(f"更新商品信息时出现错误: {e}")


def delete_product(connection, product_id):
    delete_query = "DELETE FROM products WHERE id = %s"
    try:
        cursor = connection.cursor()
        cursor.execute(delete_query, (product_id,))
        connection.commit()
        print("商品删除成功")
    except Error as e:
        print(f"删除商品时出现错误: {e}")


if __name__ == "__main__":
    connection = create_connection()
    if connection:
        create_table(connection)

        while True:
            print("\n商品管理系统菜单:")
            print("1. 添加商品")
            print("2. 查询所有商品")
            print("3. 更新商品信息")
            print("4. 删除商品")
            print("5. 退出")
            choice = input("请输入你的选择: ")

            if choice == '1':
                name = input("请输入商品名称: ")
                price = float(input("请输入商品价格: "))
                quantity = int(input("请输入商品数量: "))
                add_product(connection, name, price, quantity)
            elif choice == '2':
                get_all_products(connection)
            elif choice == '3':
                product_id = int(input("请输入要更新的商品 ID: "))
                name = input("请输入新的商品名称: ")
                price = float(input("请输入新的商品价格: "))
                quantity = int(input("请输入新的商品数量: "))
                update_product(connection, product_id, name, price, quantity)
            elif choice == '4':
                product_id = int(input("请输入要删除的商品 ID: "))
                delete_product(connection, product_id)
            elif choice == '5':
                print("退出商品管理系统")
                break
            else:
                print("无效的选择，请重新输入。")

        connection.close()
    