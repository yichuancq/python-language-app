class BPlusTreeNode:
    def __init__(self, is_leaf=False):
        self.is_leaf = is_leaf
        self.keys = []
        self.children = []
        self.next = None  # 用于叶子节点的链表

class BPlusTree:
    def __init__(self, degree=3):
        self.root = BPlusTreeNode(is_leaf=True)
        self.degree = degree  # 最小度数t，每个节点至少t-1个键，最多2t-1个键

    def insert(self, key):
        root = self.root
        if len(root.keys) >= (2 * self.degree - 1):
            new_root = BPlusTreeNode()
            self.root = new_root
            new_root.children.append(root)
            self._split_child(new_root, 0)
            self._insert_non_full(new_root, key)
        else:
            self._insert_non_full(root, key)

    def _insert_non_full(self, node, key):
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
            if len(node.children[i].keys) >= (2 * self.degree - 1):
                self._split_child(node, i)
                if key > node.keys[i]:
                    i += 1
            self._insert_non_full(node.children[i], key)

    def _split_child(self, parent, index):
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
        
        # 维护叶子节点的链表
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
        
        # 在叶子节点中查找
        for k in node.keys:
            if k == key:
                return True
        return False

    def range_search(self, start, end):
        results = []
        node = self.root
        
        # 找到起始键所在的叶子节点
        while not node.is_leaf:
            i = 0
            while i < len(node.keys) and start > node.keys[i]:
                i += 1
            node = node.children[i]
        
        # 遍历叶子节点链表
        while node:
            for k in node.keys:
                if k >= start and k <= end:
                    results.append(k)
                elif k > end:
                    return results
            node = node.next
        return results

    def print_tree(self):
        queue = [(self.root, 0)]
        level = 0
        while queue:
            node, l = queue.pop(0)
            if l > level:
                print()
                level = l
            print(f"Level {l}: {node.keys}", end=" ")
            if not node.is_leaf:
                for child in node.children:
                    queue.append((child, l + 1))
        print()

def main():
    # 创建一个最小度数为3的B+树
    bplus_tree = BPlusTree(degree=3)
    
    # 插入数据
    data = [5, 15, 25, 35, 45, 55, 10, 20, 30, 40]
    for key in data:
        bplus_tree.insert(key)
    
    # 打印树结构
    print("B+树结构:")
    bplus_tree.print_tree()
    
    # 搜索测试
    print("\n搜索测试:")
    print(f"搜索键 25: {bplus_tree.search(25)}")  # 存在
    print(f"搜索键 33: {bplus_tree.search(33)}")  # 不存在
    
    # 范围搜索测试
    print("\n范围搜索测试 (10-35):")
    print(bplus_tree.range_search(10, 35))

if __name__ == "__main__":
    main()    