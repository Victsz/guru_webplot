// 动态展示网页 - MVP版本前端JavaScript

class StockDataApp {
    constructor() {
        this.currentData = null;
        this.selectedIndicators = new Set();
        this.startYear = null; // 选择的起始年份
        this.init();
    }

    init() {
        this.bindEvents();
        // 默认加载PDD数据
        this.loadData('PDD');
    }

    bindEvents() {
        // 加载数据按钮
        document.getElementById('load-data').addEventListener('click', () => {
            const stockCode = document.getElementById('stock-code').value.trim();
            if (stockCode) {
                this.loadData(stockCode);
            }
        });

        // 回车键加载数据
        document.getElementById('stock-code').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                const stockCode = document.getElementById('stock-code').value.trim();
                if (stockCode) {
                    this.loadData(stockCode);
                }
            }
        });

        // 表格checkbox事件委托
        document.getElementById('table-body').addEventListener('change', (e) => {
            if (e.target.type === 'checkbox') {
                const indicator = e.target.dataset.indicator;
                if (e.target.checked) {
                    this.selectIndicator(indicator);
                } else {
                    this.deselectIndicator(indicator);
                }
            }
        });

        // 年份范围选择
        document.getElementById('year-range-select').addEventListener('change', (e) => {
            this.startYear = e.target.value || null;
            this.updateChart();
        });
    }

    async loadData(stockCode) {
        this.showLoading();
        this.hideError();
        this.hideMainContent();

        try {
            console.log(`🔍 开始加载数据: ${stockCode}`);
            const response = await fetch(`/api/data/${stockCode}`);
            console.log(`📊 API响应状态: ${response.status}`);
            
            if (!response.ok) {
                const errorText = await response.text();
                console.error(`❌ HTTP错误 ${response.status}: ${errorText}`);
                this.showError(`HTTP错误 ${response.status}: ${errorText}`);
                return;
            }
            
            const result = await response.json();
            console.log(`📊 API返回数据:`, result);

            if (result.success) {
                console.log(`✅ 数据加载成功，数据结构:`, {
                    years: result.data.years?.length,
                    indicators: Object.keys(result.data.indicators || {}).length,
                    all_indicators: result.data.all_indicators?.length,
                    default_indicators: result.data.default_indicators?.length
                });
                this.currentData = result.data;
                this.renderApp();
            } else {
                console.error(`❌ API返回错误: ${result.error}`);
                const errorMsg = result.error || '未知错误';
                const traceback = result.traceback ? `\n\n详细错误:\n${result.traceback}` : '';
                this.showError(`服务器错误: ${errorMsg}${traceback}`);
            }
        } catch (error) {
            console.error(`❌ 网络错误:`, error);
            this.showError(`网络错误: ${error.message}\n请检查服务器是否运行在 http://127.0.0.1:5001`);
        } finally {
            this.hideLoading();
        }
    }

    renderApp() {
        this.populateYearSelect();
        this.renderTable();
        this.renderChart();
        this.showMainContent();
    }

    populateYearSelect() {
        const select = document.getElementById('year-range-select');
        select.innerHTML = '<option value="">全部年份</option>';
        
        if (this.currentData && this.currentData.years) {
            this.currentData.years.forEach(year => {
                const option = document.createElement('option');
                option.value = year;
                option.textContent = year;
                select.appendChild(option);
            });
        }
    }

    selectIndicator(indicator) {
        if (this.selectedIndicators.has(indicator)) {
            return; // 已经选择过了
        }

        this.selectedIndicators.add(indicator);
        this.updateChart();
    }

    deselectIndicator(indicator) {
        this.selectedIndicators.delete(indicator);
        this.updateChart();
    }

    filterChartDataByYear(startYear) {
        if (!startYear || !this.currentData) {
            return this.currentData; // 显示全部年份
        }
        
        const startIndex = this.currentData.years.indexOf(startYear);
        if (startIndex === -1) {
            return this.currentData; // 年份不存在，显示全部
        }
        
        // 过滤年份和对应数据
        const filteredYears = this.currentData.years.slice(startIndex);
        const filteredIndicators = {};
        
        Object.keys(this.currentData.indicators).forEach(indicator => {
            filteredIndicators[indicator] =
                this.currentData.indicators[indicator].slice(startIndex);
        });
        
        return {
            years: filteredYears,
            indicators: filteredIndicators,
            all_indicators: this.currentData.all_indicators,
            default_indicators: this.currentData.default_indicators
        };
    }

    renderTable() {
        const tableHead = document.getElementById('table-head');
        const tableBody = document.getElementById('table-body');

        // 清空表格
        tableHead.innerHTML = '';
        tableBody.innerHTML = '';

        if (!this.currentData) return;

        // 创建表头 - 转置后：第一列为"选择"，第二列为"指标名称"，后面为年份
        const headerRow = document.createElement('tr');
        
        // 选择列表头
        const selectHeader = document.createElement('th');
        selectHeader.textContent = '选择';
        headerRow.appendChild(selectHeader);
        
        // 指标名称表头
        const indicatorHeader = document.createElement('th');
        indicatorHeader.textContent = '指标名称';
        headerRow.appendChild(indicatorHeader);
        
        // 年份列表头
        this.currentData.years.forEach(year => {
            const th = document.createElement('th');
            th.textContent = year;
            headerRow.appendChild(th);
        });

        tableHead.appendChild(headerRow);

        // 创建表格内容 - 每行对应一个指标
        this.currentData.all_indicators.forEach(indicator => {
            const row = document.createElement('tr');
            
            // 选择列 - checkbox
            const selectCell = document.createElement('td');
            selectCell.className = 'checkbox-cell';
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.dataset.indicator = indicator;
            
            // 默认勾选关键指标
            if (this.currentData.default_indicators &&
                this.currentData.default_indicators.includes(indicator)) {
                checkbox.checked = true;
                this.selectIndicator(indicator);
            }
            
            selectCell.appendChild(checkbox);
            row.appendChild(selectCell);
            
            // 指标名称列
            const indicatorCell = document.createElement('td');
            indicatorCell.textContent = indicator;
            row.appendChild(indicatorCell);
            
            // 年份数据列
            this.currentData.years.forEach((year, yearIndex) => {
                const cell = document.createElement('td');
                const value = this.currentData.indicators[indicator][yearIndex];
                cell.textContent = this.formatValue(value);
                // 如果是null值，添加特殊样式
                if (value === null) {
                    cell.style.color = '#999';
                    cell.style.fontStyle = 'italic';
                }
                row.appendChild(cell);
            });

            tableBody.appendChild(row);
        });
    }

    renderChart() {
        // 初始显示默认指标
        if (this.currentData && this.currentData.default_indicators) {
            this.updateChart();
        }
    }

    updateChart() {
        if (!this.currentData || this.selectedIndicators.size === 0) {
            return;
        }

        // 根据选择的起始年份过滤数据
        const filteredData = this.filterChartDataByYear(this.startYear);

        const traces = Array.from(this.selectedIndicators).map(indicator => {
            // 过滤掉null值，确保图表能正确显示
            const data = filteredData.indicators[indicator];
            const validData = data.map((value, index) => ({
                x: filteredData.years[index],
                y: value
            })).filter(item => item.y !== null);
            
            return {
                x: validData.map(item => item.x),
                y: validData.map(item => item.y),
                type: 'scatter',
                mode: 'lines+markers',
                name: indicator,
                line: { width: 3 },
                marker: { size: 8 }
            };
        });

        const layout = {
            title: '财务指标趋势图',
            xaxis: {
                title: '年份',
                type: 'category'
            },
            yaxis: {
                title: '数值'
            },
            hovermode: 'closest',
            showlegend: true,
            legend: {
                orientation: 'h',
                y: -0.2
            },
            margin: { t: 50, r: 50, b: 100, l: 50 }
        };

        const config = {
            responsive: true,
            displayModeBar: true
        };

        Plotly.newPlot('chart', traces, layout, config);
    }

    formatValue(value) {
        if (value === null || value === undefined) {
            return '-';
        }
        
        // 如果是数字，格式化显示
        if (typeof value === 'number') {
            if (Math.abs(value) >= 1000) {
                return value.toLocaleString('zh-CN', { maximumFractionDigits: 0 });
            } else if (Math.abs(value) >= 1) {
                return value.toLocaleString('zh-CN', { maximumFractionDigits: 2 });
            } else {
                return value.toLocaleString('zh-CN', { maximumFractionDigits: 4 });
            }
        }
        
        return value;
    }

    showLoading() {
        document.getElementById('loading').style.display = 'block';
    }

    hideLoading() {
        document.getElementById('loading').style.display = 'none';
    }

    showMainContent() {
        document.getElementById('main-content').style.display = 'block';
    }

    hideMainContent() {
        document.getElementById('main-content').style.display = 'none';
    }

    showError(message) {
        const errorDiv = document.getElementById('error-message');
        errorDiv.textContent = message;
        errorDiv.style.display = 'block';
    }

    hideError() {
        document.getElementById('error-message').style.display = 'none';
    }
}

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
    new StockDataApp();
});