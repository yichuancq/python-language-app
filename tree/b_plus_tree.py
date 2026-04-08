class BPlusTreeNode:
    def __init__(self, is_leaf=False):
        self.is_leaf = is_leaf
        self.keys = []
        self.children = []
        self.next = None


class BPlusTree:
    def __init__(self, degree):
        self.root = BPlusTreeNode(is_leaf=True)
        self.degree = degree

    def insert(self, key):
        root = self.root
        if len(root.keys) == (2 * self.degree) - 1:
            temp = BPlusTreeNode()
            self.root = temp
            temp.children.insert(0, root)
            self.split_child(temp, 0)
            self.insert_non_full(temp, key)
        else:
            self.insert_non_full(root, key)

    def insert_non_full(self, node, key):
        i = len(node.keys) - 1
        if node.is_leaf:
            node.keys.append(None)
            while i >= 0 and key < node.keys[i]:
                node.keys[i + 1] = node.keys[i]
                i -= 1
            node.keys[i + 1] = key
        else:
            while i >= 0 and key < node.keys[i]:
                i -= 1
            i += 1
            if len(node.children[i].keys) == (2 * self.degree) - 1:
                self.split_child(node, i)
                if key > node.keys[i]:
                    i += 1
            self.insert_non_full(node.children[i], key)

    def split_child(self, parent, index):
        degree = self.degree
        child = parent.children[index]
        new_node = BPlusTreeNode(is_leaf=child.is_leaf)
        parent.keys.insert(index, child.keys[degree - 1])
        parent.children.insert(index + 1, new_node)
        new_node.keys = child.keys[degree:]
        child.keys = child.keys[:degree - 1]
        if not child.is_leaf:
            new_node.children = child.children[degree:]
            child.children = child.children[:degree]
        if child.is_leaf:
            new_node.next = child.next
            child.next = new_node

    def search(self, key):
        node = self.root
        while not node.is_leaf:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            node = node.children[i]
        for k in node.keys:
            if k == key:
                return True
        return False

    def traverse(self):
        node = self.root
        while not node.is_leaf:
            node = node.children[0]
        result = []
        while node:
            for key in node.keys:
                result.append(key)
            node = node.next
        return result

    def delete(self, key):
        root = self.root
        self._delete(root, key)
        if len(root.keys) == 0 and not root.is_leaf:
            self.root = root.children[0]

    def _delete(self, node, key):
        index = self._find_index(node, key)
        if node.is_leaf:
            if index < len(node.keys) and node.keys[index] == key:
                del node.keys[index]
        else:
            if index < len(node.keys) and node.keys[index] == key:
                predecessor = self._get_predecessor(node.children[index])
                node.keys[index] = predecessor
                self._delete(node.children[index], predecessor)
            else:
                self._delete(node.children[index], key)
            self._fix_after_delete(node, index)

    def _find_index(self, node, key):
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        return i

    def _get_predecessor(self, node):
        while not node.is_leaf:
            node = node.children[-1]
        return node.keys[-1]

    def _fix_after_delete(self, node, index):
        degree = self.degree
        child = node.children[index]
        if len(child.keys) < degree - 1:
            left_sibling = node.children[index - 1] if index > 0 else None
            right_sibling = node.children[index + 1] if index < len(node.children) - 1 else None

            if left_sibling and len(left_sibling.keys) > degree - 1:
                child.keys.insert(0, node.keys[index - 1])
                node.keys[index - 1] = left_sibling.keys.pop()
                if not child.is_leaf:
                    child.children.insert(0, left_sibling.children.pop())
            elif right_sibling and len(right_sibling.keys) > degree - 1:
                child.keys.append(node.keys[index])
                node.keys[index] = right_sibling.keys.pop(0)
                if not child.is_leaf:
                    child.children.append(right_sibling.children.pop(0))
            else:
                if left_sibling:
                    left_sibling.keys.extend(child.keys)
                    if not child.is_leaf:
                        left_sibling.children.extend(child.children)
                    if child.is_leaf:
                        left_sibling.next = child.next
                    del node.children[index]
                    del node.keys[index - 1]
                elif right_sibling:
                    child.keys.extend(right_sibling.keys)
                    if not child.is_leaf:
                        child.children.extend(right_sibling.children)
                    if child.is_leaf:
                        child.next = right_sibling.next
                    del node.children[index + 1]
                    del node.keys[index]


