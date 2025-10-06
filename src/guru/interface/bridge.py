# %%
import pandas as pd
from typing import Tuple, List, Dict, Any
from pathlib import Path
import os
import datetime
from guru.core.guru_reader import load_ins_data
from guru.core.item_names import (
    search_columns_core,
    get_column_references_core,
    get_column_details_core,
    find_similar_columns_core
)
# %%
get_report_desp =        """
    生成并导出指定代码的数据。
    参数:
    - ins_code (str): 股票代码,用于标识要处理的机构.
    - export_path (str): 导出文件的路径,只支持CSV和JSON格式。必须要提供绝对路径.
    - cols (str, 可选): 要导出的列名列表,如果未指定,则导出所有列, 但可能会数据量溢出.

    返回值:
    - Tuple[bool, Dict]: 返回一个元组，第一个元素表示操作是否成功，第二个元素为包含详细信息的字典。
      成功时包含: path, msg, export_info{file_format, file_size, data_shape, exported_columns, missing_columns, export_time}
      失败时包含: msg, error_type, suggestion
      
    示例返回值:
    成功: (True, {
      "path": "/path/to/file.csv",
      "msg": "PDD exported to /path/to/file.csv",
      "export_info": {
        "file_format": "csv",
        "file_size": 14103,
        "data_shape": (9, 229),
        "exported_columns": ["RevenuePerShare", "DilutedEPS", ...],
        "missing_columns": [],
        "export_time": "2025-10-05T14:57:36.221151"
      }
    })
    
    失败: (False, {
      "msg": "Failed to load data for INVALID123",
      "error_type": "data_load_failed",
      "suggestion": "请检查股票代码 INVALID123 是否正确，或稍后重试"
    })
    """
def do_get_report(ins_code:str, export_path:Path,cols:list[str]=None) -> Tuple[bool,Dict]:
    """
    使用 load_ins_data 优化后的实现
    
    优化点:
    1. 使用 load_ins_data 统一数据加载逻辑，支持 pickle 优先和自动重命名
    2. 简化错误处理，利用 load_ins_data 的内置错误处理机制
    3. 减少代码重复，提高可维护性
    """
    export_path = Path(export_path)
    assert export_path.is_absolute(),f"export_path must be absolute path"
    fot = export_path.suffix.upper()
    assert fot in [".CSV",".JSON"],f"export_path must be csv or json"
   
    # 使用 load_ins_data 获取数据，启用自动重命名
    res_df = load_ins_data(ins_code, force=False, rename=True)
    
    # 检查数据加载是否成功
    if res_df is None:
        return False, {
            "msg": f"Failed to load data for {ins_code}",
            "error_type": "data_load_failed",
            "suggestion": f"请检查股票代码 {ins_code} 是否正确，或稍后重试"
        }
    
    # 转置数据：将财务指标作为列，时间作为索引
    res_df = res_df.transpose()
    
    # 处理列选择
    msg = None
    missing_cols = []
    if cols:
        exists_cols = [c for c in cols if c in res_df.columns]
        res_df = res_df[exists_cols]
        if len(exists_cols) != len(cols):
            missing_cols = [c for c in cols if c not in exists_cols]
            msg = f"Missing columns: {missing_cols}"
    
    # 导出数据
    try:
        export_time = datetime.datetime.now().isoformat()
        
        if fot == ".CSV":
            res_df.to_csv(export_path, index=True)
        elif fot == ".JSON":
            res_df.to_json(export_path, orient="index", force_ascii=False, indent=2)
    except Exception as e:
        return False, {
            "msg": f"Failed to export {ins_code} to {export_path}: {e}",
            "error_type": "export_failed",
            "suggestion": f"请检查文件路径权限和磁盘空间，或尝试不同的文件名"
        }
    
    # 收集导出信息
    file_size = export_path.stat().st_size if export_path.exists() else 0
    data_shape = res_df.shape
    
    # 构建返回消息
    base_msg = f"{ins_code} exported to {export_path.name}"
    if msg is not None:
        final_msg = f"{base_msg}. But {msg}"
    else:
        final_msg = base_msg
    
    # 构建成功返回字典
    result_dict = {
        "path": export_path,
        "msg": final_msg,
        "export_info": {
            "file_format": fot.lower().replace(".", ""),
            "file_size": file_size,
            "data_shape": data_shape,
            "exported_columns": list(res_df.columns),
            "missing_columns": missing_cols,
            "export_time": export_time
        }
    }
    
    return True, result_dict
        
        

# 桥接层函数 - 业务逻辑适配，为接口层提供统一的业务接口

