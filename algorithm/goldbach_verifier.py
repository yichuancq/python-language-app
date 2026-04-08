def sieve_of_eratosthenes(n):
    """生成小于等于n的所有质数"""
    if n < 2:
        return []
    sieve = [True] * (n + 1)
    sieve[0] = sieve[1] = False
    for i in range(2, int(n**0.5) + 1):
        if sieve[i]:
            sieve[i*i : n+1 : i] = [False] * len(sieve[i*i : n+1 : i])
    return [i for i, is_prime in enumerate(sieve) if is_prime]

def get_goldbach_pairs(n, primes_set):
    """获取偶数n的所有哥德巴赫分解对"""
    pairs = []
    for p in range(2, n//2 + 1):
        if p in primes_set and (n - p) in primes_set:
            pairs.append((p, n - p))
    return pairs

def main():
    max_num = 10000
    # 生成质数集合，用于快速查找
    primes = sieve_of_eratosthenes(max_num)
    primes_set = set(primes)
    
    # 验证4到10000之间的所有偶数
    all_valid = True
    results = {}
    
    for even_num in range(4, max_num + 1, 2):
        pairs = get_goldbach_pairs(even_num, primes_set)
        if not pairs:
            all_valid = False
            print(f"反例：偶数 {even_num} 无法分解为两个质数之和！")
        results[even_num] = pairs
    
    if all_valid:
        print(f"所有4到{max_num}之间的偶数均符合哥德巴赫猜想。")
    
    # 输出所有分解结果到文件
    with open("goldbach_results.txt", "w") as f:
        for even_num in sorted(results.keys()):
            pairs = results[even_num]
            pairs_str = ", ".join([f"{p} + {q}" for p, q in pairs])
            f.write(f"{even_num}: {pairs_str}\n")
    
    print(f"\n所有分解结果已保存到 goldbach_results.txt 文件")
    
    # 示例：显示最后10个偶数的分解方式
    print("\n最后10个偶数的分解示例：")
    for even_num in range(max_num - 18, max_num + 1, 2):
        pairs = results[even_num]
        pairs_str = ", ".join([f"{p} + {q}" for p, q in pairs])
        print(f"{even_num}: {pairs_str}")

if __name__ == "__main__":
    main()