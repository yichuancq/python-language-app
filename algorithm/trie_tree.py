class TrieNode:
    def __init__(self):
        self.children = {}
        self.is_end_of_word = False

class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        current = self.root
        for char in word:
            if char not in current.children:
                current.children[char] = TrieNode()
            current = current.children[char]
        current.is_end_of_word = True

    def search(self, word: str) -> bool:
        current = self.root
        for char in word:
            if char not in current.children:
                return False
            current = current.children[char]
        return current.is_end_of_word

    def starts_with(self, prefix: str) -> bool:
        current = self.root
        for char in prefix:
            if char not in current.children:
                return False
            current = current.children[char]
        return True

def main():
    trie = Trie()
    demo_words = [
        "apple", "application", "banana", "cherry", 
        "date", "elderberry", "fig", "grape", 
        "honeydew", "indianfig"
    ]
    
    # 插入演示单词
    for word in demo_words:
        trie.insert(word)
    
    # 搜索演示
    test_words = ["apple", "app", "banana", "grapefruit"]
    for word in test_words:
        print(f"Search for '{word}': {trie.search(word)}")
    
    # 前缀搜索演示
    test_prefixes = ["app", "ban", "xyz"]
    for prefix in test_prefixes:
        print(f"Prefix '{prefix}' exists: {trie.starts_with(prefix)}")

if __name__ == "__main__":
    main()