"""GUI错误处理工具"""
import traceback
from typing import Optional, Tuple
from PyQt5.QtWidgets import QMessageBox, QWidget


class GUIErrorHandler:
    """GUI友好的错误处理器"""
    
    ERROR_TEMPLATES = {
        "EXTRACTION_ERROR": {
            "title": "文件提取失败",
            "icon": QMessageBox.Warning,
            "message": "无法从文件中提取内容，请检查：\n\n"
                       "• 文件是否已损坏或被其他程序占用\n"
                       "• 文件格式是否正确\n"
                       "• 文件是否为加密或受保护状态",
            "solution": "💡 建议：尝试重新保存文件或使用其他工具打开验证"
        },
        "API_ERROR": {
            "title": "API调用失败",
            "icon": QMessageBox.Critical,
            "message": "与AI服务通信时出现问题，请检查：\n\n"
                       "• 网络连接是否正常\n"
                       "• API Key是否正确\n"
                       "• API服务是否正常运行",
            "solution": "💡 建议：检查网络设置或稍后重试"
        },
        "RATE_LIMIT_ERROR": {
            "title": "请求过于频繁",
            "icon": QMessageBox.Warning,
            "message": "当前请求频率超过限制，请等待一段时间后重试。\n\n"
                       "这通常是由于短时间内发送了过多请求导致的。",
            "solution": "💡 建议：降低并发数或等待几分钟后再试"
        },
        "AUTH_ERROR": {
            "title": "认证失败",
            "icon": QMessageBox.Critical,
            "message": "API密钥无效或已过期，请检查您的API配置。\n\n"
                       "• 请确认API Key是否正确\n"
                       "• 检查API密钥是否过期\n"
                       "• 确认账户是否有足够的权限",
            "solution": "💡 建议：前往配置页面重新输入API Key"
        },
        "NETWORK_ERROR": {
            "title": "网络连接失败",
            "icon": QMessageBox.Warning,
            "message": "无法连接到服务器，请检查网络设置。\n\n"
                       "• 检查网络连接是否正常\n"
                       "• 确认防火墙是否阻止了连接\n"
                       "• 尝试访问其他网站验证网络",
            "solution": "💡 建议：检查网络连接或切换网络"
        },
        "VALIDATION_ERROR": {
            "title": "输入数据无效",
            "icon": QMessageBox.Warning,
            "message": "输入的数据不符合要求，请检查输入内容。",
            "solution": "💡 建议：重新检查输入的数据"
        },
        "CONFIG_ERROR": {
            "title": "配置错误",
            "icon": QMessageBox.Critical,
            "message": "应用配置出现问题，请检查配置文件。",
            "solution": "💡 建议：检查配置或恢复默认设置"
        },
        "RETRY_EXHAUSTED": {
            "title": "操作超时",
            "icon": QMessageBox.Warning,
            "message": "操作重试多次后仍失败，请稍后重试。\n\n"
                       "这可能是由于网络不稳定或服务器负载过高导致的。",
            "solution": "💡 建议：等待一段时间后重新尝试"
        },
        "UNKNOWN_ERROR": {
            "title": "未知错误",
            "icon": QMessageBox.Critical,
            "message": "发生了未知错误，已记录详细信息。",
            "solution": "💡 建议：查看日志了解详情或联系技术支持"
        }
    }
    
    def __init__(self, parent: Optional[QWidget] = None):
        self.parent = parent
    
    def show_error(self, error: Exception, context: str = "") -> None:
        """显示用户友好的错误消息"""
        error_info = self._get_error_info(error)
        
        # 构建消息内容
        message = error_info["message"]
        if context:
            message = f"【{context}】\n\n" + message
        
        if error_info["solution"]:
            message += "\n\n" + error_info["solution"]
        
        # 添加原始错误信息（如果有）
        if str(error) and str(error) not in message:
            message += f"\n\n详细信息: {str(error)[:100]}"
        
        QMessageBox.information(
            self.parent,
            error_info["title"],
            message,
            icon=error_info["icon"]
        )
    
    def show_detailed_error(self, error: Exception, context: str = "") -> None:
        """显示详细的错误信息（包含堆栈）"""
        error_info = self._get_error_info(error)
        stack_trace = traceback.format_exc()
        
        message = f"{error_info['message']}\n\n"
        if context:
            message += f"上下文: {context}\n\n"
        message += f"错误类型: {type(error).__name__}\n"
        message += f"错误消息: {str(error)}\n\n"
        message += "--- 详细堆栈 ---\n"
        message += stack_trace[:2000]
        
        QMessageBox.critical(
            self.parent,
            error_info["title"],
            message
        )
    
    def _get_error_info(self, error: Exception) -> dict:
        """获取错误信息"""
        from .exceptions import (
            ExtractionError, APIError, RateLimitError, AuthenticationError,
            NetworkError, ValidationError, ConfigurationError, RetryExhaustedError
        )
        
        error_type_map = {
            ExtractionError: "EXTRACTION_ERROR",
            RateLimitError: "RATE_LIMIT_ERROR",
            AuthenticationError: "AUTH_ERROR",
            NetworkError: "NETWORK_ERROR",
            ValidationError: "VALIDATION_ERROR",
            ConfigurationError: "CONFIG_ERROR",
            RetryExhaustedError: "RETRY_EXHAUSTED",
            APIError: "API_ERROR"
        }
        
        # 检查自定义异常类型
        for error_class, error_code in error_type_map.items():
            if isinstance(error, error_class):
                return self.ERROR_TEMPLATES.get(error_code, self.ERROR_TEMPLATES["UNKNOWN_ERROR"])
        
        # 检查异常的error_code属性
        if hasattr(error, 'error_code') and error.error_code in self.ERROR_TEMPLATES:
            return self.ERROR_TEMPLATES[error.error_code]
        
        # 默认返回未知错误
        return self.ERROR_TEMPLATES["UNKNOWN_ERROR"]
    
    @staticmethod
    def show_info(title: str, message: str, parent: Optional[QWidget] = None) -> None:
        """显示信息消息"""
        QMessageBox.information(parent, title, message)
    
    @staticmethod
    def show_warning(title: str, message: str, parent: Optional[QWidget] = None) -> None:
        """显示警告消息"""
        QMessageBox.warning(parent, title, message)
    
    @staticmethod
    def show_question(title: str, message: str, parent: Optional[QWidget] = None) -> int:
        """显示确认对话框"""
        return QMessageBox.question(
            parent,
            title,
            message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )


def handle_gui_error(error: Exception, parent: Optional[QWidget] = None, context: str = "") -> None:
    """便捷函数：处理GUI错误"""
    handler = GUIErrorHandler(parent)
    handler.show_error(error, context)


def log_and_show_error(logger, error: Exception, parent: Optional[QWidget] = None, context: str = "") -> None:
    """记录日志并显示错误"""
    logger.error(f"[{context}] {type(error).__name__}: {str(error)}", exc_info=True)
    handle_gui_error(error, parent, context)
