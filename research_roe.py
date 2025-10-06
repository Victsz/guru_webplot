#!/usr/bin/env python3
"""
ROE研究脚本
支持多股票代码输入，计算年化ROE和每年的ROE数据
包含异常值检测功能
"""

import sys
import os
import argparse
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from guru.cal.ROE import calculate_annualized_roe
from guru.core.guru_reader import load_ins_data

# 全局常量
ROE_COLUMN_NAME = "ROE"

ROE_COLUMN_NAME = "ROIC"
ROE_COLUMN_NAME = "ROCE"

# 异常值检测参数
OUTLIER_Z_SCORE_THRESHOLD = 2.5 #1.96  # Z-score阈值 对于
OUTLIER_IQR_MULTIPLIER = 1.5     # IQR倍数阈值


def detect_outliers_zscore(data: List[float], threshold: float = OUTLIER_Z_SCORE_THRESHOLD) -> List[bool]:
    """
    使用Z-score方法检测异常值
    
    Args:
        data: 数据列表
        threshold: Z-score阈值，默认2.0
        
    Returns:
        布尔列表，True表示异常值
    """
    if len(data) < 3:
        return [False] * len(data)
    
    mean = np.mean(data)
    std = np.std(data)
    
    if std == 0:
        return [False] * len(data)
    
    z_scores = [(x - mean) / std for x in data]
    return [abs(z) > threshold for z in z_scores]


def detect_outliers_iqr(data: List[float], multiplier: float = OUTLIER_IQR_MULTIPLIER) -> List[bool]:
    """
    使用IQR方法检测异常值
    
    Args:
        data: 数据列表
        multiplier: IQR倍数，默认1.5
        
    Returns:
        布尔列表，True表示异常值
    """
    if len(data) < 3:
        return [False] * len(data)
    
    q1 = np.percentile(data, 25)
    q3 = np.percentile(data, 75)
    iqr = q3 - q1
    
    if iqr == 0:
        return [False] * len(data)
    
    lower_bound = q1 - multiplier * iqr
    upper_bound = q3 + multiplier * iqr
    
    return [(x < lower_bound) or (x > upper_bound) for x in data]


def detect_roe_outliers(roe_data: List[float]) -> Tuple[List[bool], Dict]:
    """
    检测ROE数据中的异常值，使用多种方法综合判断
    
    Args:
        roe_data: ROE数据列表（小数格式）
        
    Returns:
        Tuple[异常值标记列表, 检测结果详情]
    """
    if len(roe_data) < 3:
        return [False] * len(roe_data), {'methods_used': 0, 'outlier_count': 0}
    
    # 使用两种方法检测
    zscore_outliers = detect_outliers_zscore(roe_data)
    iqr_outliers = detect_outliers_iqr(roe_data)
    
    # 综合判断：如果任一方法认为是异常值，则标记为异常值
    combined_outliers = [z or i for z, i in zip(zscore_outliers, iqr_outliers)]
    
    # 计算异常值百分比
    outlier_percentage = sum(combined_outliers) / len(roe_data) * 100
    
    detection_details = {
        'methods_used': 2,
        'zscore_outliers': zscore_outliers,
        'iqr_outliers': iqr_outliers,
        'combined_outliers': combined_outliers,
        'outlier_count': sum(combined_outliers),
        'outlier_percentage': outlier_percentage,
        'data_length': len(roe_data)
    }
    
    return combined_outliers, detection_details



def load_stock_data(ins_code: str) -> Optional[pd.DataFrame]:
    """
    加载指定股票代码的数据
    
    Args:
        ins_code: 股票代码
        
    Returns:
        DataFrame 或 None（如果加载失败）
    """
    try:
        # 使用新的load_ins_data函数加载数据，优先从pickle文件加载
        df = load_ins_data(ins_code, force=False, rename=True)
        return df
        
    except FileNotFoundError as e:
        print(f"错误: {e}")
        return None
    except Exception as e:
        print(f"错误: 加载股票 {ins_code} 数据失败 - {e}")
        return None


