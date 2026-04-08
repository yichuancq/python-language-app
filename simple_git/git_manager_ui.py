import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import os
import threading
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
        self.config_file = os.path.join(self.git_dir, 'config')
        
        # 如果仓库不存在，创建它
        if not os.path.exists(self.git_dir):
            self._init_repo()
        
        # 加载配置
        self._load_config()
    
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
        
        # 初始化配置
        self._save_config({
            'user': {
                'name': 'Anonymous',
                'email': 'anonymous@example.com'
            }
        })
    
    def _load_config(self):
        """加载配置"""
        try:
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.config = {}
    
    def _save_config(self, config):
        """保存配置"""
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def config_user(self, name, email):
        """配置用户信息"""
        if 'user' not in self.config:
            self.config['user'] = {}
        self.config['user']['name'] = name
        self.config['user']['email'] = email
        self._save_config(self.config)
    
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
                index[i] = {'path': path, 'sha1': sha1, 'conflict': False}
                break
        else:
            # 如果不存在，添加新条目
            index.append({'path': path, 'sha1': sha1, 'conflict': False})
        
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
        
        # 检查是否有未解决的冲突
        if any(entry.get('conflict', False) for entry in index):
            raise Exception("You have unmerged changes. Please resolve conflicts before committing.")
        
        if not index:
            raise Exception("Nothing to commit, working tree clean")
        
        # 创建树对象
        tree_sha1 = self._create_tree(index)
        
        # 获取用户信息
        user = self.config.get('user', {})
        default_author = f"{user.get('name', 'Anonymous')} <{user.get('email', 'anonymous@example.com')}>"
        author = author or default_author
        
        # 创建提交对象
        commit_data = {
            'tree': tree_sha1,
            'parent': head_sha1 if head_sha1 else None,
            'author': author,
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
        """推送提交到远程仓库，处理冲突"""
        # 获取当前分支的HEAD
        ref, head_sha1 = self._get_current_branch()
        if not head_sha1:
            raise Exception("Nothing to push, branch is empty")
        
        # 确保远程仓库存在
        if not os.path.exists(remote_path):
            os.makedirs(remote_path, exist_ok=True)
            remote_repo = MiniGit(remote_path)
            # 确保远程仓库已初始化
            if not os.path.exists(os.path.join(remote_path, '.minigit')):
                remote_repo._init_repo()
        else:
            remote_repo = MiniGit(remote_path)
        
        # 获取远程分支的HEAD
        remote_ref = f"refs/heads/{branch}"
        remote_head_file = os.path.join(remote_path, '.minigit', remote_ref)
        if os.path.exists(remote_head_file):
            with open(remote_head_file, 'r') as f:
                remote_head_sha1 = f.read().strip()
        else:
            remote_head_sha1 = None
        
        # 检查是否有共同的祖先
        if remote_head_sha1:
            # 查找共同祖先
            common_ancestor = self._find_common_ancestor(head_sha1, remote_head_sha1, remote_repo)
            
            if common_ancestor != remote_head_sha1:
                # 尝试自动合并
                merged_tree = self._merge_trees(
                    common_ancestor, 
                    head_sha1, 
                    remote_head_sha1,
                    remote_repo
                )
                
                if merged_tree:
                    # 创建合并提交
                    user = self.config.get('user', {})
                    author = f"{user.get('name', 'Anonymous')} <{user.get('email', 'anonymous@example.com')}>"
                    
                    commit_data = {
                        'tree': merged_tree,
                        'parent': [head_sha1, remote_head_sha1],
                        'author': author,
                        'date': datetime.now().isoformat(),
                        'message': f"Merge remote-tracking branch '{remote_ref}'"
                    }
                    
                    commit_json = json.dumps(commit_data, indent=2).encode()
                    new_commit_sha1 = self._hash_object(commit_json, 'commit')
                    
                    # 更新本地分支
                    self._update_ref(ref, new_commit_sha1)
                    
                    # 重新获取HEAD用于推送
                    head_sha1 = new_commit_sha1
                else:
                    raise Exception("发现冲突，无法自动合并。请解决冲突后再提交")
        
        # 查找所有需要推送的对象
        objects_to_push = self._find_objects_to_push(head_sha1, remote_path)
        
        # 推送对象到远程仓库
        for sha1 in objects_to_push:
            obj = self._read_object(sha1)
            remote_repo._hash_object(obj['data'], obj['type'])
        
        # 更新远程分支
        remote_repo._update_ref(remote_ref, head_sha1)
        
        return len(objects_to_push)
    
    def _find_common_ancestor(self, commit1_sha1, commit2_sha1, remote_repo=None):
        """查找两个提交的共同祖先"""
        # 收集commit1的所有祖先
        commit1_ancestors = set()
        current = commit1_sha1
        
        while current:
            commit1_ancestors.add(current)
            try:
                commit_obj = self._read_object(current)
                commit_data = json.loads(commit_obj['data'].decode())
                current = commit_data.get('parent')
            except ValueError:
                # 如果对象不在本地仓库，尝试从远程仓库获取
                if remote_repo:
                    try:
                        commit_obj = remote_repo._read_object(current)
                        commit_data = json.loads(commit_obj['data'].decode())
                        current = commit_data.get('parent')
                    except ValueError:
                        current = None
                else:
                    current = None
        
        # 查找commit2的祖先中是否有在commit1的祖先中出现的
        current = commit2_sha1
        while current:
            if current in commit1_ancestors:
                return current
            
            try:
                commit_obj = self._read_object(current)
                commit_data = json.loads(commit_obj['data'].decode())
                current = commit_data.get('parent')
            except ValueError:
                # 如果对象不在本地仓库，尝试从远程仓库获取
                if remote_repo:
                    try:
                        commit_obj = remote_repo._read_object(current)
                        commit_data = json.loads(commit_obj['data'].decode())
                        current = commit_data.get('parent')
                    except ValueError:
                        current = None
                else:
                    current = None
        
        return None  # 没有找到共同祖先
    
    def _merge_trees(self, base_sha1, our_sha1, their_sha1, remote_repo):
        """合并两个树对象，处理冲突"""
        # 获取三个提交的树
        base_tree_sha1 = self._get_commit_tree(base_sha1)
        our_tree_sha1 = self._get_commit_tree(our_sha1)
        their_tree_sha1 = self._get_commit_tree(their_sha1, remote_repo)
        
        # 合并树
        merged_index = []
        conflict_files = []
        
        # 获取三个树的所有文件
        base_files = self._list_tree_files(base_tree_sha1)
        our_files = self._list_tree_files(our_tree_sha1)
        their_files = self._list_tree_files(their_tree_sha1, remote_repo)
        
        # 处理所有文件
        all_files = set(base_files.keys()) | set(our_files.keys()) | set(their_files.keys())
        
        for file_path in all_files:
            base_sha1 = base_files.get(file_path)
            our_sha1 = our_files.get(file_path)
            their_sha1 = their_files.get(file_path)
            
            # 情况1: 文件在base中不存在
            if base_sha1 is None:
                if our_sha1 and their_sha1:
                    if our_sha1 == their_sha1:
                        # 文件在both中相同，使用任意一个
                        merged_index.append({'path': file_path, 'sha1': our_sha1, 'conflict': False})
                    else:
                        # 文件在both中不同，冲突
                        conflict_files.append(file_path)
                        merged_index.append({'path': file_path, 'sha1': our_sha1, 'conflict': True})
                elif our_sha1:
                    # 文件只在our中存在
                    merged_index.append({'path': file_path, 'sha1': our_sha1, 'conflict': False})
                elif their_sha1:
                    # 文件只在their中存在
                    merged_index.append({'path': file_path, 'sha1': their_sha1, 'conflict': False})
            
            # 情况2: 文件在base中存在
            else:
                if our_sha1 is None and their_sha1 is None:
                    # 文件在both中都被删除，无需处理
                    continue
                elif our_sha1 is None:
                    # 文件在our中被删除，在their中存在
                    merged_index.append({'path': file_path, 'sha1': their_sha1, 'conflict': False})
                elif their_sha1 is None:
                    # 文件在their中被删除，在our中存在
                    merged_index.append({'path': file_path, 'sha1': our_sha1, 'conflict': False})
                else:
                    # 文件在both中都有修改
                    if our_sha1 == their_sha1:
                        # 修改相同，使用任意一个
                        merged_index.append({'path': file_path, 'sha1': our_sha1, 'conflict': False})
                    else:
                        # 修改不同，尝试合并
                        base_content = self._get_file_content(base_sha1)
                        our_content = self._get_file_content(our_sha1)
                        their_content = self._get_file_content(their_sha1, remote_repo)
                        
                        merged_content, has_conflict = self._merge_files(base_content, our_content, their_content)
                        
                        if has_conflict:
                            conflict_files.append(file_path)
                            
                            # 将冲突标记的内容写入工作区
                            file_path_in_workspace = os.path.join(self.root_path, file_path)
                            os.makedirs(os.path.dirname(file_path_in_workspace), exist_ok=True)
                            with open(file_path_in_workspace, 'wb') as f:
                                f.write(merged_content)
                            
                            # 将合并后的内容存入对象库
                            merged_sha1 = self._hash_object(merged_content)
                            merged_index.append({'path': file_path, 'sha1': merged_sha1, 'conflict': True})
                        else:
                            # 成功合并
                            merged_sha1 = self._hash_object(merged_content)
                            merged_index.append({'path': file_path, 'sha1': merged_sha1, 'conflict': False})
        
        # 保存合并后的索引
        with open(self.index_file, 'w') as f:
            json.dump(merged_index, f, indent=2)
        
        if conflict_files:
            return None
        else:
            # 创建合并后的树
            return self._create_tree(merged_index)
    
    def _get_commit_tree(self, commit_sha1, repo=None):
        """获取提交的树对象SHA1"""
        if repo is None:
            repo = self
        
        commit_obj = repo._read_object(commit_sha1)
        commit_data = json.loads(commit_obj['data'].decode())
        return commit_data['tree']
    
    def _list_tree_files(self, tree_sha1, repo=None):
        """列出树中的所有文件及其SHA1"""
        if repo is None:
            repo = self
        
        files = {}
        tree_obj = repo._read_object(tree_sha1)
        tree_entries = tree_obj['data'].decode().split('\n')
        
        for entry in tree_entries:
            if not entry.strip():
                continue
            
            parts = entry.split(' ', 2)
            obj_type, obj_sha1 = parts[1], parts[2].split('\t', 1)[0]
            file_name = parts[2].split('\t', 1)[1]
            
            if obj_type == 'tree':
                # 递归处理子树
                sub_files = self._list_tree_files(obj_sha1, repo)
                for sub_path, sub_sha1 in sub_files.items():
                    files[f"{file_name}/{sub_path}"] = sub_sha1
            else:
                # 文件
                files[file_name] = obj_sha1
        
        return files
    
    def _get_file_content(self, blob_sha1, repo=None):
        """获取文件内容"""
        if repo is None:
            repo = self
        
        blob_obj = repo._read_object(blob_sha1)
        return blob_obj['data']
    
    def _merge_files(self, base_content, our_content, their_content):
        """合并文件内容，返回合并后的内容和是否有冲突"""
        try:
            # 尝试将内容按行分割
            base_lines = base_content.decode('utf-8').splitlines()
            our_lines = our_content.decode('utf-8').splitlines()
            their_lines = their_content.decode('utf-8').splitlines()
        except UnicodeDecodeError:
            # 非文本文件，无法合并
            return our_content, True
        
        # 简单的行级合并算法
        merged_lines = []
        has_conflict = False
        
        i = j = k = 0
        
        while i < len(base_lines) or j < len(our_lines) or k < len(their_lines):
            if i < len(base_lines) and j < len(our_lines) and k < len(their_lines):
                if our_lines[j] == their_lines[k]:
                    # 我们和他们的修改相同，使用任意一个
                    merged_lines.append(our_lines[j])
                    i += 1
                    j += 1
                    k += 1
                elif our_lines[j] == base_lines[i]:
                    # 我们没有修改，使用他们的版本
                    merged_lines.append(their_lines[k])
                    i += 1
                    j += 1
                    k += 1
                elif their_lines[k] == base_lines[i]:
                    # 他们没有修改，使用我们的版本
                    merged_lines.append(our_lines[j])
                    i += 1
                    j += 1
                    k += 1
                else:
                    # 冲突: 我们和他们都修改了同一行
                    merged_lines.append("<<<<<<< ours")
                    merged_lines.append(our_lines[j])
                    merged_lines.append("=======")
                    merged_lines.append(their_lines[k])
                    merged_lines.append(">>>>>>> theirs")
                    has_conflict = True
                    i += 1
                    j += 1
                    k += 1
            elif j < len(our_lines) and k < len(their_lines):
                # base已经处理完，但我们和他们还有内容
                merged_lines.append("<<<<<<< ours")
                merged_lines.extend(our_lines[j:])
                merged_lines.append("=======")
                merged_lines.extend(their_lines[k:])
                merged_lines.append(">>>>>>> theirs")
                has_conflict = True
                j = len(our_lines)
                k = len(their_lines)
            elif j < len(our_lines):
                # 我们还有内容，他们已经处理完
                merged_lines.extend(our_lines[j:])
                j = len(our_lines)
            elif k < len(their_lines):
                # 他们还有内容，我们已经处理完
                merged_lines.extend(their_lines[k:])
                k = len(their_lines)
            else:
                break
        
        merged_content = '\n'.join(merged_lines).encode('utf-8')
        return merged_content, has_conflict
    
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
            if isinstance(commit_data.get('parent'), list):
                for parent in commit_data['parent']:
                    self._collect_objects(parent, collected, stop_sha1, remote_repo)
            elif commit_data.get('parent'):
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
            return []
        
        # 遍历提交历史
        commits = []
        current_sha1 = head_sha1
        
        while current_sha1:
            try:
                commit_obj = self._read_object(current_sha1)
                commit_data = json.loads(commit_obj['data'].decode())
                
                commit_info = {
                    'sha1': current_sha1,
                    'author': commit_data['author'],
                    'date': commit_data['date'],
                    'message': commit_data['message'],
                    'is_merge': isinstance(commit_data.get('parent'), list) and len(commit_data.get('parent', [])) > 1
                }
                
                commits.append(commit_info)
                
                current_sha1 = commit_data.get('parent') if not isinstance(commit_data.get('parent'), list) else commit_data.get('parent')[0]
            except Exception as e:
                print(f"Error reading commit {current_sha1}: {str(e)}")
                break
        
        return commits
    
    def status(self):
        """显示仓库状态"""
        status = {
            'branch': None,
            'ahead': 0,
            'behind': 0,
            'staged': [],
            'unstaged': [],
            'untracked': [],
            'conflicts': []
        }
        
        # 获取当前分支
        ref, head_sha1 = self._get_current_branch()
        if ref:
            status['branch'] = ref.split('/')[-1]
        else:
            status['branch'] = 'HEAD (detached)'
        
        # 读取索引
        try:
            with open(self.index_file, 'r') as f:
                index = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            index = []
        
        # 检查冲突文件
        status['conflicts'] = [entry['path'] for entry in index if entry.get('conflict', False)]
        
        # 其他状态信息可以在这里添加...
        
        return status

class GitManagerUI:
    """Git管理器用户界面"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("简易Git管理器")
        self.root.geometry("1000x600")
        
        # 设置样式
        self.style = ttk.Style()
        self.style.configure('TButton', font=('SimHei', 10))
        self.style.configure('TLabel', font=('SimHei', 10))
        self.style.configure('TNotebook.Tab', font=('SimHei', 10))
        self.style.configure('Treeview', font=('SimHei', 10))
        self.style.configure('Accent.TButton', font=('SimHei', 10), foreground='white', background='#4a86e8')
        
        # 初始化仓库路径
        self.repo_path = tk.StringVar(value=os.getcwd())
        self.repo = None
        self.current_dir = os.getcwd()
        
        # 创建主界面
        self._create_main_window()
        
        # 尝试加载仓库
        self._load_repo()
    
    def _create_main_window(self):
        """创建主界面"""
        # 创建顶部工具栏
        toolbar_frame = ttk.Frame(self.root)
        toolbar_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 仓库路径选择
        ttk.Label(toolbar_frame, text="仓库路径:", font=('SimHei', 10)).pack(side=tk.LEFT, padx=5)
        ttk.Entry(toolbar_frame, textvariable=self.repo_path, width=50, font=('SimHei', 10)).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar_frame, text="浏览", command=self._browse_repo, width=8, 
                  ).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar_frame, text="初始化仓库", command=self._init_repo, width=12, 
                ).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar_frame, text="加载仓库", command=self._load_repo, width=10, 
                 ).pack(side=tk.LEFT, padx=5)
        
        # 创建配置面板
        config_frame = ttk.LabelFrame(self.root, text="用户配置", padding="10")
        config_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(config_frame, text="用户名:", font=('SimHei', 10)).grid(row=0, column=0, sticky=tk.W, pady=2)
        self.username_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.username_var, width=30, font=('SimHei', 10)).grid(row=0, column=1, pady=2)
        
        ttk.Label(config_frame, text="邮箱:", font=('SimHei', 10)).grid(row=1, column=0, sticky=tk.W, pady=2)
        self.email_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.email_var, width=30, font=('SimHei', 10)).grid(row=1, column=1, pady=2)
        
        ttk.Button(config_frame, text="保存配置", command=self._save_config, width=15, 
                  ).grid(row=0, column=2, rowspan=2, padx=10, pady=5)
        
        # 创建主体内容区域
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 创建左侧操作面板
        left_frame = ttk.LabelFrame(main_frame, text="操作", padding="10")
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        
        # 添加文件按钮
        ttk.Button(left_frame, text="添加文件", command=self._add_files, width=20, 
                 ).pack(fill=tk.X, pady=5)
        
        # 提交按钮
        ttk.Button(left_frame, text="提交", command=self._commit, width=20, 
                 ).pack(fill=tk.X, pady=5)
        
        # 推送按钮
        ttk.Button(left_frame, text="推送", command=self._push, width=20, 
                  ).pack(fill=tk.X, pady=5)
        
        # 刷新状态按钮
        ttk.Button(left_frame, text="刷新状态", command=self._refresh_status, width=20, 
                  ).pack(fill=tk.X, pady=5)
        
        # 查看日志按钮
        ttk.Button(left_frame, text="查看日志", command=self._show_log, width=20, 
                 ).pack(fill=tk.X, pady=5)
        
        # 创建右侧显示区域
        right_frame = ttk.Notebook(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 状态页
        self.status_frame = ttk.Frame(right_frame)
        right_frame.add(self.status_frame, text="状态")
        
        # 日志页
        self.log_frame = ttk.Frame(right_frame)
        right_frame.add(self.log_frame, text="日志")
        
        # 输出页
        self.output_frame = ttk.Frame(right_frame)
        right_frame.add(self.output_frame, text="输出")
        
        # 初始化状态页
        self._init_status_page()
        
        # 初始化日志页
        self._init_log_page()
        
        # 初始化输出页
        self._init_output_page()
    
    def _init_status_page(self):
        """初始化状态页"""
        # 状态信息标签
        self.status_info_var = tk.StringVar()
        ttk.Label(self.status_frame, textvariable=self.status_info_var, font=('SimHei', 12, 'bold')).pack(anchor=tk.W, padx=5, pady=5)
        
        # 未暂存文件
        unstaged_frame = ttk.LabelFrame(self.status_frame, text="未暂存文件", padding="5")
        unstaged_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.unstaged_listbox = tk.Listbox(unstaged_frame, font=('SimHei', 10), selectmode=tk.EXTENDED)
        self.unstaged_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(unstaged_frame, orient=tk.VERTICAL, command=self.unstaged_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.unstaged_listbox.config(yscrollcommand=scrollbar.set)
        
        # 已暂存文件
        staged_frame = ttk.LabelFrame(self.status_frame, text="已暂存文件", padding="5")
        staged_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.staged_listbox = tk.Listbox(staged_frame, font=('SimHei', 10), selectmode=tk.EXTENDED)
        self.staged_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(staged_frame, orient=tk.VERTICAL, command=self.staged_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.staged_listbox.config(yscrollcommand=scrollbar.set)
        
        # 冲突文件
        conflict_frame = ttk.LabelFrame(self.status_frame, text="冲突文件", padding="5")
        conflict_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.conflict_listbox = tk.Listbox(conflict_frame, font=('SimHei', 10), selectmode=tk.EXTENDED)
        self.conflict_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(conflict_frame, orient=tk.VERTICAL, command=self.conflict_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.conflict_listbox.config(yscrollcommand=scrollbar.set)
    
    def _init_log_page(self):
        """初始化日志页"""
        # 日志列表
        self.log_tree = ttk.Treeview(self.log_frame, columns=('sha1', 'author', 'date', 'message'), show='headings', height=15)
        self.log_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 设置列标题
        self.log_tree.heading('sha1', text='提交哈希')
        self.log_tree.heading('author', text='作者')
        self.log_tree.heading('date', text='日期')
        self.log_tree.heading('message', text='提交信息')
        
        # 设置列宽
        self.log_tree.column('sha1', width=150)
        self.log_tree.column('author', width=150)
        self.log_tree.column('date', width=200)
        self.log_tree.column('message', width=300)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.log_frame, orient=tk.VERTICAL, command=self.log_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_tree.config(yscrollcommand=scrollbar.set)
    
    def _init_output_page(self):
            """初始化输出页"""
            # 输出文本框
            self.output_text = scrolledtext.ScrolledText(self.output_frame, wrap=tk.WORD, font=('SimHei', 10))
            self.output_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # 清空按钮
            ttk.Button(self.output_frame, text="清空输出", command=self._clear_output, width=15, 
                    style='Accent.TButton').pack(anchor=tk.E, padx=5, pady=5)
    
    def _browse_repo(self):
        """浏览并选择仓库路径"""
        directory = filedialog.askdirectory(initialdir=self.current_dir, title="选择Git仓库")
        if directory:
            self.repo_path.set(directory)
            self.current_dir = directory
            self._load_repo()
    
    def _load_repo(self):
        """加载Git仓库"""
        path = self.repo_path.get()
        if not os.path.exists(path):
            self._log_output(f"错误: 路径 '{path}' 不存在")
            return
        
        try:
            self.repo = MiniGit(path)
            self._log_output(f"成功加载仓库: {path}")
            
            # 加载用户配置
            user_config = self.repo.config.get('user', {})
            self.username_var.set(user_config.get('name', ''))
            self.email_var.set(user_config.get('email', ''))
            
            # 刷新状态
            self._refresh_status()
        except Exception as e:
            self._log_output(f"加载仓库失败: {str(e)}")
            self.repo = None
    
    def _init_repo(self):
        """初始化新仓库"""
        path = self.repo_path.get()
        if not os.path.exists(path):
            try:
                os.makedirs(path)
            except Exception as e:
                self._log_output(f"创建目录失败: {str(e)}")
                return
        
        try:
            self.repo = MiniGit(path)
            self._log_output(f"成功初始化仓库: {path}")
            
            # 刷新状态
            self._refresh_status()
        except Exception as e:
            self._log_output(f"初始化仓库失败: {str(e)}")
            self.repo = None
    
    def _save_config(self):
        """保存用户配置"""
        if not self.repo:
            self._log_output("错误: 请先加载或初始化仓库")
            return
        
        username = self.username_var.get()
        email = self.email_var.get()
        
        if not username or not email:
            self._log_output("错误: 用户名和邮箱不能为空")
            return
        
        try:
            self.repo.config_user(username, email)
            self._log_output(f"用户配置已保存: {username} <{email}>")
        except Exception as e:
            self._log_output(f"保存配置失败: {str(e)}")
    
    def _add_files(self):
        """添加文件到暂存区"""
        if not self.repo:
            self._log_output("错误: 请先加载或初始化仓库")
            return
        
        files = filedialog.askopenfilenames(initialdir=self.repo_path.get(), title="选择要添加的文件")
        if not files:
            return
        
        try:
            for file_path in files:
                rel_path = os.path.relpath(file_path, self.repo_path.get())
                self.repo.add(rel_path)
                self._log_output(f"已添加: {rel_path}")
            
            # 刷新状态
            self._refresh_status()
        except Exception as e:
            self._log_output(f"添加文件失败: {str(e)}")
    
    def _commit(self):
        """提交暂存区内容"""
        if not self.repo:
            self._log_output("错误: 请先加载或初始化仓库")
            return
        
        # 创建提交对话框
        commit_dialog = tk.Toplevel(self.root)
        commit_dialog.title("提交")
        commit_dialog.geometry("400x300")
        commit_dialog.transient(self.root)
        commit_dialog.grab_set()
        
        ttk.Label(commit_dialog, text="提交信息:", font=('SimHei', 10)).pack(anchor=tk.W, padx=10, pady=10)
        
        commit_message = scrolledtext.ScrolledText(commit_dialog, wrap=tk.WORD, font=('SimHei', 10), height=10)
        commit_message.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        button_frame = ttk.Frame(commit_dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        def do_commit():
            message = commit_message.get("1.0", tk.END).strip()
            if not message:
                self._log_output("错误: 提交信息不能为空")
                return
            
            try:
                # 获取用户信息
                username = self.username_var.get()
                email = self.email_var.get()
                author = f"{username} <{email}>" if username and email else None
                
                # 执行提交
                commit_sha1 = self.repo.commit(message, author)
                self._log_output(f"提交成功: {commit_sha1[:7]}")
                self._log_output(f"提交信息: {message}")
                
                # 刷新状态和日志
                self._refresh_status()
                self._show_log()
                
                # 关闭对话框
                commit_dialog.destroy()
            except Exception as e:
                self._log_output(f"提交失败: {str(e)}")
        
        ttk.Button(button_frame, text="提交", command=do_commit, width=15, 
                  style='Accent.TButton').pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=commit_dialog.destroy, width=15).pack(side=tk.RIGHT, padx=5)
    
    def _push(self):
        """推送提交到远程仓库"""
        if not self.repo:
            self._log_output("错误: 请先加载或初始化仓库")
            return
        
        # 创建推送对话框
        push_dialog = tk.Toplevel(self.root)
        push_dialog.title("推送")
        push_dialog.geometry("400x200")
        push_dialog.transient(self.root)
        push_dialog.grab_set()
        
        ttk.Label(push_dialog, text="远程仓库路径:", font=('SimHei', 10)).pack(anchor=tk.W, padx=10, pady=10)
        
        remote_path = tk.StringVar(value=os.path.join(self.repo_path.get(), "../remote_repo"))
        ttk.Entry(push_dialog, textvariable=remote_path, width=40, font=('SimHei', 10)).pack(fill=tk.X, padx=10, pady=5)
        
        browse_button = ttk.Button(push_dialog, text="浏览", command=lambda: remote_path.set(
            filedialog.askdirectory(initialdir=self.repo_path.get(), title="选择远程仓库")
        ), width=8, style='Accent.TButton')
        browse_button.pack(anchor=tk.E, padx=10, pady=5)
        
        button_frame = ttk.Frame(push_dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        def do_push():
            remote = remote_path.get()
            if not remote:
                self._log_output("错误: 远程仓库路径不能为空")
                return
            
            try:
                # 在单独的线程中执行推送，避免UI卡顿
                def push_thread():
                    try:
                        self._log_output(f"正在推送到远程仓库: {remote}")
                        objects_pushed = self.repo.push(remote)
                        self._log_output(f"推送成功! 推送了 {objects_pushed} 个对象")
                        self._refresh_status()
                    except Exception as e:
                        self._log_output(f"推送失败: {str(e)}")
                
                threading.Thread(target=push_thread, daemon=True).start()
                
                # 关闭对话框
                push_dialog.destroy()
            except Exception as e:
                self._log_output(f"推送失败: {str(e)}")
        
        ttk.Button(button_frame, text="推送", command=do_push, width=15, 
                  style='Accent.TButton').pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=push_dialog.destroy, width=15).pack(side=tk.RIGHT, padx=5)
    
    def _refresh_status(self):
        """刷新仓库状态"""
        if not self.repo:
            self.status_info_var.set("未加载仓库")
            self.unstaged_listbox.delete(0, tk.END)
            self.staged_listbox.delete(0, tk.END)
            self.conflict_listbox.delete(0, tk.END)
            return
        
        try:
            status = self.repo.status()
            
            # 更新状态信息
            branch_info = f"分支: {status['branch']}" if status['branch'] else "未在任何分支上"
            conflict_info = f"冲突文件: {len(status['conflicts'])}"
            self.status_info_var.set(f"{branch_info} | {conflict_info}")
            
            # 更新列表
            self.unstaged_listbox.delete(0, tk.END)
            for file in status['unstaged']:
                self.unstaged_listbox.insert(tk.END, file)
            
            self.staged_listbox.delete(0, tk.END)
            # 这里应该从index文件读取已暂存文件
            try:
                with open(self.repo.index_file, 'r') as f:
                    index = json.load(f)
                for entry in index:
                    if not entry.get('conflict', False):
                        self.staged_listbox.insert(tk.END, entry['path'])
            except (FileNotFoundError, json.JSONDecodeError):
                pass
            
            self.conflict_listbox.delete(0, tk.END)
            for file in status['conflicts']:
                self.conflict_listbox.insert(tk.END, file)
            
            self._log_output("状态已刷新")
        except Exception as e:
            self._log_output(f"刷新状态失败: {str(e)}")
    
    def _show_log(self):
        """显示提交日志"""
        if not self.repo:
            self._log_output("错误: 请先加载或初始化仓库")
            return
        
        try:
            # 清空现有日志
            for item in self.log_tree.get_children():
                self.log_tree.delete(item)
            
            # 获取日志
            commits = self.repo.log()
            
            # 添加日志到表格
            for commit in commits:
                self.log_tree.insert('', tk.END, values=(
                    commit['sha1'][:7],  # 只显示前7个字符
                    commit['author'],
                    datetime.fromisoformat(commit['date']).strftime('%Y-%m-%d %H:%M:%S'),
                    commit['message']
                ))
            
            self._log_output(f"显示了 {len(commits)} 条提交记录")
        except Exception as e:
            self._log_output(f"获取日志失败: {str(e)}")
    
    def _log_output(self, message):
        """在输出区域添加日志"""
        self.output_text.insert(tk.END, f"{message}\n")
        self.output_text.see(tk.END)  # 滚动到底部
    
    def _clear_output(self):
        """清空输出区域"""
        self.output_text.delete("1.0", tk.END)

if __name__ == "__main__":
    root = tk.Tk()
    app = GitManagerUI(root)
    root.mainloop()    