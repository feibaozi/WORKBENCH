import pandas as pd


class ColumnMapping:
    def __init__(self):
        self.asset_col = None
        self.advisor_col = None
        self.product_col = None
        self.product_code_col = None
        self.product_fullname_col = None
        self.business_category_col = None
        self.transaction_col = None
        self.channel_col = None
        self.amount_col = None
        self.share_col = None

    def __repr__(self):
        return f"ColumnMapping(product={self.product_col}, code={self.product_code_col}, advisor={self.advisor_col})"


def identify_columns(df: pd.DataFrame) -> ColumnMapping:
    mapping = ColumnMapping()
    for col in df.columns:
        col_str = str(col)
        if '产品资产标识' in col_str:
            mapping.asset_col = col
        elif '主投顾关系人员名称' in col_str:
            mapping.advisor_col = col
        elif '产品全称' in col_str and mapping.product_fullname_col is None:
            mapping.product_fullname_col = col
        elif '产品名称' in col_str and mapping.product_col is None:
            mapping.product_col = col
        elif '产品代码' in col_str:
            mapping.product_code_col = col
        elif '业务报表分类' in col_str:
            mapping.business_category_col = col
        elif '交易行为' in col_str:
            mapping.transaction_col = col
        elif '引流渠道名称' in col_str:
            mapping.channel_col = col
        elif '委托份额' in col_str:
            mapping.share_col = col
        elif '委托金额' in col_str and mapping.amount_col is None:
            mapping.amount_col = col
    return mapping


def apply_base_filters(df: pd.DataFrame, mapping: ColumnMapping) -> pd.DataFrame:
    result = df.copy()
    if mapping.advisor_col:
        result = result[~(result[mapping.advisor_col] == 'T1产品公共账户')]
        result = result[~result[mapping.advisor_col].astype(str).str.contains('代销', na=True)]
    return result


def convert_share_to_amount(df: pd.DataFrame, mapping: ColumnMapping):
    if mapping.share_col and mapping.amount_col:
        df_mut = df.copy()
        df_mut.rename(columns={mapping.share_col: '委托金额（万）'}, inplace=True)
        df_mut['委托金额（万）'] = df[mapping.amount_col] / 10000
        return df_mut
    return df


def apply_keyword_filter(df: pd.DataFrame, keywords: list, mapping: ColumnMapping) -> pd.DataFrame:
    if not keywords or len(df) == 0:
        return pd.DataFrame()
    if mapping.product_code_col:
        col = mapping.product_code_col
    elif mapping.product_col:
        col = mapping.product_col
    else:
        return pd.DataFrame()
    keyword_pattern = '|'.join(keywords)
    return df[df[col].astype(str).str.contains(keyword_pattern, na=False)]


def apply_exclude_keywords(df: pd.DataFrame, exclude_keywords: list, mapping: ColumnMapping) -> pd.DataFrame:
    if not exclude_keywords or not mapping.product_fullname_col:
        return df
    col = mapping.product_fullname_col
    if col not in df.columns:
        return df
    result = df.copy()
    
    def ends_with_keyword(name, keyword):
        name_str = str(name).strip()
        if len(name_str) < len(keyword):
            return False
        return name_str[-len(keyword):] == keyword
    
    for kw in exclude_keywords:
        if col not in result.columns:
            break
        if kw == "基金":
            result = result[~result[col].apply(lambda x: ends_with_keyword(x, kw))]
        else:
            result = result[~result[col].astype(str).str.contains(kw, na=False)]
    return result


def read_sales_data(file_path: str) -> pd.DataFrame:
    return pd.read_excel(file_path, skiprows=17)
