import json
from pathlib import Path
all_details = {}
all_details_by_name = {}
item_folder = Path("/home/victor/workspace/GuruData/src/guru/core/items")
jsons = item_folder.glob("item_names*.json")


for json_file in jsons:
  item_details = json.loads(json_file.read_text())
  for key, item_detail in item_details.items():
    item_detail["name"] = item_detail["name"].replace(" ", "").replace("-", "")
  print(f"Loaded {len(item_details)} items from {json_file.name}")
    
  all_details.update(item_details)
# update the item_details with the new data

# TODO 生成 all_details_by_name, 来源all_details, 但是把key 换成value["name"], 并加入 value["guru_name"] 字段
all_details_by_name = {v["name"]:{**v,**{"guru_name":k}} for k,v in all_details.items()}

item_renames = {k:v["name"] for k,v in all_details.items()} # guru_name: unified_name
all_unified_names = set(item_renames.values())

def output_item_names():
  refer_f =  item_folder / "item_references.json"
   #Path("/home/victor/workspace/GuruData/src/guru/core/item_references.json")
  refer_f.unlink(missing_ok=True)
  # output item names to a json file
  res = {n:v["desc_CN"] for n,v in all_details_by_name.items()}
  res = [  
    {"column": n, "desc_CN": v["desc_CN"] } for n,v in all_details_by_name.items()
  ]
  with open(refer_f,"w",encoding="utf-8-sig") as f:
    json.dump(res,f,indent=2,ensure_ascii=False)
  print(f"Output {len(res)} item names to {refer_f}")


# query_item("利润")
# query_item("EBITDAPerShare")
def query_colnames(item_names:str)->str:
  item_names = item_names.split(",")
  # assert all(item in all_details for item in item_names),f"{set(item_names)-set(all_details)} not in all_details"
  if not all(item in all_details for item in item_names):
    for item in item_names:
      if item not in all_details:
        # search for similar items
        similar_items ={  k:v["name"] for k,v in all_details.items() if item in v["name"] or item in k}
        if len(similar_items) > 0:
          print(f"{item} not found. Did you mean {similar_items}")
        else:
          print(f"{item} not found")
      return
  return {item:all_details_by_name[all_details[item]["name"]] for item in item_names if item in all_details}
    
# 核心业务逻辑函数 - 纯业务处理，不涉及接口适配

def search_columns_core(keyword: str) -> list:
    """
    根据关键词搜索列名的核心业务逻辑
    
    Args:
        keyword (str): 搜索关键词，支持中英文
        
    Returns:
        list: 匹配的列名列表，每个元素包含列名和中文描述
    """
    keyword = keyword.lower().strip()
    if not keyword:
        return []
    
    results = []
    for column_name, details in all_details_by_name.items():
        # 搜索列名（英文）
        if keyword in column_name.lower():
            results.append({
                "column": column_name,
                "desc_CN": details.get("desc_CN", ""),
                "match_type": "column_name"
            })
            continue
        
        # 搜索中文描述
        desc_cn = details.get("desc_CN", "").lower()
        if keyword in desc_cn:
            results.append({
                "column": column_name,
                "desc_CN": details.get("desc_CN", ""),
                "match_type": "description"
            })
    
    # 按匹配类型和相关性排序
    results.sort(key=lambda x: (x["match_type"] != "column_name", x["column"]))
    
    return results

def get_column_references_core() -> dict:
    """
    获取所有列名参考数据的核心业务逻辑
    
    Returns:
        dict: 包含数据源、总数和参考数据的字典
    """
    # 读取 item_references.json 文件
    item_references_path = Path(__file__).parent / "items" / "item_references.json"
    
    if item_references_path.exists():
        try:
            with open(item_references_path, 'r', encoding='utf-8-sig') as f:
                references_data = json.load(f)
            return {
                "source": "item_references.json",
                "total_count": len(references_data),
                "data": references_data,
                "success": True
            }
        except Exception as e:
            fallback_data = {k: v.get("desc_CN", "") for k, v in all_details_by_name.items()}
            return {
                "source": "memory_fallback",
                "total_count": len(fallback_data),
                "data": fallback_data,
                "success": False,
                "error": f"读取 item_references.json 失败: {str(e)}"
            }
    else:
        # 如果文件不存在，使用内存中的数据
        fallback_data = {k: v.get("desc_CN", "") for k, v in all_details_by_name.items()}
        return {
            "source": "memory_fallback",
            "total_count": len(fallback_data),
            "data": fallback_data,
            "success": True,
            "note": "item_references.json 文件不存在，使用内存中的数据"
        }

def get_column_details_core(column_names: list) -> dict:
    """
    查询指定列名详细信息的核心业务逻辑
    
    Args:
        column_names (list): 列名列表
        
    Returns:
        dict: 包含查询结果的字典
    """
    if not column_names:
        return {
            "success": False,
            "error": "列名不能为空",
            "data": {},
            "not_found": [],
            "total_found": 0,
            "total_requested": 0
        }
    
    result = {}
    not_found = []
    
    for column_name in column_names:
        # 直接在 all_details_by_name 中查找
        if column_name in all_details_by_name:
            result[column_name] = all_details_by_name[column_name]
        else:
            # 尝试查找相似的列名
            similar_items = []
            for key, value in all_details_by_name.items():
                if column_name.lower() in key.lower() or key.lower() in column_name.lower():
                    similar_items.append(key)
            
            not_found.append({
                "column": column_name,
                "suggestions": similar_items[:5]  # 最多返回5个建议
            })
    
    return {
        "success": True,
        "data": result,
        "not_found": not_found,
        "total_found": len(result),
        "total_requested": len(column_names)
    }

def find_similar_columns_core(column_name: str, max_suggestions: int = 5) -> list:
    """
    查找相似列名的核心业务逻辑
    
    Args:
        column_name (str): 要查找相似项的列名
        max_suggestions (int): 最大建议数量
        
    Returns:
        list: 相似列名列表
    """
    if not column_name:
        return []
    
    similar_items = []
    column_name_lower = column_name.lower()
    
    for key in all_details_by_name.keys():
        key_lower = key.lower()
        if (column_name_lower in key_lower or
            key_lower in column_name_lower or
            _calculate_similarity(column_name_lower, key_lower) > 0.6):
            similar_items.append(key)
    
    # 按相似度排序
    similar_items.sort(key=lambda x: _calculate_similarity(column_name_lower, x.lower()), reverse=True)
    
    return similar_items[:max_suggestions]

def _calculate_similarity(str1: str, str2: str) -> float:
    """
    计算两个字符串的相似度（简单的字符匹配算法）
    
    Args:
        str1 (str): 字符串1
        str2 (str): 字符串2
        
    Returns:
        float: 相似度分数 (0-1)
    """
    if not str1 or not str2:
        return 0.0
    
    # 简单的相似度计算：公共字符比例
    common_chars = set(str1) & set(str2)
    total_chars = set(str1) | set(str2)
    
    if not total_chars:
        return 0.0
    
    return len(common_chars) / len(total_chars)

     
if __name__ == "__main__":
  output_item_names()