def do_search_columns(keyword: str) -> Dict[str, Any]:
    """
    搜索列名的桥接函数
    
    Args:
        keyword (str): 搜索关键词
        
    Returns:
        Dict[str, Any]: 格式化的搜索结果
    """
    try:
        if not keyword or not keyword.strip():
            return {
                "success": False,
                "error": "搜索关键词不能为空",
                "data": []
            }
        
        # 调用核心业务逻辑
        results = search_columns_core(keyword.strip())
        
        return {
            "success": True,
            "data": results,
            "total_count": len(results),
            "keyword": keyword.strip()
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"搜索列名时发生错误: {str(e)}",
            "data": []
        }

def do_get_column_references() -> Dict[str, Any]:
    """
    获取列名参考数据的桥接函数
    
    Returns:
        Dict[str, Any]: 格式化的参考数据
    """
    try:
        # 调用核心业务逻辑
        result = get_column_references_core()
        
        # 添加桥接层的格式化
        if result.get("success", True):
            return {
                "success": True,
                "source": result.get("source", "unknown"),
                "total_count": result.get("total_count", 0),
                "data": result.get("data", {}),
                "note": result.get("note")
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "获取参考数据失败"),
                "fallback_data": result.get("data", {}),
                "total_count": result.get("total_count", 0)
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": f"获取列名参考数据时发生错误: {str(e)}",
            "data": {}
        }

def do_get_column_details(column_names: str) -> Dict[str, Any]:
    """
    获取列名详情的桥接函数
    
    Args:
        column_names (str): 列名字符串，逗号分隔
        
    Returns:
        Dict[str, Any]: 格式化的详情数据
    """
    try:
        if not column_names or not column_names.strip():
            return {
                "success": False,
                "error": "列名不能为空",
                "suggestion": "使用搜索功能查找相关列名"
            }
        
        # 解析列名列表
        column_list = [name.strip() for name in column_names.split(",") if name.strip()]
        
        if not column_list:
            return {
                "success": False,
                "error": "未提供有效的列名",
                "suggestion": "使用搜索功能查找相关列名"
            }
        
        # 调用核心业务逻辑
        result = get_column_details_core(column_list)
        
        # 添加桥接层的格式化和建议
        if result.get("success", True):
            # 为未找到的列名提供更好的建议
            enhanced_not_found = []
            for not_found_item in result.get("not_found", []):
                column = not_found_item["column"]
                suggestions = not_found_item.get("suggestions", [])
                
                # 如果没有建议，使用相似度查找
                if not suggestions:
                    suggestions = find_similar_columns_core(column)
                
                enhanced_not_found.append({
                    "column": column,
                    "suggestions": suggestions[:5]
                })
            
            return {
                "success": True,
                "data": result.get("data", {}),
                "not_found": enhanced_not_found,
                "total_found": result.get("total_found", 0),
                "total_requested": result.get("total_requested", 0),
                "suggestion": "对于未找到的列名，请参考建议或使用搜索功能"
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "查询列名详情失败"),
                "suggestion": "检查列名格式或使用搜索功能"
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": f"查询列名详情时发生错误: {str(e)}",
            "suggestion": "检查列名格式或使用搜索功能"
        }

def do_validate_column_names(column_names: List[str]) -> Dict[str, Any]:
    """
    验证列名有效性的桥接函数
    
    Args:
        column_names (List[str]): 列名列表
        
    Returns:
        Dict[str, Any]: 验证结果
    """
    try:
        if not column_names:
            return {
                "valid": False,
                "error": "列名列表不能为空",
                "valid_columns": [],
                "invalid_columns": []
            }
        
        # 调用核心业务逻辑
        result = get_column_details_core(column_names)
        
        valid_columns = list(result.get("data", {}).keys())
        invalid_columns = [item["column"] for item in result.get("not_found", [])]
        
        return {
            "valid": len(invalid_columns) == 0,
            "valid_columns": valid_columns,
            "invalid_columns": invalid_columns,
            "total_valid": len(valid_columns),
            "total_invalid": len(invalid_columns),
            "suggestions": {
                col: find_similar_columns_core(col, 3)
                for col in invalid_columns
            }
        }
        
    except Exception as e:
        return {
            "valid": False,
            "error": f"验证列名时发生错误: {str(e)}",
            "valid_columns": [],
            "invalid_columns": column_names
        }


# %%
def test():
    inst_code = "603295"
    get_report(ins_code=inst_code,export_path=Path("./test.csv").absolute())
    export_path=Path("./test.json").absolute()
    get_report(ins_code=inst_code,export_path=Path("./test.json").absolute())