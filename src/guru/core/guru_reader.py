# %%
import re
import pandas as pd
from scipy.constants import year 
from vfin.common.DataframeUtil import handle_duplicate_indices
from vfin.common.LogUtil import log_method
from pathlib import Path
from guru.core.item_names import item_details,item_renames
from typing import Tuple, Optional
# %%
guru_data_root = Path(__file__).parent/"guru_data"
guru_data_root = Path("vfin/data/guru_data").absolute()
guru_data_root = Path("/home/victor/workspace/VFinTools/vfin/data/guru_data")
guru_data_root = Path("/home/victor/workspace/GuruData/guru_data")
assert guru_data_root.exists(), f"{guru_data_root} does not exist"

# 多组 guru_data_root 模式配置
FOLDER_PATTERNS = [
    # (Path("/home/victor/workspace/GuruData/guru_data"), "*{ins_code}*.xlsx"),
    (Path("/mnt/c/Users/Victor/OneDrive/Apps/AgentDocsSpace/guru_rpt/"),"*{ins_code}*_rpt.xls*")
    # 可以添加更多模式元组，如：
    # (Path("/backup/guru_data"), "*{ins_code}*.xlsx"),
    # (Path("/mnt/archive/guru_data"), "{ins_code}_*.xlsx"),
]




def process_original(thirty_years_rpt:Path):
    # thirty_years_rpt = Path(r"C:\Users\Victor\Documents\workspace\ChoiceTest\StockAnalysis\resources\瑞幸咖啡\瑞幸咖啡 30年财报.xlsx")
    import pandas as pd
    all_data = pd.read_excel(thirty_years_rpt, sheet_name=None)['sheet']
    
    all_data.rename(columns={"年度":"item"}, inplace=True)
    
    # locate "季度" and split the data
    quarter_idx = all_data[all_data["item"] == "季度"].index[0]
    quarter_data = all_data.iloc[quarter_idx+1:].copy()
    year_data = all_data.iloc[:quarter_idx].copy()    
     

    # yq_df = year_data
    def extract_subdf(yq_df):
        yq_df.iloc[0,0] = "item"    
        import datetime as dt
        try:
            _ = dt.datetime.strptime(yq_df.iloc[0,1], "%Y-%m")
        except ValueError:
            raise ValueError("Possible wrong split")
        yq_df.columns = yq_df.iloc[0]
        yq_df.reset_index(drop=True, inplace=True)
        yq_df.drop(0, inplace=True)
        # drop columns with all NaN
        yq_df = yq_df.dropna(axis=1, how="all")
        yq_df = yq_df[~yq_df["item"].isna()]       
        
        # set the data type of the columns
        def safe_to_numeric(series):
            try:
                return pd.to_numeric(series)
            except (ValueError, TypeError):
                series_name = str(series.name)
                
                # 定义应该静默忽略的列名模式
                IGNORE_PATTERNS = [
                    r'^year$',                    # 精确匹配 "year"
                    r'RestatementDate',           # 重述日期
                    r'报告日期',                   # 报告日期（中文）
                    r'EarningsReleaseDate',       # 收益发布日期
                    r'^\d{4}-\d{2}$',             # 日期格式：2023-12
                    r'^\d{4}-\d{2}-\d{2}$',       # 日期格式：2023-12-31
                ]
                
                # 检查是否为预期中的转换错误
                is_expected = any(re.search(pattern, series_name) for pattern in IGNORE_PATTERNS)
                if not is_expected:
                    print("Error converting to numeric:", series.name)
                return series
        yq_df.iloc[:,1:] = yq_df.iloc[:,1:].apply(safe_to_numeric)
        
        cols = yq_df.columns[1:]
        splitter = yq_df[cols].apply(lambda x: all(x.isna()), axis=1).values
        # translate the keys to English
        keys_rename = { # 这些是关键分段
            '每股指标' : 'PerShare',
            '财务比率': "FinancialRatio",
            '合并利润表': "IncomeStatement",
            '合并资产负债表': "BalanceSheet",
            '合并现金流量表': "CashFlow",
            '估值比率':'ValuationRatio',
            '估值和质量':'ValuationQuality',
            '收益发布日期' : 'EarningsReleaseDate',
        }
        diff_item = set(yq_df[splitter]["item"]) - set(keys_rename.keys())
        if diff_item != set():
            # to_drop = yq_df[yq_df["item"].isin(diff_item)]
            # set splitter to False for diff_item
            print(f"Unexpected item names: {diff_item} not in {set(keys_rename.keys())} which means it is all NaN assuming it is not a splitter")
            splitter = yq_df["item"].isin(keys_rename.keys()).values 
            # breakpoint()

        
       # assert set(yq_df[splitter]["item"]) - set(keys_rename.keys()) == set(), f"{set(yq_df[splitter]['item']) - set(keys_rename.keys())}\n{set(yq_df[splitter]['item']) }"
        
        # split yq_df into multiple dataframes based on the splitter
        sub_dfs = []    
        sub_names = []
        start = 0
        for i in range(len(splitter)):
            if splitter[i]:
                subname = yq_df.iloc[i,0]
                sub_names.append( subname)
                sub = yq_df.iloc[start:i]
                if len(sub) > 0:
                    sub_dfs.append(sub.transpose())                
                start = i+1
        sub_dfs.append(yq_df.iloc[start:].transpose())
        
        
        assert len(sub_dfs) == len(sub_names),f"{len(sub_dfs)} != {len(sub_names)}\n{sub_names}"
        sub_dfs = {keys_rename[n] :d for n,d in zip(sub_names, sub_dfs)}
        sub_dfs["all"] = yq_df[~splitter].transpose()
        # yq_df.info()
        for k in sub_dfs.keys():
            v:pd.DataFrame = sub_dfs[k].copy()
            # use the first row as the column names
            v.columns = v.iloc[0]
            # drop the first row
            
            v = v.iloc[1:]            
            # set column names
            v.columns.name = None
            v.index.rename("year", inplace=True)
            v.reset_index(inplace=True,drop=False)
            v.rename(columns=item_renames, inplace=True)
            # set types            
            sub_dfs[k] = v.apply(safe_to_numeric)
        return sub_dfs
    year_dfs:dict[str,pd.DataFrame] = extract_subdf(year_data)    
    print("keys in year_dfs:", year_dfs.keys())
    quarter_dfs:dict[str,pd.DataFrame] = extract_subdf(quarter_data)
    print("keys in quarter_dfs:", quarter_dfs.keys())
    return year_dfs, quarter_dfs

