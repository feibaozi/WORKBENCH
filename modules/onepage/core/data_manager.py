import json
import os
from datetime import datetime, timedelta
from openpyxl import Workbook, load_workbook
from PyQt5.QtCore import QFileSystemWatcher, QObject, pyqtSignal, QTimer


class DataManager(QObject):
    data_changed = pyqtSignal()
    excel_file_changed = pyqtSignal(str)  # 新增：Excel文件变化信号，传递文件路径
    
    def __init__(self, data_file=None):
        super().__init__()
        if data_file is None:
            self.data_file = os.path.join(
                os.path.dirname(__file__), 
                '..', 
                'config', 
                'product_data.json'
            )
        else:
            self.data_file = data_file
        
        self.headers = []
        self.data = []
        
        # 列名备份（用于自动恢复）
        self.header_backup = []
        self.last_header_update = None
        
        # Excel 绑定相关
        self.bound_excel = None
        self.bound_sheet = None
        self.auto_sync_enabled = False
        
        # 同步策略
        self.sync_strategy = 'merge'  # 'overwrite', 'merge', 'append'
        self.key_columns = ['期数', '版号']
        self.skip_empty_rows = True
        self.last_sync_time = None
        
        self.file_watcher = QFileSystemWatcher()
        self.file_watcher.fileChanged.connect(self._on_excel_changed)
        
        self.load_data()
    
    def load_data(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    saved_data = json.load(f)
                    self.headers = saved_data.get('headers', [])
                    self.data = saved_data.get('data', [])
                    self.bound_excel = saved_data.get('bound_excel', None)
                    self.bound_sheet = saved_data.get('bound_sheet', None)
                    self.auto_sync_enabled = saved_data.get('auto_sync_enabled', False)
                    self.sync_strategy = saved_data.get('sync_strategy', 'merge')
                    self.key_columns = saved_data.get('key_columns', ['期数', '版号'])
                    self.skip_empty_rows = saved_data.get('skip_empty_rows', True)
                    self.last_sync_time = saved_data.get('last_sync_time', None)
                    # 加载列名备份
                    self.header_backup = saved_data.get('header_backup', [])
                    self.last_header_update = saved_data.get('last_header_update', None)
                    
                    # 如果有绑定的 Excel，设置监听
                    if self.bound_excel and os.path.exists(self.bound_excel):
                        self.file_watcher.addPath(self.bound_excel)
                        
                    # 如果当前列名为空但备份有值，自动恢复
                    if not self.headers and self.header_backup:
                        self.headers = self.header_backup.copy()
            except Exception:
                self.headers = []
                self.data = []
                self.bound_excel = None
                self.bound_sheet = None
                self.auto_sync_enabled = False
                self.header_backup = []
                self.last_header_update = None
        else:
            self.headers = []
            self.data = []
            self.bound_excel = None
            self.bound_sheet = None
            self.auto_sync_enabled = False
            self.header_backup = []
            self.last_header_update = None
    
    def save_data(self):
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        saved_data = {
            'headers': self.headers,
            'data': self.data,
            'bound_excel': self.bound_excel,
            'bound_sheet': self.bound_sheet,
            'auto_sync_enabled': self.auto_sync_enabled,
            'sync_strategy': self.sync_strategy,
            'key_columns': self.key_columns,
            'skip_empty_rows': self.skip_empty_rows,
            'last_sync_time': self.last_sync_time,
            # 保存列名备份
            'header_backup': self.header_backup,
            'last_header_update': self.last_header_update
        }
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(saved_data, f, ensure_ascii=False, indent=4)
        self.data_changed.emit()
    
    def set_headers(self, headers):
        self.headers = headers
        # 自动备份列名
        self.header_backup = headers.copy()
        self.last_header_update = datetime.now().isoformat()
        self.save_data()
        # 单向同步：内置表修改不影响Excel
    
    def get_header_backup(self):
        """获取备份的列名"""
        return self.header_backup
    
    def restore_headers(self):
        """从备份恢复列名"""
        if self.header_backup:
            self.headers = self.header_backup.copy()
            self.save_data()
            return True
        return False
    
    def add_row(self, row_data):
        self.data.append(row_data)
        self.save_data()
        # 单向同步：内置表修改不影响Excel
    
    def update_row(self, index, row_data):
        if 0 <= index < len(self.data):
            self.data[index] = row_data
            self.save_data()
            # 单向同步：内置表修改不影响Excel
    
    def delete_row(self, index):
        if 0 <= index < len(self.data):
            self.data.pop(index)
            self.save_data()
            # 单向同步：内置表修改不影响Excel
    
    def clear_data(self, keep_headers=True):
        """
        清空数据
        :param keep_headers: 是否保留列名，默认为 True
        """
        if not keep_headers:
            self.headers = []
        self.data = []
        self.save_data()
        # 单向同步：内置表修改不影响Excel
    
    def get_headers(self):
        return self.headers
    
    def get_data(self):
        return self.data
    
    def get_row_count(self):
        return len(self.data)
    
    def get_column_count(self):
        return len(self.headers)
    
    def replace_data(self, new_headers, new_data):
        """替换所有数据"""
        self.headers = new_headers
        self.data = new_data
        self.save_data()
        # 单向同步：内置表修改不影响Excel
    
    def set_sync_strategy(self, strategy):
        """设置同步策略"""
        self.sync_strategy = strategy
        self.save_data()
    
    def set_key_columns(self, columns):
        """设置关键列"""
        self.key_columns = columns
        self.save_data()
    
    def set_skip_empty_rows(self, skip):
        """设置是否跳过空行"""
        self.skip_empty_rows = skip
        self.save_data()
    
    def bind_excel(self, excel_path, sheet_name='Sheet1', auto_sync=False):
        # 移除旧的监听
        if self.bound_excel and self.file_watcher.files():
            self.file_watcher.removePath(self.bound_excel)
        
        self.bound_excel = excel_path
        self.bound_sheet = sheet_name
        self.auto_sync_enabled = auto_sync
        
        # 添加新的监听
        if excel_path and os.path.exists(excel_path):
            self.file_watcher.addPath(excel_path)
        
        self.save_data()
        
        # 首次同步
        if auto_sync:
            self.sync_from_excel()
    
    def unbind_excel(self):
        if self.bound_excel and self.file_watcher.files():
            self.file_watcher.removePath(self.bound_excel)
        
        self.bound_excel = None
        self.bound_sheet = None
        self.auto_sync_enabled = False
        self.save_data()
    
    def set_auto_sync(self, enabled):
        self.auto_sync_enabled = enabled
        self.save_data()
    
    def get_bound_excel(self):
        return self.bound_excel
    
    def get_bound_sheet(self):
        return self.bound_sheet
    
    def is_auto_sync_enabled(self):
        return self.auto_sync_enabled
    
    def _format_cell_value(self, cell):
        """
        根据单元格样式格式化单元格值，保留原始格式
        """
        if cell is None:
            return ''
        
        value = cell.value
        
        if value is None:
            return ''
        
        # 检查是否有数字格式
        if cell.data_type == 'n':
            # 获取单元格样式
            number_format = cell.number_format if hasattr(cell, 'number_format') else 'General'
            
            # 处理日期格式
            date_formats = ['m/d/yyyy', 'mm/dd/yyyy', 'yyyy/m/d', 'yyyy/mm/dd', 
                           'd-mmm-yy', 'mmm-yy', 'yyyy年m月d日', 'yyyy年mm月dd日',
                           '[$-409]yyyy/m/d;@', '[$-409]yyyy年m月d日;@']
            
            # 处理日期时间格式
            datetime_formats = ['m/d/yyyy h:mm', 'm/d/yyyy h:mm AM/PM', 
                                'yyyy/m/d h:mm', 'yyyy-mm-dd h:mm:ss']
            
            # 处理百分比格式
            if '0%' in number_format or '0.00%' in number_format:
                percentage_value = value * 100
                if '0.00%' in number_format:
                    return f'{percentage_value:.2f}%'
                elif '0.0%' in number_format:
                    return f'{percentage_value:.1f}%'
                else:
                    return f'{int(percentage_value)}%'
            
            # 处理日期格式
            for fmt in date_formats:
                if fmt.lower() in number_format.lower() or number_format.lower() in fmt.lower():
                    if isinstance(value, (int, float)):
                        try:
                            base_date = datetime(1899, 12, 30)
                            date_value = base_date + timedelta(days=value)
                            return date_value.strftime('%Y年%m月%d日')
                        except:
                            return str(value)
                    elif isinstance(value, datetime):
                        return value.strftime('%Y年%m月%d日')
            
            # 处理日期时间格式
            for fmt in datetime_formats:
                if fmt.lower() in number_format.lower():
                    if isinstance(value, (int, float)):
                        try:
                            base_date = datetime(1899, 12, 30)
                            date_value = base_date + timedelta(days=value)
                            return date_value.strftime('%Y年%m月%d日 %H:%M:%S')
                        except:
                            return str(value)
                    elif isinstance(value, datetime):
                        return value.strftime('%Y年%m月%d日 %H:%M:%S')
        
        # 默认处理：日期对象
        if isinstance(value, datetime):
            return value.strftime('%Y年%m月%d日')
        
        # 默认：转换为字符串
        return str(value)
    
    def read_excel_with_results(self, excel_path, sheet_name=None):
        """
        读取Excel数据，保留原始格式。
        用 data_only=True 获取公式计算结果，同时用 cell.number_format 精确判断每列的格式。
        返回：(headers, data)
        """
        print(f"[DEBUG] read_excel_with_results: 文件路径: {excel_path}")
        print(f"[DEBUG] read_excel_with_results: 工作表: {sheet_name}")
        
        try:
            wb = load_workbook(excel_path, data_only=True)
            print(f"[DEBUG] read_excel_with_results: Excel文件打开成功")
            
            if sheet_name is None:
                sheet_name = wb.sheetnames[0]
            
            if sheet_name not in wb.sheetnames:
                print(f"[DEBUG] read_excel_with_results: 工作表不存在: {sheet_name}")
                wb.close()
                return [], []
            
            ws = wb[sheet_name]
            print(f"[DEBUG] read_excel_with_results: 工作表: {sheet_name}")
            
            headers = []
            data = []
            
            all_rows = []
            for row in ws.iter_rows():
                all_rows.append(row)
            
            if all_rows:
                headers = [str(c.value) if c.value is not None else '' for c in all_rows[0]]
                print(f"[DEBUG] read_excel_with_results: 表头: {headers}")
            
            for row_cells in all_rows[1:]:
                has_value = False
                row_data = {}
                
                for i, cell in enumerate(row_cells):
                    header = headers[i] if i < len(headers) else f'Column_{i}'
                    formatted_value = self._format_cell_value(cell)
                    row_data[header] = formatted_value
                    
                    if formatted_value.strip():
                        has_value = True
                
                if not self.skip_empty_rows or has_value:
                    data.append(row_data)
            
            wb.close()
            print(f"[DEBUG] read_excel_with_results: 数据行数: {len(data)}")
            return headers, data
            
        except PermissionError:
            print(f"[ERROR] read_excel_with_results: 文件被占用: {excel_path}")
            raise
        except FileNotFoundError:
            print(f"[ERROR] read_excel_with_results: 文件不存在: {excel_path}")
            raise
        except Exception as e:
            print(f"[ERROR] read_excel_with_results: 未知错误: {str(e)}")
            raise
    
    def sync_with_preview(self, excel_path, sheet_name=None):
        """
        预览同步变更，不实际执行
        返回：(preview_info, headers, new_data)
        """
        excel_headers, excel_data = self.read_excel_with_results(excel_path, sheet_name)
        
        preview = {
            'strategy': self.sync_strategy,
            'excel_row_count': len(excel_data),
            'builtin_row_count': len(self.data),
            'new_rows': 0,
            'updated_rows': 0,
            'deleted_rows': 0,
            'merged_data': None,
            'headers': excel_headers
        }
        
        if self.sync_strategy == 'overwrite':
            # 完全覆盖
            preview['new_rows'] = len(excel_data)
            preview['deleted_rows'] = len(self.data)
            preview['merged_data'] = excel_data
            preview['headers'] = excel_headers
            
        elif self.sync_strategy == 'append':
            # 追加模式
            preview['new_rows'] = len(excel_data)
            preview['merged_data'] = self.data + excel_data
            preview['headers'] = self.headers if self.headers else excel_headers
            
        elif self.sync_strategy == 'merge':
            # 智能合并
            merged_data = self.data.copy()
            update_count = 0
            new_count = 0
            
            for excel_row in excel_data:
                match_found = False
                
                for i, builtin_row in enumerate(merged_data):
                    # 检查关键列是否都匹配
                    match = True
                    for key_col in self.key_columns:
                        if key_col in excel_row and key_col in builtin_row:
                            excel_val = str(excel_row[key_col]).strip()
                            builtin_val = str(builtin_row[key_col]).strip()
                            if excel_val != builtin_val:
                                match = False
                                break
                        else:
                            match = False
                            break
                    
                    if match:
                        # 匹配成功 - 更新这一行
                        merged_data[i] = {**builtin_row, **excel_row}
                        update_count += 1
                        match_found = True
                        break
                
                if not match_found:
                    # 匹配失败 - 新增这一行
                    merged_data.append(excel_row)
                    new_count += 1
            
            preview['updated_rows'] = update_count
            preview['new_rows'] = new_count
            preview['merged_data'] = merged_data
            preview['headers'] = excel_headers
        
        return preview
    
    def sync_from_excel(self):
        if not self.bound_excel:
            print(f"[DEBUG] sync_from_excel: bound_excel is None")
            return False
        
        if not os.path.exists(self.bound_excel):
            print(f"[DEBUG] sync_from_excel: 文件不存在: {self.bound_excel}")
            return False
        
        print(f"[DEBUG] sync_from_excel: 开始同步，文件: {self.bound_excel}")
        print(f"[DEBUG] sync_from_excel: 工作表: {self.bound_sheet}")
        
        try:
            # 读取Excel数据
            print(f"[DEBUG] sync_from_excel: 开始读取Excel...")
            excel_headers, excel_data = self.read_excel_with_results(
                self.bound_excel, 
                self.bound_sheet
            )
            print(f"[DEBUG] sync_from_excel: 读取成功，表头: {excel_headers}")
            print(f"[DEBUG] sync_from_excel: 数据行数: {len(excel_data)}")
            
            if self.sync_strategy == 'overwrite':
                # 完全覆盖
                self.headers = excel_headers
                self.data = excel_data
                
            elif self.sync_strategy == 'append':
                # 追加模式
                if not self.headers:
                    self.headers = excel_headers
                for row in excel_data:
                    self.data.append(row)
                    
            elif self.sync_strategy == 'merge':
                # 智能合并
                merged_data = self.data.copy()
                
                for excel_row in excel_data:
                    match_found = False
                    
                    for i, builtin_row in enumerate(merged_data):
                        # 检查关键列是否都匹配
                        match = True
                        for key_col in self.key_columns:
                            if (key_col in excel_row and key_col in builtin_row):
                                excel_val = str(excel_row[key_col]).strip()
                                builtin_val = str(builtin_row[key_col]).strip()
                                if excel_val != builtin_val:
                                    match = False
                                    break
                            else:
                                match = False
                                break
                        
                        if match:
                            # 匹配成功 - 更新这一行
                            merged_data[i] = {**builtin_row, **excel_row}
                            match_found = True
                            break
                    
                    if not match_found:
                        # 匹配失败 - 新增这一行
                        merged_data.append(excel_row)
                
                self.headers = excel_headers
                self.data = merged_data
            
            # 更新同步时间
            self.last_sync_time = datetime.now().isoformat()
            self.save_data()
            return True
            
        except PermissionError:
            print(f"[ERROR] sync_from_excel: 文件被占用: {self.bound_excel}")
            return False
        except FileNotFoundError:
            print(f"[ERROR] sync_from_excel: 文件不存在: {self.bound_excel}")
            return False
        except Exception as e:
            print(f"[ERROR] sync_from_excel: 同步失败 - {type(e).__name__}: {str(e)}")
            return False
    
    def _sync_to_excel(self):
        if not self.bound_excel:
            return
        
        try:
            # 使用临时文件保存，避免文件被占用的问题
            temp_path = self.bound_excel + '.tmp'
            self.export_to_excel(temp_path)
            
            # 尝试替换原文件，可能会失败（文件被占用）
            if os.path.exists(self.bound_excel):
                try:
                    os.replace(temp_path, self.bound_excel)
                except Exception:
                    # 如果替换失败，可能是文件被占用，不报错
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
            else:
                os.rename(temp_path, self.bound_excel)
        except Exception:
            pass
    
    def _on_excel_changed(self, path):
        if not self.auto_sync_enabled:
            return
        
        # 使用 QTimer 延迟加载，防止多次触发
        QTimer.singleShot(2000, lambda: self._delayed_notify(path))
    
    def _delayed_notify(self, path):
        if not self.auto_sync_enabled:
            return
        
        # 发出信号通知UI层，由UI层询问用户是否同步
        self.excel_file_changed.emit(path)
    
    def import_from_excel(self, excel_path, sheet_name=None):
        wb = load_workbook(excel_path, read_only=True)
        if sheet_name is None:
            sheet_name = wb.sheetnames[0]
        ws = wb[sheet_name]
        
        self.headers = []
        self.data = []
        first_row = True
        for row in ws.iter_rows(values_only=True):
            if first_row:
                self.headers = [str(cell) if cell else '' for cell in row]
                first_row = False
            else:
                row_data = {}
                for i, cell in enumerate(row):
                    header = self.headers[i] if i < len(self.headers) else f'Column_{i}'
                    row_data[header] = str(cell) if cell else ''
                if any(row_data.values()):
                    self.data.append(row_data)
        
        wb.close()
        self.save_data()
    
    def export_to_excel(self, excel_path):
        wb = Workbook()
        ws = wb.active
        ws.title = "产品参数" if self.bound_sheet is None else self.bound_sheet
        
        if self.headers:
            ws.append(self.headers)
            for row_data in self.data:
                row = []
                for header in self.headers:
                    row.append(row_data.get(header, ''))
                ws.append(row)
        
        wb.save(excel_path)
