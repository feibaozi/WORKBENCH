import os
import queue
import threading
from datetime import datetime
import pandas as pd

from . import common
from .strategies.daily_strategy import DailyStrategy
from .strategies.weekly_strategy import WeeklyStrategy


class ProcessingEngine:
    def __init__(self, keywords_cache, config_manager):
        self._keywords_cache = keywords_cache
        self._config = config_manager
        self._progress_queue = queue.Queue()
        self._cancel_flag = threading.Event()

    def get_progress_queue(self) -> queue.Queue:
        return self._progress_queue

    def start_processing(self, data_file: str, keywords_file: str,
                         output_dir: str, mode: str):
        self._cancel_flag.clear()
        thread = threading.Thread(
            target=self._process,
            args=(data_file, keywords_file, output_dir, mode),
            daemon=True
        )
        thread.start()

    def cancel(self):
        self._cancel_flag.set()
        self._progress_queue.put({"step": "cancelled", "msg": "处理已取消"})

    def _emit(self, step: str, msg: str, progress: int = 0):
        self._progress_queue.put({"step": step, "msg": msg, "progress": progress})

    def _check_cancel(self):
        if self._cancel_flag.is_set():
            raise InterruptedError("用户取消了处理")

    def _process(self, data_file: str, keywords_file: str,
                 output_dir: str, mode: str):
        try:
            self._check_cancel()
            self._emit("reading", "正在读取销售汇总文件...", 5)

            df = common.read_sales_data(data_file)

            self._emit("reading", f"读取完成，共 {len(df)} 行数据", 10)
            self._check_cancel()

            self._emit("parsing", "正在识别列结构...", 15)
            mapping = common.identify_columns(df)

            self._emit("parsing", "正在处理委托份额列...", 20)
            df = common.convert_share_to_amount(df, mapping)

            self._emit("filtering", "正在加载关键字列表...", 25)
            keywords = self._keywords_cache.load_keywords(keywords_file)

            self._emit("filtering", f"关键字数量: {len(keywords)}", 30)
            self._check_cancel()

            self._emit("filtering", "正在应用基础筛选（排除T1/代销）...", 35)
            df_base = df.copy()
            df_filtered = common.apply_base_filters(df, mapping)

            self._emit("filtering", f"基础筛选后: {len(df_filtered)} 行", 40)
            self._check_cancel()

            if mode == "daily":
                strategy = DailyStrategy(self._config.custom_exclude_keywords)
            else:
                strategy = WeeklyStrategy()

            self._emit("processing", f"正在执行{strategy.get_mode_name()}策略...", 45)

            current_time = datetime.now()
            if mode == "daily":
                time_str = current_time.strftime("%Y年%m月%d日 %H时%M分%S秒")
                output_filename = f"daliy{time_str}日打款.xlsx"
            else:
                time_str = current_time.strftime("%Y%m%d_%H时%M分%S秒")
                output_filename = f"weekly{time_str}周认申赎.xlsx"

            output_path = os.path.join(output_dir, output_filename)
            output_render_dir = os.path.dirname(output_path)
            if output_render_dir and not os.path.exists(output_render_dir):
                os.makedirs(output_render_dir, exist_ok=True)

            self._emit("processing", f"正在写入Excel文件: {output_filename}", 60)
            self._check_cancel()

            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                try:
                    strategy.write_output(writer, df_base, df_filtered, mapping, keywords, output_dir)
                except Exception:
                    if not writer.book.sheetnames:
                        pd.DataFrame([["处理失败"]], columns=["提示"]).to_excel(
                            writer, sheet_name='错误', index=False, header=False
                        )
                    raise

            self._emit("processing", "Excel文件写入完成", 90)
            self._check_cancel()

            self._add_recent(data_file, mode)

            self._emit("done", f"处理完成！输出文件: {output_filename}", 100)
            self._emit("done_path", output_path, 100)

        except InterruptedError:
            self._emit("cancelled", "处理已被取消", 0)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._emit("error", f"处理失败: {e}", 0)

    def _add_recent(self, file_path, mode):
        try:
            self._config.add_recent_file(file_path, mode)
        except Exception:
            pass