class Book:
    def __init__(self, book_id, title, category, stock):
        self.book_id = book_id
        self.title = title
        self.category = category
        self.stock = stock


class LibraryManagementSystem:
    def __init__(self, degree):
        self.book_tree = BPlusTree(degree)
        self.books = {}
        self.categories = {}

    def add_book(self, book_id, title, category, stock):
        if book_id in self.books:
            print(f"图书 ID {book_id} 已存在，无法添加。")
            return
        book = Book(book_id, title, category, stock)
        self.books[book_id] = book
        self.book_tree.insert(book_id)
        if category not in self.categories:
            self.categories[category] = []
        self.categories[category].append(book_id)
        print(f"图书 {title}（ID: {book_id}）已添加到分类 {category} 中，库存为 {stock}。")

    def delete_book(self, book_id):
        if book_id not in self.books:
            print(f"图书 ID {book_id} 不存在，无法删除。")
            return
        book = self.books[book_id]
        category = book.category
        self.book_tree.delete(book_id)
        del self.books[book_id]
        self.categories[category].remove(book_id)
        if not self.categories[category]:
            del self.categories[category]
        print(f"图书 ID {book_id} 已删除。")

    def add_category(self, category):
        if category in self.categories:
            print(f"分类 {category} 已存在，无需重复添加。")
            return
        self.categories[category] = []
        print(f"分类 {category} 已添加。")

    def modify_category(self, old_category, new_category):
        if old_category not in self.categories:
            print(f"分类 {old_category} 不存在，无法修改。")
            return
        books_in_old_category = self.categories[old_category]
        self.categories[new_category] = books_in_old_category
        del self.categories[old_category]
        for book_id in books_in_old_category:
            self.books[book_id].category = new_category
        print(f"分类 {old_category} 已修改为 {new_category}。")

    def add_stock(self, book_id, quantity):
        if book_id not in self.books:
            print(f"图书 ID {book_id} 不存在，无法添加库存。")
            return
        self.books[book_id].stock += quantity
        print(f"图书 ID {book_id} 已增加库存 {quantity}，当前库存为 {self.books[book_id].stock}。")

    def reduce_stock(self, book_id, quantity):
        if book_id not in self.books:
            print(f"图书 ID {book_id} 不存在，无法减少库存。")
            return
        if self.books[book_id].stock < quantity:
            print(f"图书 ID {book_id} 库存不足，当前库存为 {self.books[book_id].stock}。")
            return
        self.books[book_id].stock -= quantity
        print(f"图书 ID {book_id} 已减少库存 {quantity}，当前库存为 {self.books[book_id].stock}。")


# 示例使用
library = LibraryManagementSystem(degree = 3)

# 添加分类
library.add_category("科幻")
library.add_category("文学")

# 添加图书
library.add_book(1, "三体", "科幻", 10)
library.add_book(2, "百年孤独", "文学", 5)

# 查询图书
print("所有图书 ID:", library.book_tree.traverse())

# 修改分类
library.modify_category("科幻", "科学幻想")

# 添加库存
library.add_stock(1, 5)

# 减少库存
library.reduce_stock(2, 1)

# 删除图书
library.delete_book(2)

# 再次查询图书
print("删除图书后所有图书 ID:", library.book_tree.traverse())

# 分类 科幻 已添加。
# 分类 文学 已添加。
# 图书 三体（ID: 1）已添加到分类 科幻 中，库存为 10。
# 图书 百年孤独（ID: 2）已添加到分类 文学 中，库存为 5。
# 所有图书 ID: [1, 2]
# 分类 科幻 已修改为 科学幻想。
# 图书 ID 1 已增加库存 5，当前库存为 15。
# 图书 ID 2 已减少库存 1，当前库存为 4。
# 图书 ID 2 已删除。
# 删除图书后所有图书 ID: [1]