def extract_roe_data(df: pd.DataFrame) -> Optional[List[float]]:
    """
    从数据框中提取ROE数据并转换为小数格式
    
    Args:
        df: 股票数据框（包含"股本回报率 ROE ％"行）
        
    Returns:
        ROE数据列表（小数格式，从最近年份到最早年份）或 None
    """
    try:
        # 查找ROE行
        roe_rows = [idx for idx in df.index if ROE_COLUMN_NAME in str(idx)]
        
        if not roe_rows:
            print(f"错误: 未找到ROE数据\n{ df.index}")
            return None
            
        roe_row = roe_rows[0]  # 使用第一个匹配的ROE行
        roe_data = df.loc[roe_row]
        
        # 过滤掉NaN值
        roe_data_clean = roe_data.dropna()
        
        if roe_data_clean.empty:
            print("错误: ROE数据为空")
            return None
            
        # 转换为浮点数列表，从最近年份到最早年份
        roe_values = roe_data_clean.astype(float).tolist()
        
        # 将百分比格式的ROE数据转换为小数格式（21.54 -> 0.2154）
        # 原始数据中的21.54表示21.54%，需要转换为0.2154用于计算
        roe_values = [value / 100.0 for value in roe_values]
        
        # 反转列表，使最近年份在前
        roe_values.reverse()
        
        return roe_values
        
    except Exception as e:
        print(f"错误: 提取ROE数据失败 - {e}")
        return None


def get_roe_years(df: pd.DataFrame) -> Optional[List[str]]:
    """
    获取ROE数据对应的年份
    
    Args:
        df: 股票数据框
        
    Returns:
        年份列表（从最近年份到最早年份）或 None
    """
    try:
        roe_rows = [idx for idx in df.index if ROE_COLUMN_NAME in str(idx)]
        
        if not roe_rows:
            return None
            
        roe_row = roe_rows[0]
        roe_data = df.loc[roe_row].dropna()
        
        # 获取年份并反转，使最近年份在前
        years = roe_data.index.tolist()
        years.reverse()
        
        return years
        
    except Exception as e:
        print(f"错误: 获取年份失败 - {e}")
        return None


