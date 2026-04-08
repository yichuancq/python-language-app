import heapq
from collections import Counter

# 定义哈夫曼树节点类
class HuffmanNode:
    def __init__(self, char, freq):
        self.char = char
        self.freq = freq
        self.left = None
        self.right = None

    def __lt__(self, other):
        return self.freq < other.freq

# 构建哈夫曼树
def build_huffman_tree(data):
    # 统计每个字符的频率
    frequency = Counter(data)
    # 初始化优先队列（最小堆）
    heap = []
    for char, freq in frequency.items():
        node = HuffmanNode(char, freq)
        heapq.heappush(heap, node)

    while len(heap) > 1:
        # 取出频率最小的两个节点
        left = heapq.heappop(heap)
        right = heapq.heappop(heap)
        # 创建一个新的内部节点
        merged = HuffmanNode(None, left.freq + right.freq)
        merged.left = left
        merged.right = right
        # 将新节点插入堆中
        heapq.heappush(heap, merged)

    return heap[0]

# 生成哈夫曼编码
def generate_huffman_codes(root, current_code, huffman_codes):
    if root is None:
        return

    if root.char is not None:
        huffman_codes[root.char] = current_code
        return

    # 递归遍历左子树
    generate_huffman_codes(root.left, current_code + "0", huffman_codes)
    # 递归遍历右子树
    generate_huffman_codes(root.right, current_code + "1", huffman_codes)

# 主函数
def huffman_encoding(data):
    if len(data) == 0:
        return {}, None

    # 构建哈夫曼树
    root = build_huffman_tree(data)

    # 生成哈夫曼编码
    huffman_codes = {}
    generate_huffman_codes(root, "", huffman_codes)

    return huffman_codes, root

# 示例使用
input_text = input("请输入一段全小写字母的文章")
huffman_codes, _ = huffman_encoding(input_text)

# 输出各字母的哈夫曼编码
for char, code in huffman_codes.items():
    print(f"字母 '{char}' 的哈夫曼编码是: {code}")
