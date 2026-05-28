import os
import pandas as pd
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter

from .base_strategy import ProcessingStrategy


class WeeklyStrategy(ProcessingStrategy):
    def get_mode_name(self) -> str:
        return "周度认申赎处理"

    def get_business_category_filter(self) -> dict:
        return {"固定收益": True, "证券产品": "keyword"}

    def should_exclude_cash_management(self) -> bool:
        return True

    def get_custom_filters(self) -> list:
        return []

    def get_keyword_sheets(self) -> list:
        return [
            ("鑫柏", "鑫柏明细"),
            ("中金鑫安", "鑫安明细"),
            ("鑫添利", "中金现金宝申赎明细"),
            ("建信金选添利", "建信鑫添利申赎明细"),
            ("鑫益", "鑫益（6个月以内）明细"),
            ("鑫粤", "鑫粤明细"),
        ]

    def get_output_folders(self) -> list:
        return ["固收明细", "鑫柏明细", "鑫安明细", "中金现金宝申赎明细",
                "建信鑫添利申赎明细", "鑫益（6个月以内）明细", "鑫粤明细"]

    def write_output(self, writer, df_base, df_filtered, mapping, keywords, output_dir):
        from ..common import apply_keyword_filter

        business_cat_col = mapping.business_category_col

        fixed_income = df_filtered[df_filtered[business_cat_col] == '固定收益']
        securities = df_filtered[df_filtered[business_cat_col] == '证券产品']
        securities_filtered = apply_keyword_filter(securities, keywords, mapping)

        df_fixed_income_detail = pd.concat([fixed_income, securities_filtered], ignore_index=True)
        df_fixed_income_detail.to_excel(writer, sheet_name="固收明细", index=False)
        # 立即为固收明细创建对应的汇总表
        self._create_single_summary_sheet(writer, "固收明细", "固收汇总")

        keyword_sheets = self.get_keyword_sheets()
        product_col = mapping.product_col

        for keyword, sheet_name in keyword_sheets:
            safe_sheet_name = sheet_name[:31]
            if product_col:
                df_keyword = df_filtered[df_filtered[product_col].astype(str).str.contains(keyword, na=False)]
                if len(df_keyword) > 0:
                    df_keyword.to_excel(writer, sheet_name=safe_sheet_name, index=False)
                else:
                    empty_df = pd.DataFrame([["无数据"]], columns=["提示"])
                    empty_df.to_excel(writer, sheet_name=safe_sheet_name, index=False, header=False)
            else:
                empty_df = pd.DataFrame([["无数据"]], columns=["提示"])
                empty_df.to_excel(writer, sheet_name=safe_sheet_name, index=False, header=False)
            
            # 立即为每个明细表创建对应的汇总表
            safe_summary_name = (sheet_name.replace("明细", "汇总"))[:31]
            self._create_single_summary_sheet(writer, safe_sheet_name, safe_summary_name)

        # 先为已有单元格设置楷体（只修改现有单元格，避免创建新单元格或触发表对象）
        try:
            self._apply_font_format(writer)
        except Exception:
            # 字体设置非关键功能，若出错则忽略以保证输出成功
            pass
        # 之后创建 Excel Table（基于已存在单元格）
        self._create_super_tables(writer)

    def _create_super_tables(self, writer):
        workbook = writer.book
        sheet_names = ["固收明细", "鑫柏明细", "鑫安明细", "中金现金宝申赎明细",
                       "建信鑫添利申赎明细", "鑫益（6个月以内）明细", "鑫粤明细"]
        for idx, sheet_name in enumerate(sheet_names, start=1):
            if sheet_name not in workbook.sheetnames:
                continue
            worksheet = workbook[sheet_name]
            max_row = worksheet.max_row
            max_col = worksheet.max_column

            # 跳过空白或无数据的 sheet
            if max_row <= 1 and worksheet['A1'].value == "无数据":
                continue
            if max_row == 0 or max_col == 0:
                continue

            # 如果已经存在表则跳过，避免重复或冲突
            existing_tables = getattr(worksheet, 'tables', None) or getattr(worksheet, '_tables', None)
            if existing_tables:
                continue

            table_range = f"A1:{get_column_letter(max_col)}{max_row}"
            # 使用仅含 ASCII 的唯一表名，避免使用中文或特殊字符导致 XML 问题
            display_name = f"Table_{idx}"
            table = Table(displayName=display_name, ref=table_range)
            style = TableStyleInfo(
                name="TableStyleMedium9",
                showFirstColumn=False,
                showLastColumn=False,
                showRowStripes=True,
                showColumnStripes=False
            )
            table.tableStyleInfo = style
            worksheet.add_table(table)

    def _create_single_summary_sheet(self, writer, detail_sheet_name, summary_sheet_name):
        """为一个明细表创建对应的空白汇总表（带黄色标签）"""
        workbook = writer.book
        if detail_sheet_name in workbook.sheetnames:
            summary_ws = workbook.create_sheet(title=summary_sheet_name)
            summary_ws.sheet_properties.tabColor = "FFFF00"

    def _create_summary_sheets(self, writer):
        """为每个明细表创建对应的空白汇总表"""
        workbook = writer.book
        
        # 明细表与汇总表的对应关系
        summary_mappings = [
            ("固收明细", "固收汇总"),
            ("鑫柏明细", "鑫柏汇总"),
            ("鑫安明细", "鑫安汇总"),
            ("中金现金宝申赎明细", "中金现金宝申赎汇总"),
            ("建信鑫添利申赎明细", "建信鑫添利申赎汇总"),
            ("鑫益（6个月以内）明细", "鑫益（6个月以内）汇总"),
            ("鑫粤明细", "鑫粤汇总"),
        ]
        
        # 创建所有汇总表（先不重新排列顺序，以避免与 Table 对象冲突）
        for detail_sheet, summary_sheet in summary_mappings:
            if detail_sheet in workbook.sheetnames:
                summary_ws = workbook.create_sheet(title=summary_sheet[:31])
                summary_ws.sheet_properties.tabColor = "FFFF00"

    def _apply_font_format(self, writer):
        """为所有已存在单元格设置楷体（只修改已有单元格，跳过空白和不存在的单元格）。

        说明：使用 worksheet._cells 直接访问已存在的单元格对象，避免通过 iter_rows
        或访问未初始化单元格而触发表对象或创建新单元格。此操作在大多数 openpyxl
        版本中有效，但仍使用 try/except 以防边缘情况出错。
        """
        from openpyxl.styles import Font

        workbook = writer.book
        kai_ti_font = Font(name="楷体")

        for sheet_name in list(workbook.sheetnames):
            try:
                worksheet = workbook[sheet_name]
            except Exception:
                continue

            # 直接访问 worksheet._cells 中已有的单元格
            cells = getattr(worksheet, '_cells', {})
            if not cells:
                continue

            for cell in list(cells.values()):
                try:
                    if cell.value is not None:
                        cell.font = kai_ti_font
                except Exception:
                    # 忽略个别单元格设置错误
                    continue
