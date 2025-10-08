#!/usr/bin/env python3
"""
动态展示网页 - MVP版本
Flask后端应用
"""

import sys
import os
import pandas as pd
import traceback
from pathlib import Path
from flask import Flask, render_template, jsonify, request

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

print(f"项目根目录: {project_root}")
print(f"Python路径: {sys.path}")

try:
    from guru.core.guru_reader import load_ins_data
    print("✅ 成功导入 load_ins_data")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    print(f"当前工作目录: {os.getcwd()}")
    raise

app = Flask(__name__)

# 默认显示的指标
DEFAULT_INDICATORS = [
    "RevenuePerShare",
    "EBITDAPerShare",
    "DilutedEPS",
    # "ROE",
    "FreeCashFlowPerShare"
]

@app.route('/')
def index():
    """主页面"""
    print("📄 访问主页面")
    return render_template('index.html')

@app.route('/api/data/<ins_code>')
def get_stock_data(ins_code):
    """获取股票数据API"""
    print(f"🔍 API请求: 获取股票 {ins_code} 数据")
    
    try:
        print(f"📊 开始加载数据: {ins_code.upper()}")
        
        # 加载数据
        df = load_ins_data(ins_code.upper(), rename=True)
        print(f"📊 数据加载完成，类型: {type(df)}")
        
        if df is None:
            print(f"❌ 未找到股票 {ins_code} 的数据")
            return jsonify({
                "success": False,
                "error": f"未找到股票 {ins_code} 的数据"
            }), 404
        
        print(f"✅ 数据形状: {df.shape}")
        print(f"✅ 数据索引: {list(df.index)[:5]}...")
        print(f"✅ 数据列: {list(df.columns)[:5]}...")
        
        # 转置数据：年份为行，指标为列
        df_transposed = df.transpose()
        print(f"✅ 转置后形状: {df_transposed.shape}")
        
        # 准备返回数据
        years = list(df_transposed.index)
        indicators_data = {}
        
        for indicator in df_transposed.columns:
            # 处理NaN值，转换为None（JSON中的null）
            values = df_transposed[indicator].tolist()
            cleaned_values = [None if pd.isna(value) else value for value in values]
            indicators_data[indicator] = cleaned_values
        
        # 获取所有指标列表
        all_indicators = list(df_transposed.columns)
        
        print(f"✅ 准备返回数据: {len(years)}年, {len(all_indicators)}个指标")
        
        return jsonify({
            "success": True,
            "data": {
                "years": years,
                "indicators": indicators_data,
                "all_indicators": all_indicators,
                "default_indicators": DEFAULT_INDICATORS
            }
        })
        
    except Exception as e:
        print(f"❌ 数据加载异常: {str(e)}")
        print(f"❌ 异常详情: {traceback.format_exc()}")
        return jsonify({
            "success": False,
            "error": f"数据加载失败: {str(e)}",
            "traceback": traceback.format_exc()
        }), 500

@app.route('/api/indicators')
def get_indicators():
    """获取指标列表API"""
    return jsonify({
        "default_indicators": DEFAULT_INDICATORS
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)