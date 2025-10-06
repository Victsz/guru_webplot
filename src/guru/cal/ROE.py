import numpy as np
from typing import List, Optional


def calculate_geometric_mean_roe(roe_list: List[float], n_years: Optional[int] = None) -> float:
    """
    计算过去n年的几何平均净资产收益率
    
    使用公式: (∏(1 + ROE_i))^(1/n) - 1
    其中ROE_i是第i年的净资产收益率
    
    Args:
        roe_list: 每年的ROE值列表，从最近年份到最早年份
        n_years: 计算几何平均的年数，如果为None则使用全部数据
    
    Returns:
        float: 几何平均ROE
    
    Raises:
        ValueError: 如果输入数据无效或n_years超出范围
    """
    if not roe_list:
        raise ValueError("ROE列表不能为空")
    
    # 如果指定了n_years，只取最近n年的数据
    if n_years is not None:
        if n_years <= 0:
            raise ValueError("n_years必须为正整数")
        if n_years > len(roe_list):
            raise ValueError(f"n_years({n_years})不能超过ROE列表长度({len(roe_list)})")
        roe_list = roe_list[:n_years]
    
    n = len(roe_list)
    
    # 计算几何平均：使用(1+ROE)的乘积开n次方再减1
    # 公式: geometric_mean = (∏(1 + ROE_i))^(1/n) - 1
    product = 1.0
    
    for roe in roe_list:
        product *= (1 + roe)
    
    geometric_mean = product ** (1 / n) - 1
    print(f"Debug: {product=:.4f} list={roe_list} n={n} geometric_mean={geometric_mean:.4f}")
    return geometric_mean


def calculate_annualized_roe(roe_list: List[float], n_years: Optional[int] = None) -> float:
    """
    计算年化ROE（几何平均的另一种表示方式）
    
    Args:
        roe_list: 每年的ROE值列表，从最近年份到最早年份
        n_years: 计算年化的年数，如果为None则使用全部数据
    
    Returns:
        float: 年化ROE
    """
    return calculate_geometric_mean_roe(roe_list, n_years)


# 测试函数
def test_geometric_mean_roe():
    """测试几何平均ROE计算"""
    # 测试用例1：正常数据（正ROE）
    roe_data = [0.15, 0.18, 0.12, 0.20, 0.16]
    result = calculate_geometric_mean_roe(roe_data)
    # 手动计算验证: ((1.15 * 1.18 * 1.12 * 1.20 * 1.16) ^ (1/5)) - 1
    product = 1.15 * 1.18 * 1.12 * 1.20 * 1.16
    expected = product ** (1/5) - 1
    assert abs(result - expected) < 1e-10, f"测试失败: {result} != {expected}"
    print(f"测试1通过: 几何平均ROE = {result:.4f} ({result*100:.2f}%)")
    
    # 测试用例2：指定年数
    result_3y = calculate_geometric_mean_roe(roe_data, n_years=3)
    product_3y = 1.15 * 1.18 * 1.12
    expected_3y = product_3y ** (1/3) - 1
    assert abs(result_3y - expected_3y) < 1e-10, f"测试失败: {result_3y} != {expected_3y}"
    print(f"测试2通过: 最近3年几何平均ROE = {result_3y:.4f} ({result_3y*100:.2f}%)")
    
    # 测试用例3：包含负ROE的情况
    roe_data_with_negative = [0.15, -0.05, 0.20, 0.10]
    result_negative = calculate_geometric_mean_roe(roe_data_with_negative)
    product_negative = 1.15 * 0.95 * 1.20 * 1.10  # 注意：-0.05对应0.95
    expected_negative = product_negative ** (1/4) - 1
    assert abs(result_negative - expected_negative) < 1e-10, f"测试失败: {result_negative} != {expected_negative}"
    print(f"测试3通过: 包含负ROE时的几何平均 = {result_negative:.4f} ({result_negative*100:.2f}%)")
    
    # 测试用例4：边界情况
    try:
        calculate_geometric_mean_roe([])
        assert False, "应该抛出异常"
    except ValueError as e:
        print(f"测试4通过: 正确捕获空列表异常 - {e}")
    
    print("所有测试通过！")


if __name__ == "__main__":
    test_geometric_mean_roe()