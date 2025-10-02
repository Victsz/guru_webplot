#!/usr/bin/env python3
"""
ROE研究脚本
支持多股票代码输入，计算年化ROE和每年的ROE数据
"""

import sys
import os
import argparse
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional

from guru.cal.ROE import calculate_annualized_roe
from guru.core.guru_reader import load_ins_data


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
        df = load_ins_data(ins_code, force=False)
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
        roe_rows = [idx for idx in df.index if '股本回报率 ROE ％' in str(idx)]
        
        if not roe_rows:
            print("错误: 未找到ROE数据")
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
        roe_rows = [idx for idx in df.index if '股本回报率 ROE ％' in str(idx)]
        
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
    分析单个股票的ROE数据
    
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
    
    if verbose:
        print(f"\n股票 {ins_code} 分析:")
        print(f"  可用ROE数据年份: {len(roe_values)}")
        print(f"  ROE数据: {roe_values}")
        if years:
            print(f"  对应年份: {years}")
    
    # 计算年化ROE
    try:
        annualized_roe = calculate_annualized_roe(roe_values, n_years)
        n_years_used = n_years if n_years else len(roe_values)
        
        result.update({
            'success': True,
            'annualized_roe': annualized_roe,
            'roe_data': roe_values,
            'years': years,
            'n_years_used': n_years_used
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
                '可用数据年数': len(result['roe_data'])
            }
            output_data.append(row)
        else:
            print(f"股票 {result['code']} 分析失败: {result['error']}")
    
    if output_data:
        df_output = pd.DataFrame(output_data)
        print("\n年化ROE结果:")
        print(df_output.to_string(index=False))
        
        # 显示每年的ROE数据
        if args.verbose:
            print("\n=== 详细ROE数据 ===")
            for result in results:
                if result['success']:
                    print(f"\n股票 {result['code']}:")
                    if result['years']:
                        for year, roe in zip(result['years'], result['roe_data']):
                            # 将小数转换回百分比显示
                            roe_percent = roe * 100
                            print(f"  {year}: {roe_percent:.2f}%")
                    else:
                        for i, roe in enumerate(result['roe_data']):
                            roe_percent = roe * 100
                            print(f"  第{i+1}年: {roe_percent:.2f}%")
    
    print(f"\n分析完成，共处理 {len(results)} 只股票")


if __name__ == "__main__":
    main()

#  cd /home/victor/workspace/GuruData && python research_roe.py --code 00700 PDD LKNCY 09992 301004 603605 HESAY LVMUY MSFT 01211 02359 002432 03690  --years 5