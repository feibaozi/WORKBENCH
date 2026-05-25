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
            ("鑫益", "鑫益明细"),
            ("鑫粤", "鑫粤明细"),
        ]

    def get_output_folders(self) -> list:
        return ["固收明细", "鑫柏明细", "鑫安明细", "中金现金宝申赎明细",
                "建信鑫添利申赎明细", "鑫益明细", "鑫粤明细"]

    def write_output(self, writer, df_base, df_filtered, mapping, keywords, output_dir):
        from ..common import apply_keyword_filter

        business_cat_col = mapping.business_category_col

        fixed_income = df_filtered[df_filtered[business_cat_col] == '固定收益']
        securities = df_filtered[df_filtered[business_cat_col] == '证券产品']
        securities_filtered = apply_keyword_filter(securities, keywords, mapping)

        df_fixed_income_detail = pd.concat([fixed_income, securities_filtered], ignore_index=True)
        df_fixed_income_detail.to_excel(writer, sheet_name="固收明细", index=False)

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

        self._create_super_tables(writer)

    def _create_super_tables(self, writer):
        workbook = writer.book
        sheet_names = ["固收明细", "鑫柏明细", "鑫安明细", "中金现金宝申赎明细",
                       "建信鑫添利申赎明细", "鑫益明细", "鑫粤明细"]

        for sheet_name in sheet_names:
            if sheet_name not in workbook.sheetnames:
                continue
            worksheet = workbook[sheet_name]
            max_row = worksheet.max_row
            max_col = worksheet.max_column

            if max_row <= 1 and worksheet['A1'].value == "无数据":
                continue

            table_range = f"A1:{get_column_letter(max_col)}{max_row}"
            table = Table(displayName=f"Table_{sheet_name}", ref=table_range)
            style = TableStyleInfo(
                name="TableStyleMedium9",
                showFirstColumn=False,
                showLastColumn=False,
                showRowStripes=True,
                showColumnStripes=False
            )
            table.tableStyleInfo = style
            worksheet.add_table(table)