# %%
#thirty_years_rpt = Path("/home/victor/workspace/GuruData/guru_data/603295_until_2025Mar.xlsx")
def get_latest_pickle(ins_code:str,key = "all_years_until_*.pickle")->Tuple[bool,Path]:
    out_folder = guru_data_root/ins_code
    if not out_folder.exists():
        return False,f"No folder found for {ins_code}"
    res = sorted(out_folder.glob(key))
    if len(res) > 0:
        return True,res[-1]
    return False,f"No pickle found for {ins_code}"
    
    
def convert_xls_to_df(thirty_years_rpt:Path, ins_code:str) -> Tuple[pd.DataFrame,Path]:
    assert thirty_years_rpt.exists(), f"{thirty_years_rpt} does not exist"
    year_dfs, quarter_dfs = process_original(thirty_years_rpt)
    
    # 处理季度数据
    q_a_df = quarter_dfs["all"].copy()
    q_a_df.rename(columns={"year":"year_month"}, inplace=True)
    
    # 计算季度报告之间的距离（天数）
    def calculate_report_distance(year_month_series):
        from datetime import datetime
        dates = []
        for ym in year_month_series:
            try:
                date_obj = datetime.strptime(ym, "%Y-%m")
                dates.append(date_obj)
            except ValueError:
                dates.append(None)
        
        distances = [None]  # 第一个报告没有前一个报告
        for i in range(1, len(dates)):
            if dates[i] and dates[i-1]:
                distance = (dates[i] - dates[i-1]).days
                distances.append(distance)
            else:
                distances.append(None)
        return distances
    
    q_a_df["rpt_distance"] = calculate_report_distance(q_a_df["year_month"])
    max_quarter = q_a_df["year_month"].max().replace("-","")
    # 处理年度数据
    y_a_df =  year_dfs["all"].copy()
    max_year =  max(y_a_df["year"]).replace("-","")
    min_year =  min(y_a_df["year"]).replace("-","")
    
    # 转换年度数据格式
    y_a_df = y_a_df.transpose()
    y_a_df = handle_duplicate_indices(y_a_df)
    # 1st row as header
    y_a_df.columns = y_a_df.iloc[0]
    # drop the first row
    y_a_df = y_a_df.iloc[1:]
    
    # 创建输出目录
    out_folder = guru_data_root/ins_code
    out_folder.mkdir(parents=True, exist_ok=True)
    
    # 保存年度数据
    year_name = f"all_years_until_{max_year}.pickle"
    year_out_file = out_folder/year_name
    if year_out_file.exists():
        print(f"Warning: Year file {year_out_file} already exists, overwriting")
    # assert year_out_file.exists() == False, f"File {year_out_file} already exists"
    y_a_df.to_pickle(year_out_file)
    
    # 保存季度数据
    quarter_name = f"all_quarters_until_{max_quarter}.pickle"
    quarter_out_file = out_folder/quarter_name
    if quarter_out_file.exists():
        print(f"Warning: Quarter file {quarter_out_file} already exists, overwriting")
    q_a_df.to_pickle(quarter_out_file)
    q_a_df.to_csv(quarter_out_file.with_suffix(".csv"))
    # 处理历史文件检查（仅对年度数据）
    re,hist_pickle = get_latest_pickle(ins_code)
    if re:
        hist = pd.read_pickle(hist_pickle)
        select_cols = [c for c in hist.columns if c not in y_a_df.columns]
        assert len(select_cols) == 0,f"{select_cols} not in {y_a_df.columns}"
        
    return y_a_df,year_out_file

    
    

