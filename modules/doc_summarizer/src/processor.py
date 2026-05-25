from pathlib import Path
from datetime import datetime
import time
from typing import List, Optional, Callable, Dict, Any
import json

from models import FileItem, FileType, FileStatus, TaskResult
from extractors import get_extractor
from llm_client import LLMClient
from config import ConfigManager
from cache import CacheManager, compute_file_hash, compute_string_hash
from logger import get_logger

logger = get_logger("processor")


class DocumentProcessor:
    def __init__(self, config: ConfigManager):
        self.config = config
        # 直接传入简化的配置格式
        cache_config = {
            'enabled': config.get('cache.enabled', True),
            'max_memory_size': config.get('cache.max_memory_size', 100),
            'max_disk_size_mb': config.get('cache.max_disk_size_mb', 1024),
            'ttl_days': config.get('cache.ttl_days', 7)
        }
        self.cache_manager = CacheManager(cache_config)

    def scan_files(self, path: Path, recursive: bool = True) -> List[FileItem]:
        files = []
        enabled_types = self.config.get("file_types.enabled", [])
        max_size = self.config.get("file_types.max_file_size_mb", 50) * 1024 * 1024

        if path.is_file():
            paths_to_check = [path]
        else:
            pattern = "**/*" if recursive else "*"
            paths_to_check = list(path.glob(pattern))

        for file_path in paths_to_check:
            if file_path.is_file():
                suffix = file_path.suffix.lower().lstrip('.')
                if suffix in enabled_types:
                    if file_path.stat().st_size <= max_size:
                        file_type = FileType(suffix)
                        files.append(FileItem(path=file_path, file_type=file_type))

        return files

    def get_prompt_for_file(self, file_item: FileItem) -> str:
        if file_item.custom_prompt:
            return file_item.custom_prompt

        if self.config.get("prompt.use_custom", False):
            global_prompt = self.config.get("prompt.global_prompt", "")
            if global_prompt:
                return global_prompt

        default_prompts = self.config.get("prompt.default_by_type", {})
        return default_prompts.get(file_item.file_type.value, "请总结以下内容。")

    def build_full_prompt(self, file_item: FileItem, content: str) -> str:
        base_prompt = self.get_prompt_for_file(file_item)
        return f"""{base_prompt}

文档内容：
{content}
"""

    def get_individual_output_path(self, file_item: FileItem, output_dir: Optional[Path] = None) -> Path:
        if output_dir is None:
            output_setting = self.config.get("general.default_output_dir", "desktop")
            if output_setting == "desktop":
                output_dir = Path.home() / "Desktop"
            else:
                output_dir = Path(output_setting)

        output_dir.mkdir(parents=True, exist_ok=True)
        output_format = self.config.get("general.output_format", "txt")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"{file_item.path.stem}_总结_{timestamp}.{output_format}"
        return output_dir / output_filename

    def get_summary_output_path(self, output_dir: Optional[Path] = None) -> Path:
        if output_dir is None:
            output_setting = self.config.get("general.default_output_dir", "desktop")
            if output_setting == "desktop":
                output_dir = Path.home() / "Desktop"
            else:
                output_dir = Path(output_setting)

        output_dir.mkdir(parents=True, exist_ok=True)
        output_format = self.config.get("general.output_format", "txt")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"文档汇总总结_{timestamp}.{output_format}"
        return output_dir / output_filename

    def save_individual_file(self, file_item: FileItem, output_dir: Optional[Path] = None):
        output_path = self.get_individual_output_path(file_item, output_dir)
        # 使用 utf-8-sig 确保 Windows 记事本正确显示中文
        with open(output_path, 'w', encoding='utf-8-sig') as f:
            f.write(f"原文件: {file_item.path.name}\n")
            f.write(f"文件类型: {file_item.file_type.value.upper()}\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*50}\n\n")
            f.write(file_item.summary or "")

    def save_summary_file(self, processed_files: List[FileItem], task_result: TaskResult, output_dir: Optional[Path] = None):
        output_path = self.get_summary_output_path(output_dir)
        # 使用 utf-8-sig 确保 Windows 记事本正确显示中文
        with open(output_path, 'w', encoding='utf-8-sig') as f:
            f.write(f"{'='*60}\n")
            f.write(f"文档汇总总结\n")
            f.write(f"{'='*60}\n\n")
            
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"总文件数: {task_result.total_files}\n")
            f.write(f"成功处理: {task_result.success_count}\n")
            f.write(f"处理失败: {task_result.failed_count}\n")
            f.write(f"跳过文件: {task_result.skipped_count}\n")
            f.write(f"总Token数: {task_result.total_tokens}\n")
            f.write(f"总耗时: {task_result.total_time:.2f}秒\n")
            f.write(f"\n{'='*60}\n\n")
            
            for idx, file_item in enumerate(processed_files, 1):
                f.write(f"\n{'#'*60}\n")
                f.write(f"文件 {idx}: {file_item.path.name}\n")
                f.write(f"{'#'*60}\n\n")
                
                f.write(f"文件路径: {file_item.path}\n")
                f.write(f"文件类型: {file_item.file_type.value.upper()}\n")
                f.write(f"处理状态: {file_item.status.value}\n")
                
                if file_item.status == FileStatus.COMPLETED:
                    f.write(f"使用Token: {file_item.token_usage or '未知'}\n")
                
                f.write(f"\n{'-'*60}\n\n")
                
                if file_item.status == FileStatus.COMPLETED and file_item.summary:
                    f.write(f"总结内容:\n\n")
                    f.write(file_item.summary)
                elif file_item.status == FileStatus.FAILED:
                    f.write(f"错误信息: {file_item.error_message or '未知错误'}")
                elif file_item.status == FileStatus.SKIPPED:
                    f.write(f"文件已存在，跳过处理")
                
                f.write(f"\n\n{'='*60}\n")
            
            if task_result.failed_files:
                f.write(f"\n\n{'='*60}\n")
                f.write(f"处理失败的文件列表\n")
                f.write(f"{'='*60}\n\n")
                for failed_file in task_result.failed_files:
                    f.write(f"- {failed_file.path.name}: {failed_file.error_message or '未知错误'}\n")
        
        return output_path
    
    def save_summary_html(self, processed_files: List[FileItem], 
                           task_result: TaskResult, output_dir: Optional[Path] = None) -> Path:
        """保存为HTML+MathJax格式"""
        if output_dir is None:
            output_setting = self.config.get("general.default_output_dir", "desktop")
            if output_setting == "desktop":
                output_dir = Path.home() / "Desktop"
            else:
                output_dir = Path(output_setting)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = output_dir / f"文档汇总总结_{timestamp}.html"
        
        # 调用HTML生成器
        from output_generators import HTMLMathJaxGenerator
        generator = HTMLMathJaxGenerator()
        generator.generate_document(processed_files, task_result, output_path)
        
        return output_path
    
    def save_summary_markdown(self, processed_files: List[FileItem],
                              task_result: TaskResult, output_dir: Optional[Path] = None) -> Path:
        """保存为Markdown格式"""
        if output_dir is None:
            output_setting = self.config.get("general.default_output_dir", "desktop")
            if output_setting == "desktop":
                output_dir = Path.home() / "Desktop"
            else:
                output_dir = Path(output_setting)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = output_dir / f"文档汇总总结_{timestamp}.md"
        
        # 调用Markdown生成器
        from output_generators import MarkdownGenerator
        generator = MarkdownGenerator()
        generator.generate_document(processed_files, task_result, output_path)
        
        return output_path

    def _get_cache_key(self, file_item: FileItem) -> str:
        """构建缓存键"""
        file_hash = compute_file_hash(file_item.path)
        config_hash = compute_string_hash(json.dumps(self.config._config, sort_keys=True))
        return f"result:{file_hash}:{config_hash}"

    def _restore_from_cache(self, file_item: FileItem, cached_data: Dict) -> FileItem:
        """从缓存恢复处理结果"""
        file_item.summary = cached_data.get('summary', '')
        file_item.token_usage = cached_data.get('token_usage', 0)
        file_item.status = FileStatus.COMPLETED
        file_item.extracted_content = cached_data.get('content', '')
        file_item.metadata = cached_data.get('metadata', {})
        file_item.start_time = datetime.now()
        file_item.end_time = datetime.now()
        file_item.error_message = None
        return file_item

    def _save_to_cache(self, file_item: FileItem) -> None:
        """保存处理结果到缓存"""
        cache_key = self._get_cache_key(file_item)
        cache_data = {
            'summary': file_item.summary,
            'token_usage': file_item.token_usage,
            'content': file_item.extracted_content,
            'metadata': file_item.metadata,
            'timestamp': datetime.now().isoformat()
        }
        self.cache_manager.set(cache_key, cache_data)

    def process_single_file(
        self,
        file_item: FileItem,
        llm_client: LLMClient,
        output_dir: Optional[Path] = None,
        progress_callback: Optional[Callable[[str, int, int], None]] = None
    ) -> FileItem:
        file_item.start_time = datetime.now()

        # 先检查缓存
        cache_key = self._get_cache_key(file_item)
        cached_data = self.cache_manager.get(cache_key)
        if cached_data is not None:
            if progress_callback:
                progress_callback(f"🎯 缓存命中: {file_item.path.name}", -1, -1)
            logger.info(f"缓存命中，直接返回: {file_item.path.name}")
            return self._restore_from_cache(file_item, cached_data)

        try:
            file_item.status = FileStatus.EXTRACTING
            if progress_callback:
                progress_callback(f"正在提取: {file_item.path.name}", -1, -1)

            extractor = get_extractor(file_item.file_type)
            file_item.extracted_content = extractor.extract(file_item.path)
            file_item.metadata = extractor.get_metadata(file_item.path)
            file_item.status = FileStatus.EXTRACTED

            file_item.status = FileStatus.CALLING_API
            if progress_callback:
                progress_callback(f"正在生成总结: {file_item.path.name}", -1, -1)

            full_prompt = self.build_full_prompt(file_item, file_item.extracted_content)
            summary, tokens = llm_client.chat(full_prompt)
            file_item.summary = summary
            file_item.token_usage = tokens

            file_item.status = FileStatus.COMPLETED

            # 保存到缓存
            self._save_to_cache(file_item)

        except Exception as e:
            logger.error(f"处理 {file_item.path.name} 失败: {e}", exc_info=True)
            file_item.status = FileStatus.FAILED
            file_item.error_message = str(e)

        file_item.end_time = datetime.now()
        return file_item

    def process_files(
        self,
        files: List[FileItem],
        llm_client: LLMClient,
        output_dir: Optional[Path] = None,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        save_individual_files: bool = False,
        output_format: str = "html"
    ) -> TaskResult:
        start_time = time.time()
        success_count = 0
        failed_count = 0
        skipped_count = 0
        total_tokens = 0
        failed_files = []
        processed_files = []

        for idx, file_item in enumerate(files):
            if progress_callback:
                progress_callback(f"准备处理: {file_item.path.name}", idx, len(files))

            processed_item = self.process_single_file(file_item, llm_client, output_dir, progress_callback)
            processed_files.append(processed_item)

            if processed_item.status == FileStatus.COMPLETED:
                success_count += 1
                if processed_item.token_usage:
                    total_tokens += processed_item.token_usage
                
                if save_individual_files:
                    self.save_individual_file(processed_item, output_dir)
            
            elif processed_item.status == FileStatus.FAILED:
                failed_count += 1
                failed_files.append(processed_item)
            elif processed_item.status == FileStatus.SKIPPED:
                skipped_count += 1

        total_time = time.time() - start_time

        task_result = TaskResult(
            total_files=len(files),
            success_count=success_count,
            failed_count=failed_count,
            skipped_count=skipped_count,
            total_tokens=total_tokens,
            total_time=total_time,
            failed_files=failed_files
        )

        if success_count > 0 or failed_count > 0:
            # 根据格式选择保存方式
            if output_format == "html":
                summary_file_path = self.save_summary_html(processed_files, task_result, output_dir)
                task_result.summary_file_path = summary_file_path
            elif output_format == "markdown":
                summary_file_path = self.save_summary_markdown(processed_files, task_result, output_dir)
                task_result.summary_file_path = summary_file_path
            else:  # txt格式
                summary_file_path = self.save_summary_file(processed_files, task_result, output_dir)
                task_result.summary_file_path = summary_file_path

        return task_result
