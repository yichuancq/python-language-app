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


# 示例使用
bplus_tree = BPlusTree(degree=3)
keys = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
for key in keys:
    bplus_tree.insert(key)

print("遍历结果:", bplus_tree.traverse())
print("查询键 5:", bplus_tree.search(5))
print("查询键 11:", bplus_tree.search(11))

bplus_tree.delete(3)
print("删除键 3 后遍历结果:", bplus_tree.traverse())
    