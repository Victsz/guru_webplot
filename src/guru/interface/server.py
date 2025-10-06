#!/usr/bin/env python
from fastapi import Path
from mcp.server.fastmcp import FastMCP

from pydantic import AnyUrl, Field
from scipy.sparse import extract

SERVER_NAME= "vguru"
HTTP = False
from pathlib import Path
#  uv run 
# Create MCP server instance
mcp = FastMCP(SERVER_NAME, log_level="ERROR", host="0.0.0.0", port=8797)

from guru.interface.bridge import (
    do_get_report,
    get_report_desp,
    do_search_columns,
    do_get_column_references,
    do_get_column_details
)
@mcp.tool(description=get_report_desp)
def get_report(ins_code:str, 
               export_filename:str = Field(description="(str) 导出文件的文件名,只支持CSV和JSON格式。"),
               cols:str = None,# Field(description="(str, 可选): 要导出的列名列表,多个名字使用','分割,如果未指定,则导出全部数据量较大",default=None)
               ):
    get_report_desp
    
    extract_folder = Path("/home/victor/workspace_local/agent_services/AgentDocsSpace/guru_rpt")/"extracted"
    extract_folder.mkdir(exist_ok=True)
    export_path = extract_folder/f"{export_filename}"
    
    try:
        # cols = str(cols)
        # if isinstance(cols,str):
        
        # else:
        #     assert isinstance(cols,list),f"cols must be a list of str, got {type(cols)}"
        if not isinstance(cols,list):
            cols = cols.split(",") if cols else None
        re,res = do_get_report(ins_code, export_path,cols)
        if re:
            path = res["path"]
            if HTTP:
                res.pop("path")
                res["filename"] = path.name
            else:
                res["path"] = str(path)
            return re,res
    except Exception as e:
        import traceback
        return False, {
            "msg": f"Not expected error. Please contact the developer. \n{traceback.format_exc()}",
            "error_type": "unexpected_error",
            "suggestion": "请联系开发者并报告此错误"
        }
    
dep_search_columns =     """
    根据关键词搜索可用的列名
    
    参数:
    - keyword (str): (str, 必选): 要查询的列名列表,多个名字使用','分割
    
    返回值:
    - dict: 包含搜索结果的字典，格式统一
    """

@mcp.tool(description=dep_search_columns)
def search_columns(keyword: str=Field(description="(str, 必选): 要查询的列名列表,多个名字使用','分割")) -> dict:
    dep_search_columns
    # 调用桥接层函数    
    result = do_search_columns(keyword)
    
    # 接口层只负责协议适配，不处理业务逻辑
    if result.get("success", False):
        return result["data"]  # 返回原始数据列表，保持向后兼容
    else:
        # 错误情况下返回空列表，保持接口一致性
        return []

@mcp.tool(description="获取所有列名的完整参考数据")
def get_column_references() -> dict:
    """
    获取所有列名的完整参考数据
    
    返回值:
    - dict: 包含所有列名和描述的完整参考数据
    """
    # 调用桥接层函数
    result = do_get_column_references()
    
    # 接口层负责格式化返回结果以符合MCP协议
    if result.get("success", False):
        return {
            "source": result.get("source", "unknown"),
            "total_count": result.get("total_count", 0),
            "data": result.get("data", {}),
            "note": result.get("note")
        }
    else:
        # 错误处理
        return {
            "error": result.get("error", "获取参考数据失败"),
            "fallback_data": result.get("fallback_data", {}),
            "total_count": result.get("total_count", 0)
        }
desp_get_column_details ="""
    查询指定列名的详细信息
    
    参数:
    - column_names (str): 列名列表，多个列名使用逗号分隔
    
    返回值:
    - dict: 包含指定列名详细信息的字典
    """
@mcp.tool(description="查询指定列名的详细信息")
def get_column_details(column_names: str) -> dict:
    desp_get_column_details
    # 调用桥接层函数
    result = do_get_column_details(column_names)
    
    # 接口层负责协议适配和错误格式化
    if result.get("success", False):
        return {
            "success": True,
            "data": result.get("data", {}),
            "not_found": result.get("not_found", []),
            "total_found": result.get("total_found", 0),
            "total_requested": result.get("total_requested", 0),
            "suggestion": result.get("suggestion")
        }
    else:
        return {
            "success": False,
            "error": result.get("error", "查询失败"),
            "suggestion": result.get("suggestion", "使用 search_columns 工具搜索相关列名")
        }

@mcp.resource(f"{SERVER_NAME}://status")
def get_status() -> str:
    """Get server status information"""
    return f"{SERVER_NAME} MCP server is running"
if __name__ == "__main__":
    # Run the server
    import argparse
    parser = argparse.ArgumentParser(description=f"{SERVER_NAME} MCP server")
    parser.add_argument("--http", action="store_true", help="Run HTTP server")
    if parser.parse_args().http:
        import os 
        HTTP = True
        port = os.environ.get("GURU_PORT_MCP",8797)
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport='stdio')
    
    