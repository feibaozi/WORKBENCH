import os
import pandas as pd
from datetime import datetime
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

from .base_strategy import ProcessingStrategy


class DailyStrategy(ProcessingStrategy):
    def __init__(self, exclude_keywords=None):
        self._exclude_keywords = exclude_keywords or ["基金", "收益凭证"]

    def get_mode_name(self) -> str:
        return "日度打款处理"

    def get_business_category_filter(self) -> dict:
        return {"现金管理": True, "固定收益": True, "证券产品": "keyword"}

    def should_exclude_cash_management(self) -> bool:
        return False

    def get_custom_filters(self) -> list:
        return self._exclude_keywords

    def get_keyword_sheets(self) -> list:
        return []

    def get_output_folders(self) -> list:
        return ["筛选结果", "分类汇总", "委托金额≥1000万"]

    def write_output(self, writer, df_base, df_filtered, mapping, keywords, output_dir):
        from ..common import apply_keyword_filter, apply_exclude_keywords

        business_cat_col = mapping.business_category_col
        product_code_col = mapping.product_code_col
        product_col = mapping.product_col
        amount_col = mapping.amount_col
        product_fullname_col = mapping.product_fullname_col

        if df_filtered.empty:
            empty_df = pd.DataFrame([["无数据"]], columns=["提示"])
            empty_df.to_excel(writer, sheet_name='筛选结果', index=False, header=False)
            return

        cash_management = df_filtered[df_filtered[business_cat_col] == '现金管理']
        fixed_income = df_filtered[df_filtered[business_cat_col] == '固定收益']
        securities = df_filtered[df_filtered[business_cat_col] == '证券产品']

        securities_filtered = apply_keyword_filter(securities, keywords, mapping)

        if product_fullname_col and self._exclude_keywords:
            cash_management = apply_exclude_keywords(cash_management, self._exclude_keywords, mapping)
            fixed_income = apply_exclude_keywords(fixed_income, self._exclude_keywords, mapping)

        df_processed = pd.concat([cash_management, fixed_income, securities_filtered], ignore_index=True)

        df_processed['金额'] = df_processed[amount_col].apply(
            lambda x: f"{int(x/10000):,}万"
            if len(str(int(x/10000))) > 3
            else f"{x/10000}万"
        )

        def calculate_dadan(row):
            branch_name = str(row.get('主投顾关系人员营业部名称', '')).strip()
            branch_str = str(row.get('主投顾关系人员营业部', '')).strip()
            N = len(branch_str)

            if N >= 5:
                processed_branch = branch_name
            elif N == 1:
                processed_branch = branch_name[3:] if len(branch_name) > 3 else branch_name
            elif 1 < N < 5:
                processed_branch = branch_name[N:] if len(branch_name) > N else branch_name
            else:
                processed_branch = branch_name

            advisor_type = str(row.get('主投顾关系人员类型', '')).strip()
            type_part = advisor_type[-3:] if len(advisor_type) >= 3 else advisor_type
            advisor_name = str(row.get('主投顾关系人员名称', '')).strip()
            customer_name = str(row.get('客户全称', '')).strip()
            danjin = str(row.get('金额', '')).strip()

            return f"{processed_branch}{type_part}{advisor_name}-{customer_name}-{danjin}"

        df_processed['大单@1'] = df_processed.apply(calculate_dadan, axis=1)

        if df_processed.empty:
            empty_df = pd.DataFrame([["无数据"]], columns=["提示"])
            empty_df.to_excel(writer, sheet_name='筛选结果', index=False, header=False)
        else:
            df_processed.to_excel(writer, sheet_name='筛选结果', index=False)
            self._write_formulas(writer, df_processed)

            if amount_col and product_code_col:
                summary_df = df_processed.groupby(product_code_col, as_index=False)[amount_col].sum()
                summary_df.columns = ['产品代码', '委托金额(元)']

                if product_col:
                    product_mapping = {}
                    for code, name in zip(df_processed[product_code_col], df_processed[product_col]):
                        if pd.notna(code) and code not in product_mapping:
                            product_mapping[code] = name if pd.notna(name) else "未知产品"
                    summary_df['产品名称'] = summary_df['产品代码'].map(
                        lambda x: product_mapping.get(x, "未知产品")
                    )
                    summary_df = summary_df[['产品代码', '产品名称', '委托金额(元)']]

                summary_df['委托金额(万)'] = summary_df['委托金额(元)'] / 10000
                summary_df.to_excel(writer, sheet_name='分类汇总', index=False)

        if amount_col:
            large_amount_df = df_processed[df_processed[amount_col] >= 10000000].copy()

            if not large_amount_df.empty:
                required_columns = [
                    '委托日期', '分支机构名称', '营业部名称', '客户全称', '交易行为',
                    '产品代码', '产品名称', '产品全称', '委托金额', '业务报表分类',
                    '主投顾关系人员营业部', '主投顾关系人员营业部名称',
                    '主投顾关系人员名称', '主投顾关系人员类型',
                    '金额', '大单@1'
                ]
                available_columns = [col for col in required_columns if col in large_amount_df.columns]
                large_amount_df = large_amount_df[available_columns]

                large_amount_df.to_excel(writer, sheet_name='委托金额≥1000万', index=False)
                self._write_large_amount_formulas(writer, large_amount_df)

    def _write_formulas(self, writer, df):
        worksheet = writer.sheets['筛选结果']
        worksheet.cell(row=1, column=54, value='金额')
        worksheet.cell(row=1, column=55, value='大单@1')

        start_row = 2
        end_row = start_row + len(df) - 1

        for row in range(start_row, end_row + 1):
            cell_bb = worksheet.cell(row=row, column=54)
            cell_bb.value = (
                f'=IF(LEN(TEXT(INT(U{row}/10000),"0"))>3, '
                f'TEXT(INT(U{row}/10000),"#,###")&"万", U{row}/10000&"万")'
            )

            cell_bc = worksheet.cell(row=row, column=55)
            cell_bc.value = (
                f'=IF(LEN(AE{row})>=5, AF{row}, '
                f'MID(AF{row}, IF(LEN(AE{row})=1, 4, LEN(AE{row})+1), '
                f'IF(LEN(AE{row})=1, LEN(AF{row})-3, LEN(AF{row})-LEN(AE{row}))))'
                f'&RIGHT(AI{row},3)&AH{row}&"-"&K{row}&"-"&BB{row}'
            )

    def _write_large_amount_formulas(self, writer, df):
        worksheet = writer.sheets['委托金额≥1000万']
        current_cols = len(df.columns)
        start_row = 2
        end_row = start_row + len(df) - 1

        new_columns = [
            '客户姓名', '投顾姓名', '事业部', '区管', '营业部',
            '认购金额（万元）↓', '###', '产品名称*', '客户姓名*', '投顾姓名*',
            '事业部*', '区管*', '营业部*', '期限（天）', '客户收益率',
            '年化激励', '认购金额（万元）↓*'
        ]

        for i, col_name in enumerate(new_columns):
            col_index = current_cols + i + 1
            worksheet.cell(row=1, column=col_index, value=col_name)

        columns_list = list(df.columns)

        def col_letter(name):
            if name in columns_list:
                return get_column_letter(columns_list.index(name) + 1)
            return None

        for row in range(start_row, end_row + 1):
            if '客户全称' in columns_list:
                letter = get_column_letter(columns_list.index('客户全称') + 1)
                worksheet.cell(row=row, column=current_cols + 1).value = f'={letter}{row}'

            if '主投顾关系人员名称' in columns_list:
                letter = get_column_letter(columns_list.index('主投顾关系人员名称') + 1)
                worksheet.cell(row=row, column=current_cols + 2).value = f'={letter}{row}'

            if '主投顾关系人员类型' in columns_list:
                letter = get_column_letter(columns_list.index('主投顾关系人员类型') + 1)
                worksheet.cell(row=row, column=current_cols + 3).value = f'=RIGHT({letter}{row}, 3)'

            if '分支机构名称' in columns_list:
                letter = get_column_letter(columns_list.index('分支机构名称') + 1)
                worksheet.cell(row=row, column=current_cols + 4).value = f'=LEFT({letter}{row}, 2)'

            if '主投顾关系人员营业部' in columns_list and '主投顾关系人员营业部名称' in columns_list:
                dept_letter = get_column_letter(columns_list.index('主投顾关系人员营业部') + 1)
                name_letter = get_column_letter(columns_list.index('主投顾关系人员营业部名称') + 1)
                worksheet.cell(row=row, column=current_cols + 5).value = (
                    f'=IF(LEN({dept_letter}{row})>=5, {name_letter}{row}, '
                    f'MID({name_letter}{row}, IF(LEN({dept_letter}{row})=1, 4, '
                    f'LEN({dept_letter}{row})+1), LEN({name_letter}{row})))'
                )

            if '委托金额' in columns_list:
                letter = get_column_letter(columns_list.index('委托金额') + 1)
                worksheet.cell(row=row, column=current_cols + 6).value = f'={letter}{row}/10000'

            worksheet.cell(row=row, column=current_cols + 7).value = "/"

            if '产品名称' in columns_list:
                letter = get_column_letter(columns_list.index('产品名称') + 1)
                worksheet.cell(row=row, column=current_cols + 8).value = f'={letter}{row}'

            if '客户全称' in columns_list:
                letter = get_column_letter(columns_list.index('客户全称') + 1)
                worksheet.cell(row=row, column=current_cols + 9).value = f'={letter}{row}'

            if '主投顾关系人员名称' in columns_list:
                letter = get_column_letter(columns_list.index('主投顾关系人员名称') + 1)
                worksheet.cell(row=row, column=current_cols + 10).value = f'={letter}{row}'

            if '主投顾关系人员类型' in columns_list:
                letter = get_column_letter(columns_list.index('主投顾关系人员类型') + 1)
                worksheet.cell(row=row, column=current_cols + 11).value = f'=RIGHT({letter}{row}, 3)'

            if '分支机构名称' in columns_list:
                letter = get_column_letter(columns_list.index('分支机构名称') + 1)
                worksheet.cell(row=row, column=current_cols + 12).value = f'=LEFT({letter}{row}, 2)'

            if '主投顾关系人员营业部' in columns_list and '主投顾关系人员营业部名称' in columns_list:
                dept_letter = get_column_letter(columns_list.index('主投顾关系人员营业部') + 1)
                name_letter = get_column_letter(columns_list.index('主投顾关系人员营业部名称') + 1)
                worksheet.cell(row=row, column=current_cols + 13).value = (
                    f'=IF(LEN({dept_letter}{row})>=5, {name_letter}{row}, '
                    f'MID({name_letter}{row}, IF(LEN({dept_letter}{row})=1, 4, '
                    f'LEN({dept_letter}{row})+1), LEN({name_letter}{row})))'
                )

            if '委托金额' in columns_list:
                letter = get_column_letter(columns_list.index('委托金额') + 1)
                worksheet.cell(row=row, column=current_cols + 17).value = f'={letter}{row}/10000'

        light_yellow_fill = PatternFill(start_color='FFFFCC', end_color='FFFFCC', fill_type='solid')
        gray_fill = PatternFill(start_color='E0E0E0', end_color='E0E0E0', fill_type='solid')
        light_green_fill = PatternFill(start_color='CCFFCC', end_color='CCFFCC', fill_type='solid')

        hashes_col_index = current_cols + 7

        for col in range(current_cols + 1, hashes_col_index):
            for r in range(1, end_row + 1):
                worksheet.cell(row=r, column=col).fill = light_yellow_fill

        for r in range(1, end_row + 1):
            worksheet.cell(row=r, column=hashes_col_index).fill = gray_fill

        for col in range(hashes_col_index + 1, current_cols + len(new_columns) + 1):
            for r in range(1, end_row + 1):
                worksheet.cell(row=r, column=col).fill = light_green_fill
