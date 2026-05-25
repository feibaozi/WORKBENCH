"""统一异常处理框架"""
import time
import traceback
from typing import Callable, Any, Optional, Tuple
from functools import wraps


class DocSummarizerError(Exception):
    """应用程序基础异常"""
    def __init__(self, message: str, error_code: str = "UNKNOWN_ERROR", cause: Optional[Exception] = None):
        super().__init__(message)
        self.error_code = error_code
        self.cause = cause
        self.timestamp = time.time()
    
    def to_dict(self) -> dict:
        return {
            "error_code": self.error_code,
            "message": str(self),
            "cause": str(self.cause) if self.cause else None,
            "timestamp": self.timestamp
        }


class ExtractionError(DocSummarizerError):
    """文件提取异常"""
    def __init__(self, message: str, cause: Optional[Exception] = None):
        super().__init__(message, "EXTRACTION_ERROR", cause)


class APIError(DocSummarizerError):
    """API调用异常"""
    def __init__(self, message: str, status_code: int = None, cause: Optional[Exception] = None):
        super().__init__(message, "API_ERROR", cause)
        self.status_code = status_code


class ValidationError(DocSummarizerError):
    """数据验证异常"""
    def __init__(self, message: str, field: Optional[str] = None, cause: Optional[Exception] = None):
        super().__init__(message, "VALIDATION_ERROR", cause)
        self.field = field


class ConfigurationError(DocSummarizerError):
    """配置异常"""
    def __init__(self, message: str, cause: Optional[Exception] = None):
        super().__init__(message, "CONFIG_ERROR", cause)


class RateLimitError(APIError):
    """限流异常"""
    def __init__(self, message: str, retry_after: int = 0, cause: Optional[Exception] = None):
        super().__init__(message, cause=cause)
        self.error_code = "RATE_LIMIT_ERROR"
        self.retry_after = retry_after


class AuthenticationError(APIError):
    """认证异常"""
    def __init__(self, message: str, cause: Optional[Exception] = None):
        super().__init__(message, cause=cause)
        self.error_code = "AUTH_ERROR"


class NetworkError(APIError):
    """网络异常"""
    def __init__(self, message: str, cause: Optional[Exception] = None):
        super().__init__(message, cause=cause)
        self.error_code = "NETWORK_ERROR"


class RetryExhaustedError(DocSummarizerError):
    """重试耗尽异常"""
    def __init__(self, message: str, attempts: int, cause: Optional[Exception] = None):
        super().__init__(message, "RETRY_EXHAUSTED", cause)
        self.attempts = attempts


def retry_with_backoff(
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    retry_on: Tuple[type] = (Exception,),
    logger=None
):
    """带指数退避的重试装饰器"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            delay = initial_delay
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except retry_on as e:
                    last_exception = e
                    wait_time = delay * (backoff_factor ** attempt)
                    
                    if logger:
                        logger.warning(
                            f"操作失败 (尝试 {attempt + 1}/{max_retries}), "
                            f"错误: {str(e)[:100]}, "
                            f"等待 {wait_time:.2f}秒后重试..."
                        )
                    
                    time.sleep(wait_time)
                except Exception as e:
                    if logger:
                        logger.error(f"非重试异常: {type(e).__name__}: {str(e)}")
                    raise
            
            if logger:
                logger.error(f"重试 {max_retries} 次后仍失败")
            
            raise RetryExhaustedError(
                f"重试 {max_retries} 次后仍失败: {str(last_exception)}",
                attempts=max_retries,
                cause=last_exception
            )
        
        return wrapper
    return decorator


class ErrorHandler:
    """统一错误处理器"""
    
    def __init__(self, logger=None):
        self.logger = logger
    
    def handle(self, error: Exception, context: str = "") -> Tuple[bool, str]:
        """处理异常，返回(是否可恢复, 用户友好消息)"""
        error_info = self._get_error_info(error)
        
        if self.logger:
            self.logger.error(
                f"[{error_info['code']}] {error_info['message']}",
                exc_info=True
            )
        
        return error_info["recoverable"], error_info["user_message"]
    
    def _get_error_info(self, error: Exception) -> dict:
        """获取错误信息"""
        error_map = {
            ExtractionError: {
                "code": "EXTRACTION_ERROR",
                "user_message": "文件提取失败，请检查文件是否损坏或格式是否正确",
                "recoverable": False
            },
            APIError: {
                "code": "API_ERROR",
                "user_message": "API调用失败，请检查网络连接和API配置",
                "recoverable": True
            },
            RateLimitError: {
                "code": "RATE_LIMIT_ERROR",
                "user_message": "请求过于频繁，请稍后再试",
                "recoverable": True
            },
            AuthenticationError: {
                "code": "AUTH_ERROR",
                "user_message": "认证失败，请检查API Key是否正确",
                "recoverable": False
            },
            NetworkError: {
                "code": "NETWORK_ERROR",
                "user_message": "网络连接失败，请检查网络设置",
                "recoverable": True
            },
            ValidationError: {
                "code": "VALIDATION_ERROR",
                "user_message": "输入数据无效，请检查输入内容",
                "recoverable": False
            },
            ConfigurationError: {
                "code": "CONFIG_ERROR",
                "user_message": "配置错误，请检查配置文件",
                "recoverable": False
            },
            RetryExhaustedError: {
                "code": "RETRY_EXHAUSTED",
                "user_message": "操作超时，请稍后重试",
                "recoverable": True
            },
        }
        
        for error_type, info in error_map.items():
            if isinstance(error, error_type):
                return {
                    **info,
                    "message": str(error),
                    "cause": str(error.cause) if hasattr(error, 'cause') else None
                }
        
        return {
            "code": "UNKNOWN_ERROR",
            "message": str(error),
            "user_message": f"发生未知错误: {str(error)[:50]}",
            "recoverable": False,
            "cause": None
        }


def format_error_trace(error: Exception) -> str:
    """格式化异常堆栈信息"""
    return ''.join(traceback.format_exception(type(error), error, error.__traceback__))


def get_user_friendly_message(error: Exception) -> str:
    """获取用户友好的错误消息"""
    handler = ErrorHandler()
    _, message = handler.handle(error)
    return message
