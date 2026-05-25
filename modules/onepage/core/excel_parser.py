from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
import os


class ExcelParser:
    def __init__(self):
        self.workbook = None
        self.sheet = None
        self.headers = []
        self.data = []
    
    def open_file(self, file_path):
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        self.workbook = load_workbook(file_path, read_only=True)
        return self.workbook.sheetnames
    
    def select_sheet(self, sheet_name):
        if self.workbook is None:
            raise Exception("请先打开Excel文件")
        
        self.sheet = self.workbook[sheet_name]
        self._parse_data()
    
    def _parse_data(self):
        if self.sheet is None:
            return
        
        self.headers = []
        self.data = []
        
        first_row = True
        for row in self.sheet.iter_rows(values_only=True):
            if first_row:
                self.headers = [str(cell) if cell else "" for cell in row]
                first_row = False
            else:
                row_data = {}
                for i, cell in enumerate(row):
                    header = self.headers[i] if i < len(self.headers) else f"Column_{i}"
                    row_data[header] = str(cell) if cell else ""
                if any(row_data.values()):
                    self.data.append(row_data)
    
    def get_headers(self):
        return self.headers
    
    def get_data(self):
        return self.data
    
    def get_data_as_table(self):
        if not self.headers or not self.data:
            return [], []
        
        table_data = []
        for row in self.data:
            row_values = []
            for header in self.headers:
                row_values.append(row.get(header, ""))
            table_data.append(row_values)
        
        return self.headers, table_data
    
    def get_row_count(self):
        return len(self.data)
    
    def get_column_count(self):
        return len(self.headers)
    
    def close(self):
        if self.workbook:
            self.workbook.close()
            self.workbook = None
            self.sheet = None
            self.headers = []
            self.data = []
