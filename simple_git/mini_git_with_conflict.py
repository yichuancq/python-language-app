import os
import hashlib
import json
import zlib
from datetime import datetime

class MiniGit:
    """简化版Git实现"""
    
    def __init__(self, root_path):
        """初始化仓库"""
        self.root_path = root_path
        self.git_dir = os.path.join(root_path, '.minigit')
        self.objects_dir = os.path.join(self.git_dir, 'objects')
        self.refs_dir = os.path.join(self.git_dir, 'refs')
        self.heads_dir = os.path.join(self.refs_dir, 'heads')
        self.tags_dir = os.path.join(self.refs_dir, 'tags')
        self.index_file = os.path.join(self.git_dir, 'index')
        self.head_file = os.path.join(self.git_dir, 'HEAD')
        
        # 如果仓库不存在，创建它
        if not os.path.exists(self.git_dir):
            self._init_repo()
    
    def _init_repo(self):
        """初始化仓库结构"""
        os.makedirs(self.git_dir, exist_ok=True)
        os.makedirs(self.objects_dir, exist_ok=True)
        os.makedirs(self.refs_dir, exist_ok=True)
        os.makedirs(self.heads_dir, exist_ok=True)
        os.makedirs(self.tags_dir, exist_ok=True)
        
        # 初始化HEAD指向master分支
        with open(self.head_file, 'w') as f:
            f.write('ref: refs/heads/master\n')
        
        # 初始化空的索引文件
        with open(self.index_file, 'w') as f:
            json.dump([], f)
        
        # 初始化master分支
        master_file = os.path.join(self.heads_dir, 'master')
        with open(master_file, 'w') as f:
            f.write('')
        
        print(f"Initialized empty MiniGit repository in {self.git_dir}")
    
    def _hash_object(self, data, type_='blob'):
        """计算对象的哈希值并存储"""
        header = f"{type_} {len(data)}\0"
        full_data = header.encode() + data
        sha1 = hashlib.sha1(full_data).hexdigest()
        
        # 压缩数据
        compressed_data = zlib.compress(full_data)
        
        # 存储对象
        dir_path = os.path.join(self.objects_dir, sha1[:2])
        file_path = os.path.join(dir_path, sha1[2:])
        os.makedirs(dir_path, exist_ok=True)
        
        with open(file_path, 'wb') as f:
            f.write(compressed_data)
        
        return sha1
    
    def _read_object(self, sha1):
        """读取并解压对象"""
        file_path = os.path.join(self.objects_dir, sha1[:2], sha1[2:])
        if not os.path.exists(file_path):
            raise ValueError(f"Object {sha1} not found")
        
        with open(file_path, 'rb') as f:
            compressed_data = f.read()
        
        full_data = zlib.decompress(compressed_data)
        null_index = full_data.index(b'\0')
        header = full_data[:null_index].decode()
        type_, size = header.split(' ', 1)
        size = int(size)
        data = full_data[null_index + 1:]
        
        return {'type': type_, 'size': size, 'data': data}
    
    def _get_current_branch(self):
        """获取当前分支"""
        with open(self.head_file, 'r') as f:
            head = f.read().strip()
        
        if head.startswith('ref: '):
            ref = head[5:]
            branch_file = os.path.join(self.root_path, ref)
            if os.path.exists(branch_file):
                with open(branch_file, 'r') as f:
                    return ref, f.read().strip()
            return ref, None
        else:
            # 分离HEAD的情况
            return None, head
    
    def _update_ref(self, ref, value):
        """更新引用"""
        ref_file = os.path.join(self.root_path, ref)
        os.makedirs(os.path.dirname(ref_file), exist_ok=True)
        with open(ref_file, 'w') as f:
            f.write(value)
    
    def add(self, path):
        """添加文件到暂存区"""
        # 确保路径是相对于仓库根目录的
        if not os.path.isabs(path):
            path = os.path.join(self.root_path, path)
        
        if not os.path.exists(path):
            raise ValueError(f"Path '{path}' does not exist")
        
        # 读取文件内容
        with open(path, 'rb') as f:
            content = f.read()
        
        # 计算哈希并存储对象
        sha1 = self._hash_object(content)
        
        # 更新索引
        rel_path = os.path.relpath(path, self.root_path)
        self._update_index(rel_path, sha1)
        
        print(f"Added '{rel_path}' to index")
    
    def _update_index(self, path, sha1):
        """更新索引文件"""
        try:
            with open(self.index_file, 'r') as f:
                index = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            index = []
        
        # 查找是否已存在该文件的条目
        for i, entry in enumerate(index):
            if entry['path'] == path:
                index[i] = {'path': path, 'sha1': sha1}
                break
        else:
            # 如果不存在，添加新条目
            index.append({'path': path, 'sha1': sha1})
        
        # 保存索引
        with open(self.index_file, 'w') as f:
            json.dump(index, f, indent=2)
    
    def commit(self, message, author=None):
        """提交暂存区内容"""
        # 获取当前分支和HEAD
        ref, head_sha1 = self._get_current_branch()
        
        # 读取索引
        try:
            with open(self.index_file, 'r') as f:
                index = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            index = []
        
        if not index:
            print("Nothing to commit, working tree clean")
            return
        
        # 创建树对象
        tree_sha1 = self._create_tree(index)
        
        # 创建提交对象
        commit_data = {
            'tree': tree_sha1,
            'parent': head_sha1 if head_sha1 else None,
            'author': author or f"Anonymous <anonymous@example.com>",
            'date': datetime.now().isoformat(),
            'message': message
        }
        
        commit_json = json.dumps(commit_data, indent=2).encode()
        commit_sha1 = self._hash_object(commit_json, 'commit')
        
        # 更新HEAD指向新的提交
        if ref:
            self._update_ref(ref, commit_sha1)
        else:
            with open(self.head_file, 'w') as f:
                f.write(commit_sha1)
        
        print(f"[{'HEAD' if not ref else ref.split('/')[-1]} {commit_sha1[:7]}] {message}")
        return commit_sha1
    
    def _create_tree(self, index, parent_path=''):
        """创建树对象"""
        # 按目录分组
        directories = {}
        files = []
        
        for entry in index:
            path = entry['path']
            if parent_path and not path.startswith(parent_path):
                continue
            
            rel_path = path[len(parent_path):].lstrip('/')
            if '/' in rel_path:
                dir_name = rel_path.split('/', 1)[0]
                if dir_name not in directories:
                    directories[dir_name] = []
                directories[dir_name].append(entry)
            else:
                files.append(entry)
        
        # 构建树条目
        tree_entries = []
        
        # 添加文件条目
        for file_entry in files:
            mode = '100644'  # 普通文件
            path = file_entry['path']
            sha1 = file_entry['sha1']
            tree_entries.append(f"{mode} blob {sha1}\t{os.path.basename(path)}")
        
        # 递归处理子目录
        for dir_name, entries in directories.items():
            sub_tree_sha1 = self._create_tree(entries, os.path.join(parent_path, dir_name))
            tree_entries.append(f"040000 tree {sub_tree_sha1}\t{dir_name}")
        
        # 创建树对象
        tree_data = '\n'.join(tree_entries).encode()
        tree_sha1 = self._hash_object(tree_data, 'tree')
        
        return tree_sha1
    
    def push(self, remote_path, branch='master'):
        """推送提交到远程仓库"""
        # 获取当前分支的HEAD
        ref, head_sha1 = self._get_current_branch()
        if not head_sha1:
            print("Nothing to push, branch is empty")
            return
        
        # 确保远程仓库存在
        if not os.path.exists(remote_path):
            os.makedirs(remote_path, exist_ok=True)
            remote_repo = MiniGit(remote_path)
            # 确保远程仓库已初始化
            if not os.path.exists(os.path.join(remote_path, '.minigit')):
                remote_repo._init_repo()
        
        # 查找所有需要推送的对象
        objects_to_push = self._find_objects_to_push(head_sha1, remote_path)
        
        # 推送对象到远程仓库
        for sha1 in objects_to_push:
            obj = self._read_object(sha1)
            remote_repo._hash_object(obj['data'], obj['type'])
        
        # 更新远程分支
        remote_ref = f"refs/heads/{branch}"
        remote_repo._update_ref(remote_ref, head_sha1)
        
        print(f"Pushed {len(objects_to_push)} objects to {remote_path}")
        print(f"Branch '{branch}' -> {remote_path}/{remote_ref}")
    
    def _find_objects_to_push(self, commit_sha1, remote_path):
        """查找所有需要推送到远程仓库的对象"""
        # 初始化远程仓库
        remote_repo = MiniGit(remote_path)
        
        # 获取远程分支的HEAD
        remote_ref = "refs/heads/master"
        remote_head_file = os.path.join(remote_path, '.minigit', remote_ref)
        if os.path.exists(remote_head_file):
            with open(remote_head_file, 'r') as f:
                remote_head_sha1 = f.read().strip()
        else:
            remote_head_sha1 = None
        
        # 收集所有需要的对象
        objects_to_push = set()
        self._collect_objects(commit_sha1, objects_to_push, remote_head_sha1, remote_repo)
        
        return objects_to_push
    
    def _collect_objects(self, sha1, collected, stop_sha1=None, remote_repo=None):
        """递归收集对象及其依赖"""
        if sha1 is None:
            return
        
        # 如果对象已在远程仓库中，或者已收集，则跳过
        if remote_repo and self._object_exists_in_remote(sha1, remote_repo):
            return
        
        if sha1 in collected:
            return
        
        collected.add(sha1)
        
        # 获取对象类型
        obj = self._read_object(sha1)
        
        # 根据对象类型递归收集依赖
        if obj['type'] == 'commit':
            commit_data = json.loads(obj['data'].decode())
            # 收集树对象
            self._collect_objects(commit_data['tree'], collected, stop_sha1, remote_repo)
            # 收集父提交
            if commit_data['parent']:
                self._collect_objects(commit_data['parent'], collected, stop_sha1, remote_repo)
        elif obj['type'] == 'tree':
            tree_entries = obj['data'].decode().split('\n')
            for entry in tree_entries:
                if not entry.strip():
                    continue
                parts = entry.split(' ', 2)
                obj_type, obj_sha1 = parts[1], parts[2].split('\t', 1)[0]
                self._collect_objects(obj_sha1, collected, stop_sha1, remote_repo)
    
    def _object_exists_in_remote(self, sha1, remote_repo):
        """检查对象是否存在于远程仓库"""
        try:
            remote_repo._read_object(sha1)
            return True
        except ValueError:
            return False
    
    def log(self):
        """显示提交日志"""
        # 获取当前分支的HEAD
        ref, head_sha1 = self._get_current_branch()
        if not head_sha1:
            print("No commits yet")
            return
        
        # 遍历提交历史
        current_sha1 = head_sha1
        while current_sha1:
            commit_obj = self._read_object(current_sha1)
            commit_data = json.loads(commit_obj['data'].decode())
            
            print(f"commit {current_sha1}")
            print(f"Author: {commit_data['author']}")
            print(f"Date:   {commit_data['date']}")
            print(f"\n    {commit_data['message']}")
            print()
            
            current_sha1 = commit_data.get('parent')

# 简单的命令行界面
def main():
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python mini_git.py <command> [args...]")
        sys.exit(1)
    
    command = sys.argv[1]
    args = sys.argv[2:]
    
    # 假设仓库在当前目录
    repo = MiniGit(os.getcwd())
    
    if command == 'init':
        repo._init_repo()
    elif command == 'add':
        for path in args:
            repo.add(path)
    elif command == 'commit':
        if not args:
            print("Error: Commit message is required")
            sys.exit(1)
        message = args[0]
        repo.commit(message)
    elif command == 'push':
        if len(args) < 1:
            print("Error: Remote path is required")
            sys.exit(1)
        remote_path = args[0]
        branch = args[1] if len(args) > 1 else 'master'
        repo.push(remote_path, branch)
    elif command == 'log':
        repo.log()
    else:
        print(f"Error: Unknown command '{command}'")
        sys.exit(1)

if __name__ == "__main__":
    main()    