def process_guru_xls(ins_code:str):
    ins_code = ins_code.upper()
    res = []
    
    # 遍历所有模式组合，只取第一组匹配
    for folder, pattern in FOLDER_PATTERNS:
        search_pattern = pattern.format(ins_code=ins_code)
        matches = list(folder.glob(search_pattern))
        if matches:
            res.extend(matches)
            break  # 只处理第一组组合
    
    if len(res) == 0:
        raise FileNotFoundError(f"No guru xlsx found for {ins_code} in any configured patterns")
    
    assert len(res) == 1, f"{len(res)} files found for {ins_code}: [{[r.name for r in res]}]"
    xls_file = res[0]
    y_a_df,out_file = convert_xls_to_df(thirty_years_rpt=xls_file,ins_code=ins_code)
    return y_a_df,out_file
   
   
    
    
    
    
def apply_item_renames(df: pd.DataFrame) -> pd.DataFrame:
    """
    应用项目重命名到DataFrame的列
    
    Args:
        df: 要重命名的DataFrame
        
    Returns:
        重命名后的DataFrame
    """
    # 创建重命名映射，只包含df中存在的列
    rename_map = {col: item_renames[col] for col in df.index if col in item_renames}
    
    return df.rename(index=rename_map)


def load_ins_data(ins_code: str, force: bool = False, rename: bool = True) -> Optional[pd.DataFrame]:
    """
    加载股票数据，支持优先从pickle文件加载
    
    Args:
        ins_code: 股票代码
        force: 是否强制从Excel重新处理数据
        rename: 是否应用项目重命名
        
    Returns:
        DataFrame: 股票数据，如果找不到数据则返回None
        
    Raises:
        FileNotFoundError: 如果找不到数据文件
    """
    ins_code = ins_code.upper()
    result_df = None
    
    # 如果不强制重新处理，优先尝试从pickle文件加载
    if not force:
        success, pickle_path = get_latest_pickle(ins_code)
        if success:
            try:
                result_df = pd.read_pickle(pickle_path)
            except Exception as e:
                print(f"警告: 无法读取pickle文件 {pickle_path}, 尝试重新处理Excel文件 - {e}")
    
    # 如果强制重新处理或pickle文件不可用，从Excel文件处理
    if result_df is None:
        try:
            result_df, out_file = process_guru_xls(ins_code)
        except FileNotFoundError:
            print(f"错误: 找不到股票 {ins_code} 的数据文件")
            return None
    
    # 根据rename参数决定是否重命名
    if rename and result_df is not None:
        result_df = apply_item_renames(result_df)
    
    return result_df
   
   
   