def analyze_stock_roe(ins_code: str, n_years: Optional[int] = None, verbose: bool = False) -> Dict:
    """
    分析单个股票的ROE数据，包含异常值检测
    
    Args:
        ins_code: 股票代码
        n_years: 计算年化的年数
        verbose: 是否显示详细信息
        
    Returns:
        包含分析结果的字典
    """
    result = {
        'code': ins_code,
        'success': False,
        'annualized_roe': None,
        'roe_data': None,
        'years': None,
        'n_years_used': None,
        'outliers': None,
        'outlier_details': None,
        'error': None
    }
    
    # 加载数据
    df = load_stock_data(ins_code)
    if df is None:
        result['error'] = f"无法加载股票 {ins_code} 数据"
        return result
    
    # 提取ROE数据
    roe_values = extract_roe_data(df)
    if roe_values is None:
        result['error'] = f"无法提取股票 {ins_code} 的ROE数据"
        return result
    
    # 获取年份
    years = get_roe_years(df)
    
    # 确定使用的年数
    n_years_used = n_years if n_years else len(roe_values)
    
    # 基于所有可用年数计算异常点
    outliers_full, outlier_details = detect_roe_outliers(roe_values)
    
    # 统计使用年数范围内的异常点数量
    outliers_in_used_period = outliers_full[:n_years_used]
    outlier_count_in_used = sum(outliers_in_used_period)
    outlier_percentage_in_used = outlier_count_in_used / n_years_used * 100 if n_years_used > 0 else 0
    
    # 更新异常值详情
    outlier_details['outlier_count_total'] = outlier_details['outlier_count']  # 总异常点数量
    outlier_details['outlier_count_in_used'] = outlier_count_in_used  # 使用年数内的异常点数量
    outlier_details['outlier_percentage_in_used'] = outlier_percentage_in_used
    outlier_details['data_length_total'] = len(roe_values)
    outlier_details['data_length_used'] = n_years_used
    
    if verbose:
        print(f"\n股票 {ins_code} 分析:")
        print(f"  可用ROE数据年份: {len(roe_values)}")
        print(f"  使用ROE数据年份: {n_years_used}")
        print(f"  ROE数据: {roe_values[:n_years_used]}")
        if years:
            print(f"  对应年份: {years[:n_years_used]}")
        print(f"  异常值检测: 总共发现 {outlier_details['outlier_count_total']} 个异常值")
        print(f"              使用年数内发现 {outlier_details['outlier_count_in_used']} 个异常值 ({outlier_details['outlier_percentage_in_used']:.1f}%)")
    
    # 计算年化ROE
    try:
        annualized_roe = calculate_annualized_roe(roe_values, n_years)
        
        result.update({
            'success': True,
            'annualized_roe': annualized_roe,
            'roe_data': roe_values,
            'years': years,
            'n_years_used': n_years_used,
            'outliers': outliers_full,
            'outlier_details': outlier_details
        })
        
        if verbose:
            print(f"  年化ROE ({n_years_used}年): {annualized_roe:.4f} ({annualized_roe*100:.2f}%)")
            
    except Exception as e:
        result['error'] = f"计算年化ROE失败 - {e}"
    
    return result


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='ROE研究脚本')
    parser.add_argument('--code', nargs='+', required=True,
                       help='股票代码列表（支持多个）')
    parser.add_argument('--years', type=int,
                       help='计算年化ROE的年数（可选）')
    parser.add_argument('--verbose', action='store_true',
                       help='显示详细处理信息')
    
    args = parser.parse_args()
    
    print("ROE研究脚本")
    print("=" * 50)
    
    results = []
    
    for code in args.code:
        result = analyze_stock_roe(code, args.years, args.verbose)
        results.append(result)
    
    # 输出汇总结果
    print("\n=== 汇总结果 ===")
    
    # 创建结果DataFrame
    output_data = []
    for result in results:
        if result['success']:
            row = {
                '股票代码': result['code'],
                '年化ROE': f"{result['annualized_roe']:.4f}",
                '年化ROE(%)': f"{result['annualized_roe']*100:.2f}%",
                '使用年数': result['n_years_used'],
                '可用数据年数': len(result['roe_data']),
                '异常值数量': result['outlier_details']['outlier_count_in_used']
            }
            output_data.append(row)
        else:
            print(f"股票 {result['code']} 分析失败: {result['error']}")
    
    if output_data:
        df_output = pd.DataFrame(output_data)
        # 按照年化ROE降序排列
        df_output = df_output.sort_values('年化ROE', ascending=False)
        print(f"\n年化{ROE_COLUMN_NAME=}结果:")
        print(df_output.to_string(index=False))
        
        # 显示每年的ROE数据
        if args.verbose:
            print("\n=== 详细ROE数据 ===")
            for result in results:
                if result['success']:
                    print(f"\n股票 {result['code']}:")
                    if result['years']:
                        for year, roe, is_outlier in zip(result['years'], result['roe_data'], result['outliers']):
                            # 将小数转换回百分比显示
                            roe_percent = roe * 100
                            outlier_marker = " [异常值]" if is_outlier else ""
                            print(f"  {year}: {roe_percent:.2f}%{outlier_marker}")
                    else:
                        for i, (roe, is_outlier) in enumerate(zip(result['roe_data'], result['outliers'])):
                            roe_percent = roe * 100
                            outlier_marker = " [异常值]" if is_outlier else ""
                            print(f"  第{i+1}年: {roe_percent:.2f}%{outlier_marker}")
    
    print(f"\n分析完成，共处理 {len(results)} 只股票")


if __name__ == "__main__":
    main()

#  cd /home/victor/workspace/GuruData && python research_roe.py --code 00700 PDD LKNCY 09992 301004 603605 HESAY LVMUY MSFT 01211 02359 002432 03690  --years 5