// 动态展示网页 - 图表区域控制版本前端JavaScript

class StockDataApp {
    constructor() {
        this.currentData = null;
        this.charts = []; // 存储图表数据 [{id, name, indicators: Set()}]
        this.nextChartId = 1;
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

        // 年份范围选择
        document.getElementById('year-range-select').addEventListener('change', (e) => {
            this.startYear = e.target.value || null;
            this.updateAllCharts();
        });

        // 图表容器事件委托
        document.getElementById('charts-container').addEventListener('click', (e) => {
            // 添加图表按钮
            if (e.target.classList.contains('add-chart-btn')) {
                this.addChart();
            }
            // 删除图表按钮
            else if (e.target.classList.contains('delete-chart-btn')) {
                const chartId = e.target.closest('.chart-item').dataset.chartId;
                this.deleteChart(chartId);
            }
        });

        // 搜索框事件委托
        document.getElementById('charts-container').addEventListener('input', (e) => {
            if (e.target.classList.contains('search-input')) {
                const chartId = e.target.closest('.chart-item').dataset.chartId;
                this.handleSearchInput(chartId, e.target.value);
            }
        });

        // 搜索框选择事件
        document.getElementById('charts-container').addEventListener('click', (e) => {
            if (e.target.classList.contains('search-result-item')) {
                const chartId = e.target.closest('.chart-item').dataset.chartId;
                const indicator = e.target.dataset.indicator;
                const chart = this.charts.find(chart => chart.id === chartId);
                
                // 智能切换：已添加则删除，未添加则添加
                if (chart.indicators.has(indicator)) {
                    this.removeIndicatorFromChart(chartId, indicator);
                } else {
                    this.addIndicatorToChart(chartId, indicator);
                }
                
                // 清空搜索框和结果
                const searchInput = e.target.closest('.chart-item').querySelector('.search-input');
                searchInput.value = '';
                this.hideSearchResults(chartId);
            }
        });

        // 图表名称双击编辑
        document.getElementById('charts-container').addEventListener('dblclick', (e) => {
            if (e.target.classList.contains('chart-name')) {
                this.editChartName(e.target);
            }
        });

        // 图表名称编辑完成
        document.getElementById('charts-container').addEventListener('keypress', (e) => {
            if (e.target.classList.contains('chart-name-input') && e.key === 'Enter') {
                this.finishChartNameEdit(e.target);
            }
        });

        // 图表名称编辑失焦
        document.getElementById('charts-container').addEventListener('blur', (e) => {
            if (e.target.classList.contains('chart-name-input')) {
                this.finishChartNameEdit(e.target);
            }
        }, true);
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
        this.renderCharts();
        this.renderTable();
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

    renderCharts() {
        // 清空现有图表
        this.charts = [];
        const container = document.getElementById('charts-container');
        container.innerHTML = '';

        // 创建第一个图表
        this.addChart();

        // 自动分配默认指标到第一个图表
        if (this.currentData && this.currentData.default_indicators) {
            const firstChart = this.charts[0];
            this.currentData.default_indicators.forEach(indicator => {
                this.addIndicatorToChart(firstChart.id, indicator);
            });
        }
    }

    addChart() {
        if (this.charts.length >= 5) {
            alert('最多只能创建5个图表');
            return;
        }

        const chartId = `chart-${this.nextChartId++}`;
        const chartName = `图表${this.charts.length + 1}`;
        
        const chart = {
            id: chartId,
            name: chartName,
            indicators: new Set()
        };
        
        this.charts.push(chart);
        this.renderChartItem(chart);
        return chart;
    }

    renderChartItem(chart) {
        const container = document.getElementById('charts-container');
        
        const chartItem = document.createElement('div');
        chartItem.className = 'chart-item';
        chartItem.dataset.chartId = chart.id;
        
        chartItem.innerHTML = `
            <div class="chart-header">
                <div class="chart-title">
                    <span class="chart-name">${chart.name}</span>
                    <input type="text" class="chart-name-input" value="${chart.name}" style="display: none;" maxlength="50">
                </div>
                <div class="chart-controls">
                    <input type="text" class="search-input" placeholder="搜索指标...">
                    <button class="delete-chart-btn" title="删除图表">×</button>
                    <button class="add-chart-btn" title="添加图表">+</button>
                </div>
            </div>
            <div class="search-results" style="display: none;"></div>
            <div class="chart-container" id="${chart.id}-plot"></div>
        `;
        
        container.appendChild(chartItem);
        this.updateChartPlot(chart.id);
    }

    deleteChart(chartId) {
        const chartIndex = this.charts.findIndex(chart => chart.id === chartId);
        if (chartIndex === -1) return;

        this.charts.splice(chartIndex, 1);
        
        // 移除DOM元素
        const chartElement = document.querySelector(`[data-chart-id="${chartId}"]`);
        if (chartElement) {
            chartElement.remove();
        }
        
        // 重新渲染表格以更新checkbox状态
        this.renderTable();
    }

    handleSearchInput(chartId, searchText) {
        if (!searchText.trim()) {
            this.hideSearchResults(chartId);
            return;
        }

        const results = this.searchIndicators(searchText);
        this.showSearchResults(chartId, results);
    }

    searchIndicators(searchText) {
        if (!this.currentData || !this.currentData.all_indicators) return [];
        
        const searchLower = searchText.toLowerCase();
        return this.currentData.all_indicators.filter(indicator => 
            indicator.toLowerCase().includes(searchLower)
        ).slice(0, 5); // 最多显示5个结果
    }

    showSearchResults(chartId, results) {
        const chartElement = document.querySelector(`[data-chart-id="${chartId}"]`);
        const resultsContainer = chartElement.querySelector('.search-results');
        const chart = this.charts.find(chart => chart.id === chartId);
        
        if (results.length === 0) {
            resultsContainer.innerHTML = '<div class="search-result-item no-results">无匹配结果</div>';
        } else {
            resultsContainer.innerHTML = results.map(indicator => {
                const isAdded = chart.indicators.has(indicator);
                const statusIcon = isAdded ? '✓ ' : '';
                const statusClass = isAdded ? 'search-result-added' : '';
                return `<div class="search-result-item ${statusClass}" data-indicator="${indicator}">${statusIcon}${indicator}</div>`;
            }).join('');
        }
        
        resultsContainer.style.display = 'block';
    }

    hideSearchResults(chartId) {
        const chartElement = document.querySelector(`[data-chart-id="${chartId}"]`);
        const resultsContainer = chartElement.querySelector('.search-results');
        resultsContainer.style.display = 'none';
    }

    addIndicatorToChart(chartId, indicator) {
        const chart = this.charts.find(chart => chart.id === chartId);
        if (!chart) return;

        chart.indicators.add(indicator);
        this.updateChartPlot(chartId);
        this.renderTable(); // 更新表格中的checkbox状态
    }

    removeIndicatorFromChart(chartId, indicator) {
        const chart = this.charts.find(chart => chart.id === chartId);
        if (!chart) return;

        chart.indicators.delete(indicator);
        this.updateChartPlot(chartId);
        this.renderTable(); // 更新表格中的checkbox状态
    }

    editChartName(nameElement) {
        const input = nameElement.nextElementSibling;
        nameElement.style.display = 'none';
        input.style.display = 'inline-block';
        input.focus();
        input.select();
    }

    finishChartNameEdit(inputElement) {
        const newName = inputElement.value.trim();
        const nameElement = inputElement.previousElementSibling;
        const chartId = inputElement.closest('.chart-item').dataset.chartId;
        
        if (newName) {
            nameElement.textContent = newName;
            // 更新charts数组中的名称
            const chart = this.charts.find(chart => chart.id === chartId);
            if (chart) {
                chart.name = newName;
            }
        }
        
        nameElement.style.display = 'inline-block';
        inputElement.style.display = 'none';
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

    updateChartPlot(chartId) {
        const chart = this.charts.find(chart => chart.id === chartId);
        if (!chart || !this.currentData) return;

        const filteredData = this.filterChartDataByYear(this.startYear);

        if (chart.indicators.size === 0) {
            // 空图表显示提示
            const layout = {
                title: chart.name,
                xaxis: { title: '年份', type: 'category' },
                yaxis: { title: '数值' },
                annotations: [{
                    text: '暂无数据，请在搜索框中添加指标',
                    xref: 'paper',
                    yref: 'paper',
                    x: 0.5,
                    y: 0.5,
                    showarrow: false,
                    font: { size: 16, color: '#999' }
                }]
            };
            Plotly.newPlot(`${chartId}-plot`, [], layout, { responsive: true });
            return;
        }

        const traces = Array.from(chart.indicators).map(indicator => {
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
            title: chart.name,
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

        Plotly.newPlot(`${chartId}-plot`, traces, layout, config);
    }

    updateAllCharts() {
        this.charts.forEach(chart => {
            this.updateChartPlot(chart.id);
        });
    }

    renderTable() {
        const tableHead = document.getElementById('table-head');
        const tableBody = document.getElementById('table-body');

        // 清空表格
        tableHead.innerHTML = '';
        tableBody.innerHTML = '';

        if (!this.currentData) return;

        // 创建表头 - 转置后：第一列为"状态"，第二列为"指标名称"，后面为年份
        const headerRow = document.createElement('tr');
        
        // 状态列表头
        const statusHeader = document.createElement('th');
        statusHeader.textContent = '状态';
        headerRow.appendChild(statusHeader);
        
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
            
            // 状态列 - 只读checkbox
            const statusCell = document.createElement('td');
            statusCell.className = 'checkbox-cell';
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.dataset.indicator = indicator;
            checkbox.disabled = true; // 设置为只读
            
            // 检查指标是否在任何图表中
            const isPlotted = this.charts.some(chart => chart.indicators.has(indicator));
            checkbox.checked = isPlotted;
            
            statusCell.appendChild(checkbox);
            row.appendChild(statusCell);
            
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