def example_profitability():
    thirty_years_rpt = Path(r"C:\Users\Victor\Documents\workspace\ChoiceTest\StockAnalysis\resources\LVMH\Lvmh Moet Hennessy Louis Vuitton SE 30年财报.xlsx")
    year_dfs, quarter_dfs = process_original(thirty_years_rpt)
    
    y_a_df =  year_dfs["all"].copy()
    re_df = y_a_df[["year","EBIT","Equity","RetainedEarnings"]].copy()
    from vfin.indicator_cal.profitability import calculate_roce,calculate_roice
    
    re_df = y_a_df[["year","EBIT","TotalAssets","TotalCurrentLiabilities","Equity"]].copy()
    period = 5
    re_df["prev_EBIT"] = re_df["EBIT"].shift(period)
    re_df["prev_TotalAssets"] = re_df["TotalAssets"].shift(period)
    re_df["prev_TotalCurrentLiabilities"] = re_df["TotalCurrentLiabilities"].shift(period)
    re_df["prev_Equity"] = re_df["Equity"].shift(period)
    
    
    re_df["ROCE_Cal"] = re_df.apply(lambda x: calculate_roce(
        x["EBIT"], x["TotalAssets"], x["TotalCurrentLiabilities"]), axis=1)
    re_df["ROICE_Cal"] = re_df.apply(lambda x: calculate_roice(
        x["prev_EBIT"], x["prev_TotalAssets"], x["prev_TotalCurrentLiabilities"],
        x["EBIT"], x["TotalAssets"], x["TotalCurrentLiabilities"]), axis=1)
    
    
    re_df["ROIR_Cal"] = re_df.apply(lambda x: calculate_roice(
        x["prev_EBIT"], x["prev_Equity"], 0,
        x["EBIT"], x["Equity"], 0), axis=1)
    import matplotlib.pyplot as plt
    to_plot = re_df[['year', 'ROCE_Cal', 'ROICE_Cal', 'ROIR_Cal']]
    to_plot.set_index("year", inplace=True)
    to_plot.plot()
def extract_ins_code(filename: str) -> Optional[str]:
    """
    从文件名提取机构代码
    
    Args:
        filename: 文件名（支持完整路径或纯文件名）
        
    Returns:
        机构代码字符串，如果无法提取则返回None
    """
    import re
    
    # 提取纯文件名（去除路径）
    # 使用Path处理跨平台路径问题
    filename_only = Path(filename).name
    
    # 定义文件名模式的正则表达式
    patterns = [
        # 港股模式: HKSE_{CODE}_rpt.xls*
        r'^HKSE_(\d+)_rpt\.xls.*$',
        # 沪市模式: SHSE_{CODE}_rpt.xls* (修正：沪市文件也有_rpt后缀)
        r'^SHSE_(\d+)_rpt\.xls.*$',
        # 深市模式: SZSE_{CODE}_rpt.xls*
        r'^SZSE_(\d+)_rpt\.xls.*$',
        # 美股模式: {CODE}_rpt.xls* (排除交易所前缀)
        r'^([A-Z]+)_rpt\.xls.*$',
    ]
    
    # 尝试匹配每种模式
    for pattern in patterns:
        match = re.match(pattern, filename_only, re.IGNORECASE)
        if match:
            code = match.group(1).upper()
            # 检查提取的代码是否是交易所前缀（应该避免这种情况）
            if code in ['HKSE', 'SHSE', 'SZSE']:
                continue
            return code
    
    # 如果没有匹配任何模式，返回None
    return None



# %%
def check_item_mapping_coverage(): 
    ins_code = "PDD"   
    res_df = load_ins_data(ins_code, force=True)
    assert res_df is not None, f"No data found for {ins_code}"
    res_df = apply_item_renames(res_df)
    all_items = list(res_df.index)
    # breakpoint()
    from guru.core.item_names import all_unified_names
    missing = [item for item in all_items if item not in all_unified_names]
    missing_ratio = len(missing) /  len(all_items)
    print(f"Missing ratio: {missing_ratio:.2%} = {len(missing)} / {len(all_items)}")
    folder = Path(".")/"item_names_missing"
    folder.mkdir(exist_ok=True)
    items_file = folder/"item_names_missing.md"
    items_file.write_text("\n".join([f"{k}" for k in  missing]))
    return items_file.absolute()
    """
     python -c "
import sys
sys.path.append('src')
from guru.core.guru_reader import check_item_mapping_coverage
result = check_item_mapping_coverage()
print(f'检查完成，缺失项目已保存到: {result}')
"

    """