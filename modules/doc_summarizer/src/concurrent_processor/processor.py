
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional, Callable
from pathlib import Path

from models import FileItem, FileStatus, TaskResult
from llm_client import LLMClient
from config import ConfigManager
from .token_bucket import TokenBucket
from logger import get_logger

logger = get_logger("concurrent")


class ProcessingWorker:
    """单个文件的处理工作器"""
    
    def __init__(
        self,
        document_processor,
        llm_client: LLMClient,
        token_bucket: Optional[TokenBucket] = None,
        stop_event: Optional[threading.Event] = None
    ):
        self.document_processor = document_processor
        self.llm_client = llm_client
        self.token_bucket = token_bucket
        self.stop_event = stop_event
        
    def process(self, file_item: FileItem) -> FileItem:
        """处理单个文件"""
        if self.stop_event and self.stop_event.is_set():
            logger.warning(f"跳过处理，已收到停止信号")
            file_item.status = FileStatus.SKIPPED
            file_item.error_message = "用户取消"
            return file_item
        
        # 如果有令牌桶，先获取令牌（API调用前）
        if self.token_bucket:
            logger.debug(f"等待令牌桶获取...")
            self.token_bucket.acquire(timeout=30.0)
        
        return self.document_processor.process_single_file(
            file_item,
            self.llm_client,
            None
        )


class ConcurrentProcessor:
    """并发处理器主类 - 多线程处理文件"""
    
    def __init__(
        self,
        document_processor,
        config: ConfigManager,
        max_workers: int = 4,
        qps_limit: float = 1.0
    ):
        self.document_processor = document_processor
        self.config = config
        self.max_workers = max_workers
        self.qps_limit = qps_limit
        self.token_bucket = TokenBucket(rate=qps_limit, capacity=5)
        self.stop_event = threading.Event()
        
        logger.info(f"并发处理器初始化: {max_workers}线程, {qps_limit}QPS")
        
    def stop(self):
        """请求停止处理"""
        logger.warning("收到停止请求")
        self.stop_event.set()
        
    def is_stopped(self) -> bool:
        """检查是否已停止"""
        return self.stop_event.is_set()
        
    def process_files(
        self,
        files: List[FileItem],
        llm_client: LLMClient,
        output_dir: Optional[Path] = None,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        save_individual_files: bool = False,
        output_format: str = "html"
    ) -> TaskResult:
        
        self.stop_event.clear()
        start_time = time.time()
        total_files = len(files)
        
        # 初始化处理列表（创建副本防止干扰）
        processed_files: List[FileItem] = [f for f in files]
        # 使用文件路径作为字典键（可哈希）
        file_index_map = {str(item.path): idx for idx, item in enumerate(files)}
        
        success_count = 0
        failed_count = 0
        skipped_count = 0
        total_tokens = 0
        failed_files: List[FileItem] = []
        
        # 线程安全的计数器锁
        counter_lock = threading.Lock()
        
        logger.info(f"开始并发处理: {total_files}文件, {self.max_workers}线程, {self.qps_limit}QPS")
        
        # 创建工作器
        worker = ProcessingWorker(
            self.document_processor,
            llm_client,
            self.token_bucket,
            self.stop_event
        )
        
        # 使用线程池
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_file = {
                executor.submit(worker.process, file_item): file_item 
                for file_item in files
            }
            
            # 收集结果
            for future in as_completed(future_to_file):
                if self.stop_event.is_set():
                    logger.warning("检测到停止信号，取消剩余任务")
                    executor.shutdown(wait=False)
                    break
                    
                file_item = future_to_file[future]
                file_idx = file_index_map[str(file_item.path)]
                
                try:
                    processed_item = future.result()
                    
                    # 更新状态（线程安全）
                    with counter_lock:
                        processed_files[file_idx] = processed_item
                        
                        if processed_item.status == FileStatus.COMPLETED:
                            success_count += 1
                            if processed_item.token_usage:
                                total_tokens += processed_item.token_usage
                            
                            if save_individual_files:
                                self.document_processor.save_individual_file(processed_item, output_dir)
                        
                        elif processed_item.status == FileStatus.FAILED:
                            failed_count += 1
                            failed_files.append(processed_item)
                        
                        elif processed_item.status == FileStatus.SKIPPED:
                            skipped_count += 1
                    
                    # 更新进度
                    if progress_callback:
                        status_text = self._get_status_text(processed_item)
                        completed = success_count + failed_count + skipped_count
                        progress_callback(status_text, completed, total_files)
                        
                except Exception as e:
                    logger.error(f"处理 {file_item.path.name} 异常: {e}", exc_info=True)
                    with counter_lock:
                        file_item.status = FileStatus.FAILED
                        file_item.error_message = str(e)
                        failed_count += 1
                        failed_files.append(file_item)
        
        # 计算总耗时和统计
        total_time = time.time() - start_time
        throughput = total_files / total_time if total_time > 0 else 0.0
        
        # 创建任务结果
        task_result = TaskResult(
            total_files=total_files,
            success_count=success_count,
            failed_count=failed_count,
            skipped_count=skipped_count,
            total_tokens=total_tokens,
            total_time=total_time,
            failed_files=failed_files
        )
        
        # 保存汇总文件
        if success_count > 0 or failed_count > 0:
            if output_format == "html":
                summary_file_path = self.document_processor.save_summary_html(
                    processed_files, task_result, output_dir
                )
                task_result.summary_file_path = summary_file_path
            elif output_format == "markdown":
                summary_file_path = self.document_processor.save_summary_markdown(
                    processed_files, task_result, output_dir
                )
                task_result.summary_file_path = summary_file_path
            else:  # txt格式
                summary_file_path = self.document_processor.save_summary_file(
                    processed_files, task_result, output_dir
                )
                task_result.summary_file_path = summary_file_path
        
        logger.info(f"并发处理完成: {total_files}文件, 耗时{total_time:.2f}秒, 吞吐量: {throughput:.2f}文件/秒")
        
        # 添加处理过的文件列表到结果对象
        task_result.processed_files = processed_files
        return task_result
        
    def _get_status_text(self, file_item: FileItem) -> str:
        """获取状态文本"""
        if file_item.status == FileStatus.COMPLETED:
            return f"✅ 完成: {file_item.path.name}"
        elif file_item.status == FileStatus.FAILED:
            return f"❌ 失败: {file_item.path.name}"
        elif file_item.status == FileStatus.SKIPPED:
            return f"⏭️ 跳过: {file_item.path.name}"
        else:
            return f"⌛ 处理中: {file_item.path.name}"
