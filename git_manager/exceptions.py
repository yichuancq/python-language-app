class GitError(Exception):
    """Git操作异常类"""
    
    def __init__(self, message: str):
        """初始化异常"""
        super().__init__(message)
        self.message = message
    
    def __str__(self) -> str:
        """返回异常信息"""
        return f"Git错误: {self.message}"    