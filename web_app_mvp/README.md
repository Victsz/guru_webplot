# 股票财务数据动态展示 - MVP版本

这是一个最小可行版本(MVP)的动态展示网页应用，用于展示股票财务数据。

## 功能特性

- ✅ 股票代码输入和数据加载
- ✅ 完整数据表格展示（229个指标 × 9年数据）
- ✅ 动态图表展示（使用Plotly.js）
- ✅ 默认显示重要指标：RevenuePerShare, EBITDAPerShare, DilutedEPS, ROE, FreeCashFlowPerShare
- ✅ 指标选择功能（下拉菜单）
- ✅ 实时图表更新
- ✅ 响应式设计

## 快速开始

### 1. 安装依赖
```bash
cd web_app_mvp
pip install -r requirements.txt
```

### 2. 启动应用
```bash
python app.py
```

### 3. 访问应用
打开浏览器访问：http://127.0.0.1:5000

### 4. 使用说明
1. 在输入框中输入股票代码（如：PDD）
2. 点击"加载数据"按钮
3. 查看表格和图表
4. 使用下拉菜单选择其他指标

## 技术架构

### 后端
- **框架**: Flask
- **数据源**: `src/guru/core/guru_reader.py` 中的 `load_ins_data()`
- **API**: RESTful JSON API

### 前端
- **核心**: HTML5 + CSS3 + JavaScript (ES6+)
- **图表**: Plotly.js
- **样式**: 响应式CSS

### API端点
- `GET /` - 主页面
- `GET /api/data/<ins_code>` - 获取股票数据
- `GET /api/indicators` - 获取指标列表

## 文件结构
```
web_app_mvp/
├── app.py              # Flask主应用
├── requirements.txt    # Python依赖
├── test_api.py        # API测试脚本
├── templates/
│   └── index.html     # 主页面模板
└── static/
    ├── css/
    │   └── style.css  # 样式文件
    └── js/
        └── app.js     # 前端JavaScript
```

## 测试
运行API测试：
```bash
python test_api.py
```

## 下一步开发计划

### Phase 2: 增强功能
- [ ] 指标分类面板（按类别分组）
- [ ] 多指标同时展示
- [ ] 表格虚拟滚动优化
- [ ] 数据导出功能

### Phase 3: 高级功能
- [ ] 指标对比分析
- [ ] 自定义图表类型
- [ ] 数据筛选和排序
- [ ] 用户偏好保存

## 注意事项
- 目前支持所有通过 `load_ins_data()` 可获取的股票代码
- 表格可能较长，建议使用浏览器的滚动功能
- 图表支持交互操作（缩放、平移、悬停查看数值）