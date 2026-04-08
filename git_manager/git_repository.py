import os
import json
import zlib
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional
from exceptions import GitError

class GitRepository:
    """表示一个Git仓库，提供与仓库交互的核心功能"""
    
    def __init__(self, path: str):
        """初始化仓库对象"""
        self.path = os.path.abspath(path)
        self.git_dir = os.path.join(self.path, '.git')
        
        # 检查仓库是否存在
        if not self._is_git_repository():
            print(f"{path} 不是一个有效的Git仓库")
            # raise GitError(f"{path} 不是一个有效的Git仓库")
        
        # 初始化仓库组件路径
        self.objects_dir = os.path.join(self.git_dir, 'objects')
        self.refs_dir = os.path.join(self.git_dir, 'refs')
        self.heads_dir = os.path.join(self.refs_dir, 'heads')
        self.tags_dir = os.path.join(self.refs_dir, 'tags')
        self.index_file = os.path.join(self.git_dir, 'index')
        self.config_file = os.path.join(self.git_dir, 'config')
        self.head_file = os.path.join(self.git_dir, 'HEAD')
    
    @classmethod
    def init_repository(cls, path: str) -> 'GitRepository':
        """初始化一个新的Git仓库"""
        repo = cls(path)
        
        # 创建必要的目录结构
        os.makedirs(repo.git_dir, exist_ok=True)
        os.makedirs(repo.objects_dir, exist_ok=True)
        os.makedirs(repo.refs_dir, exist_ok=True)
        os.makedirs(repo.heads_dir, exist_ok=True)
        os.makedirs(repo.tags_dir, exist_ok=True)
        
        # 初始化HEAD文件
        with open(repo.head_file, 'w') as f:
            f.write('ref: refs/heads/main\n')
        
        # 初始化空的索引文件
        with open(repo.index_file, 'w') as f:
            json.dump([], f)
        
        # 初始化配置文件
        config = {
            'core': {
                'repositoryformatversion': 0,
                'filemode': True,
                'bare': False
            },
            'user': {
                'name': 'Your Name',
                'email': 'your.email@example.com'
            }
        }
        with open(repo.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        return repo
    
    def _is_git_repository(self) -> bool:
        """检查路径是否是一个有效的Git仓库"""
        return os.path.exists(os.path.join(self.path, '.git'))
    
    def add(self, path: str) -> None:
        """将文件添加到暂存区"""
        # 确保路径是相对于仓库根目录的
        if os.path.isabs(path):
            path = os.path.relpath(path, self.path)
        
        file_path = os.path.join(self.path, path)
        if not os.path.exists(file_path):
            raise GitError(f"文件不存在: {path}")
        
        # 读取文件内容并计算哈希
        with open(file_path, 'rb') as f:
            content = f.read()
        
        sha1 = self._hash_object(content, 'blob')
        
        # 更新索引
        self._update_index(path, sha1)
    
    def commit(self, message: str, author: Optional[str] = None) -> str:
        """提交暂存区内容"""
        # 检查是否有未暂存的更改
        status = self.status()
        if not status['staged']:
            raise GitError("没有要提交的更改")
        
        # 获取当前分支和HEAD
        current_branch, head_sha1 = self._get_current_branch()
        
        # 创建树对象
        tree_sha1 = self._create_tree()
        
        # 获取用户信息
        if not author:
            user_info = self.get_user_info()
            author = f"{user_info['name']} <{user_info['email']}>"
        
        # 创建提交对象
        commit_data = {
            'tree': tree_sha1,
            'parent': head_sha1,
            'author': author,
            'committer': author,
            'date': datetime.now().isoformat(),
            'message': message
        }
        
        commit_sha1 = self._hash_object(
            json.dumps(commit_data, indent=2).encode(),
            'commit'
        )
        
        # 更新HEAD指向新的提交
        self._update_ref(f"refs/heads/{current_branch}", commit_sha1)
        
        return commit_sha1
    
    def push(self, remote_name: str, branch: str) -> str:
        """推送到远程仓库"""
        # 获取远程URL
        remote_url = self._get_remote_url(remote_name)
        if not remote_url:
            raise GitError(f"未知的远程仓库: {remote_name}")
        
        # 获取当前分支的HEAD
        current_branch, head_sha1 = self._get_current_branch()
        if not head_sha1:
            raise GitError("没有可推送的提交")
        
        # 模拟推送操作
        return f"已将 {current_branch} 推送到 {remote_name}/{branch}"
    
    def pull(self, remote_name: str, branch: str) -> str:
        """从远程仓库拉取并合并"""
        # 先执行fetch
        fetch_result = self.fetch(remote_name, branch)
        
        # 获取远程分支的HEAD
        remote_ref = f"refs/remotes/{remote_name}/{branch}"
        remote_head = self._read_ref(remote_ref)
        
        # 获取当前分支的HEAD
        current_branch, local_head = self._get_current_branch()
        
        # 执行合并
        merge_result = self.merge(branch, current_branch)
        
        return f"{fetch_result}; 合并结果: {merge_result['status']}"
    
    def fetch(self, remote_name: str, branch: str) -> str:
        """从远程仓库获取最新提交"""
        # 获取远程URL
        remote_url = self._get_remote_url(remote_name)
        if not remote_url:
            raise GitError(f"未知的远程仓库: {remote_name}")
        
        # 模拟获取操作
        remote_head = "模拟的远程HEAD"
        
        # 更新远程跟踪分支
        remote_ref = f"refs/remotes/{remote_name}/{branch}"
        self._update_ref(remote_ref, remote_head)
        
        return f"已从 {remote_name} 获取分支 {branch}"
    
    def merge(self, source_branch: str, target_branch: str = None) -> Dict[str, Any]:
        """合并一个分支到当前分支或指定分支"""
        if not target_branch:
            target_branch, _ = self._get_current_branch()
        
        # 获取两个分支的最新提交
        source_commit = self._get_branch_head(source_branch)
        target_commit = self._get_branch_head(target_branch)
        
        if not source_commit or not target_commit:
            raise GitError(f"分支不存在: {source_branch} 或 {target_branch}")
        
        # 查找共同祖先
        common_ancestor = self._find_common_ancestor(source_commit, target_commit)
        
        # 如果共同祖先是目标分支，直接快进
        if common_ancestor == target_commit:
            self._update_ref(f"refs/heads/{target_branch}", source_commit)
            return {"status": "fast-forward", "merged_commit": source_commit}
        
        # 执行三路合并
        merge_result = self._three_way_merge(common_ancestor, source_commit, target_commit)
        
        if merge_result["conflicts"]:
            # 存在冲突，记录冲突状态
            self._save_merge_state(source_branch, target_branch, merge_result)
            return {"status": "conflict", "conflicts": merge_result["conflicts"]}
        
        # 无冲突，创建合并提交
        merge_commit = self._create_merge_commit(
            source_commit, target_commit, 
            f"Merge branch '{source_branch}' into '{target_branch}'"
        )
        
        return {"status": "success", "merged_commit": merge_commit}
    
    def status(self) -> Dict[str, Any]:
        """获取仓库状态"""
        status = {
            'branch': self._get_current_branch_name(),
            'staged': [],
            'unstaged': [],
            'untracked': []
        }
        
        # 读取索引
        try:
            with open(self.index_file, 'r') as f:
                index = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            index = []
        
        # 获取工作区文件
        working_files = self._list_working_directory()
        
        # 检查已暂存的文件
        status['staged'] = [entry['path'] for entry in index]
        
        # 检查未暂存的文件
        for entry in index:
            path = entry['path']
            file_path = os.path.join(self.path, path)
            
            if os.path.exists(file_path):
                with open(file_path, 'rb') as f:
                    content = f.read()
                current_sha1 = self._hash_object(content, 'blob')
                
                if current_sha1 != entry['sha1']:
                    status['unstaged'].append(path)
        
        # 检查未跟踪的文件
        indexed_paths = {entry['path'] for entry in index}
        status['untracked'] = [
            path for path in working_files
            if path not in indexed_paths
        ]
        
        return status
    
    def log(self) -> List[Dict[str, Any]]:
        """获取提交日志"""
        commits = []
        current_branch, head_sha1 = self._get_current_branch()
        
        if not head_sha1:
            return commits
        
        # 遍历提交历史
        current_sha1 = head_sha1
        while current_sha1:
            try:
                commit_obj = self._read_object(current_sha1)
                commit_data = json.loads(commit_obj['data'].decode())
                
                commits.append({
                    'sha1': current_sha1,
                    'author': commit_data['author'],
                    'date': commit_data['date'],
                    'message': commit_data['message']
                })
                
                current_sha1 = commit_data.get('parent')
            except Exception as e:
                print(f"Error reading commit {current_sha1}: {str(e)}")
                break
        
        return commits
    
    def get_user_info(self) -> Dict[str, str]:
        """获取用户配置信息"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            user = config.get('user', {})
            return {
                'name': user.get('name', '未知用户'),
                'email': user.get('email', 'unknown@example.com')
            }
        except (FileNotFoundError, json.JSONDecodeError):
            return {'name': '未知用户', 'email': 'unknown@example.com'}
    
    def get_merge_state(self) -> Optional[Dict[str, Any]]:
        """获取当前合并状态"""
        merge_state_path = os.path.join(self.git_dir, "MERGE_STATE")
        if not os.path.exists(merge_state_path):
            return None
        
        with open(merge_state_path, 'r') as f:
            return json.load(f)
    
    def resolve_conflict(self, file_path: str, resolution: str) -> None:
        """解决单个文件冲突"""
        merge_state = self.get_merge_state()
        if not merge_state:
            raise GitError("没有正在进行的合并操作")
        
        # 更新冲突文件状态
        for conflict in merge_state["conflicts"]:
            if conflict["path"] == file_path:
                conflict["resolved"] = True
                conflict["resolution"] = resolution
                break
        
        # 保存更新后的合并状态
        merge_state_path = os.path.join(self.git_dir, "MERGE_STATE")
        with open(merge_state_path, 'w') as f:
            json.dump(merge_state, f, indent=2)
    
    def commit_merge(self, message: str = "Merge conflicts resolved") -> str:
        """提交解决后的合并"""
        merge_state = self.get_merge_state()
        if not merge_state:
            raise GitError("没有正在进行的合并操作")
        
        # 检查是否所有冲突都已解决
        unresolved = [c for c in merge_state["conflicts"] if not c.get("resolved", False)]
        if unresolved:
            raise GitError(f"还有 {len(unresolved)} 个冲突未解决")
        
        # 模拟提交合并
        current_branch, _ = self._get_current_branch()
        
        # 创建合并提交
        merge_commit = self._create_merge_commit(
            merge_state["source_branch"], 
            current_branch,
            message
        )
        
        # 清理合并状态
        merge_state_path = os.path.join(self.git_dir, "MERGE_STATE")
        os.remove(merge_state_path)
        
        return merge_commit
    
    # 辅助方法
    def _hash_object(self, data: bytes, obj_type: str = 'blob') -> str:
        """计算对象的哈希值并存储到对象存储区"""
        header = f"{obj_type} {len(data)}\0"
        full_data = header.encode() + data
        sha1 = hashlib.sha1(full_data).hexdigest()
        
        # 存储对象
        obj_path = os.path.join(self.objects_dir, sha1[:2], sha1[2:])
        os.makedirs(os.path.dirname(obj_path), exist_ok=True)
        
        with open(obj_path, 'wb') as f:
            f.write(zlib.compress(full_data))
        
        return sha1
    
    def _read_object(self, sha1: str) -> Dict[str, Any]:
        """读取并解析Git对象"""
        obj_path = os.path.join(self.objects_dir, sha1[:2], sha1[2:])
        if not os.path.exists(obj_path):
            raise GitError(f"对象不存在: {sha1}")
        
        with open(obj_path, 'rb') as f:
            compressed_data = f.read()
        
        full_data = zlib.decompress(compressed_data)
        null_index = full_data.index(b'\0')
        header = full_data[:null_index].decode()
        obj_type, size = header.split(' ', 1)
        data = full_data[null_index + 1:]
        
        return {
            'type': obj_type,
            'size': int(size),
            'data': data
        }
    
    def _update_index(self, path: str, sha1: str) -> None:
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
            # 添加新条目
            index.append({'path': path, 'sha1': sha1})
        
        # 保存索引
        with open(self.index_file, 'w') as f:
            json.dump(index, f, indent=2)
    
    def _create_tree(self) -> str:
        """创建树对象"""
        try:
            with open(self.index_file, 'r') as f:
                index = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            index = []
        
        # 构建树对象内容
        tree_entries = []
        for entry in index:
            path = entry['path']
            sha1 = entry['sha1']
            # 简化处理，假设所有文件都是普通文件
            tree_entries.append(f"100644 blob {sha1}\t{path}")
        
        tree_data = '\n'.join(tree_entries).encode()
        return self._hash_object(tree_data, 'tree')
    
    def _get_current_branch(self) -> tuple[str, Optional[str]]:
        """获取当前分支名称和HEAD SHA-1"""
        try:
            with open(self.head_file, 'r') as f:
                head_content = f.read().strip()
            
            if head_content.startswith('ref: '):
                ref = head_content[5:]
                branch_name = ref.split('/')[-1]
                ref_path = os.path.join(self.git_dir, ref)
                
                if os.path.exists(ref_path):
                    with open(ref_path, 'r') as f:
                        sha1 = f.read().strip()
                    return branch_name, sha1
                else:
                    return branch_name, None
            else:
                # 分离HEAD的情况
                return 'HEAD (detached)', head_content
        except Exception:
            return 'unknown', None
    
    def _get_current_branch_name(self) -> str:
        """获取当前分支名称"""
        branch, _ = self._get_current_branch()
        return branch
    
    def _update_ref(self, ref: str, sha1: str) -> None:
        """更新引用"""
        ref_path = os.path.join(self.git_dir, ref)
        os.makedirs(os.path.dirname(ref_path), exist_ok=True)
        
        with open(ref_path, 'w') as f:
            f.write(sha1)
    
    def _read_ref(self, ref: str) -> Optional[str]:
        """读取引用值"""
        ref_path = os.path.join(self.git_dir, ref)
        if os.path.exists(ref_path):
            with open(ref_path, 'r') as f:
                return f.read().strip()
        return None
    
    def _list_working_directory(self) -> List[str]:
        """列出工作目录中的所有文件"""
        files = []
        for root, _, filenames in os.walk(self.path):
            if '.git' in root:
                continue
            
            for filename in filenames:
                full_path = os.path.join(root, filename)
                rel_path = os.path.relpath(full_path, self.path)
                files.append(rel_path)
        
        return files
    
    def _get_remote_url(self, remote_name: str) -> Optional[str]:
        """获取远程仓库URL"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            remote_key = f"remote \"{remote_name}\""
            remote = config.get(remote_key, {})
            return remote.get('url')
        except (FileNotFoundError, json.JSONDecodeError):
            return None
    
    def _find_common_ancestor(self, commit1: str, commit2: str) -> Optional[str]:
        """查找两个提交的共同祖先"""
        # 简化处理，假设最新提交就是共同祖先
        return commit1
    
    def _three_way_merge(self, ancestor: str, source: str, target: str) -> Dict[str, Any]:
        """执行三路合并并检测冲突"""
        # 简化处理，模拟冲突检测
        conflicts = [
            {
                "path": "example.txt",
                "reason": "文件在双方都有修改"
            }
        ]
        
        return {
            "conflicts": conflicts,
            "merged_files": []
        }
    
    def _save_merge_state(self, source_branch: str, target_branch: str, merge_result: Dict[str, Any]) -> None:
        """保存合并状态，用于后续冲突解决"""
        merge_state = {
            "source_branch": source_branch,
            "target_branch": target_branch,
            "conflicts": merge_result["conflicts"],
            "merged_files": merge_result["merged_files"]
        }
        
        merge_state_path = os.path.join(self.git_dir, "MERGE_STATE")
        with open(merge_state_path, 'w') as f:
            json.dump(merge_state, f, indent=2)
    
    def _create_merge_commit(self, source_commit: str, target_commit: str, message: str) -> str:
        """创建合并提交"""
        # 简化处理，模拟创建合并提交
        return self._hash_object(message.encode(), 'commit')    