/**
 * Dashboard.js - Handles dashboard-specific functionality
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize the dashboard if we're on the dashboard page
    if (document.querySelector('#dashboard-page')) {
        initializeDashboard();
    }
    
    // Initialize the results page if we're on the results page
    if (document.querySelector('#results-page')) {
        initializeResultsPage();
    }
});

/**
 * Initialize the dashboard with charts and sample data
 */
function initializeDashboard() {
    // Create the main dashboard chart
    if (document.getElementById('main-chart')) {
        // Try to load sample data from API
        fetch('/api/sample_data')
            .then(response => response.json())
            .then(data => {
                createMainChart(data);
            })
            .catch(error => {
                console.error('Error fetching sample data:', error);
                // Create chart with fallback data
                createMainChartWithFallbackData();
            });
    }
    
    // Create the metric card charts
    createMetricCharts();
    
    // Add click handlers for dashboard cards
    document.querySelectorAll('.dashboard-card').forEach(card => {
        card.addEventListener('click', function() {
            const targetPage = this.getAttribute('data-target');
            if (targetPage) {
                window.location.href = targetPage;
            }
        });
    });
}

/**
 * Create the main dashboard chart with API data
 */
function createMainChart(apiData) {
    // Format the data for Chart.js
    const labels = apiData.dates;
    const values = apiData.values;
    const anomalyIndices = apiData.anomalies;
    
    // Create separate datasets for normal and anomaly points
    const normalData = [];
    const anomalyData = [];
    
    values.forEach((value, index) => {
        if (anomalyIndices.includes(index)) {
            normalData.push(null);
            anomalyData.push(value);
        } else {
            normalData.push(value);
            anomalyData.push(null);
        }
    });
    
    const chartData = {
        labels: labels,
        datasets: [
            {
                label: 'Stock Price',
                data: normalData,
                borderColor: 'rgba(66, 135, 245, 1)',
                backgroundColor: 'rgba(66, 135, 245, 0.1)',
                fill: true,
                tension: 0.4,
                borderWidth: 2,
                pointRadius: 3,
                pointHoverRadius: 5
            },
            {
                label: 'Anomalies',
                data: anomalyData,
                borderColor: 'rgba(220, 53, 69, 1)',
                backgroundColor: 'rgba(220, 53, 69, 0.1)',
                pointBackgroundColor: 'rgba(220, 53, 69, 1)',
                pointBorderColor: 'rgba(220, 53, 69, 1)',
                pointRadius: 6,
                pointHoverRadius: 8
            }
        ]
    };
    
    // Create chart
    window.financeCharts.createTimeSeriesChart('main-chart', chartData);
}

/**
 * Create the main dashboard chart with fallback data if API call fails
 */
function createMainChartWithFallbackData() {
    // Generate sample data
    const days = 30;
    const labels = Array.from({length: days}, (_, i) => {
        const date = new Date();
        date.setDate(date.getDate() - (days - 1) + i);
        return date.toISOString().slice(0, 10);
    });
    
    // Generate a realistic stock price pattern
    const baseValue = 100;
    const trend = Array.from({length: days}, (_, i) => i * 0.5);
    const seasonality = Array.from({length: days}, (_, i) => Math.sin(i/5) * 10);
    const noise = Array.from({length: days}, () => Math.random() * 8 - 4);
    
    const values = trend.map((t, i) => baseValue + t + seasonality[i] + noise[i]);
    
    // Add some anomalies
    const anomalyIndices = [5, 12, 18, 25];
    
    // Create separate datasets for normal and anomaly points
    const normalData = [];
    const anomalyData = [];
    
    values.forEach((value, index) => {
        if (anomalyIndices.includes(index)) {
            // Exaggerate the anomaly
            const anomalyValue = value + (Math.random() > 0.5 ? 20 : -20);
            normalData.push(null);
            anomalyData.push(anomalyValue);
        } else {
            normalData.push(value);
            anomalyData.push(null);
        }
    });
    
    const chartData = {
        labels: labels,
        datasets: [
            {
                label: 'Stock Price',
                data: normalData,
                borderColor: 'rgba(66, 135, 245, 1)',
                backgroundColor: 'rgba(66, 135, 245, 0.1)',
                fill: true,
                tension: 0.4,
                borderWidth: 2,
                pointRadius: 3,
                pointHoverRadius: 5
            },
            {
                label: 'Anomalies',
                data: anomalyData,
                borderColor: 'rgba(220, 53, 69, 1)',
                backgroundColor: 'rgba(220, 53, 69, 0.1)',
                pointBackgroundColor: 'rgba(220, 53, 69, 1)',
                pointBorderColor: 'rgba(220, 53, 69, 1)',
                pointRadius: 6,
                pointHoverRadius: 8
            }
        ]
    };
    
    // Create chart
    window.financeCharts.createTimeSeriesChart('main-chart', chartData);
}

/**
 * Create small charts for the metric cards
 */
function createMetricCharts() {
    // Market Trend Card
    if (document.getElementById('market-trend-chart')) {
        const trendData = {
            labels: Array.from({length: 15}, (_, i) => i),
            datasets: [{
                data: [65, 68, 67, 69, 71, 72, 73, 75, 74, 76, 77, 76, 78, 80, 82],
                borderColor: 'rgba(40, 167, 69, 1)',
                backgroundColor: 'rgba(40, 167, 69, 0.2)',
                fill: true
            }]
        };
        window.financeCharts.createCardChart('market-trend-chart', trendData);
    }
    
    // Volatility Index Card
    if (document.getElementById('volatility-chart')) {
        const volatilityData = {
            labels: Array.from({length: 15}, (_, i) => i),
            datasets: [{
                data: [25, 23, 24, 28, 30, 27, 24, 26, 28, 32, 30, 29, 26, 25, 24],
                borderColor: 'rgba(255, 193, 7, 1)',
                backgroundColor: 'rgba(255, 193, 7, 0.2)',
                fill: true
            }]
        };
        window.financeCharts.createCardChart('volatility-chart', volatilityData);
    }
    
    // Anomaly Detection Card
    if (document.getElementById('anomaly-chart')) {
        const anomalyData = {
            labels: Array.from({length: 15}, (_, i) => i),
            datasets: [{
                data: [5, 4, 3, 2, 3, 4, 10, 3, 2, 3, 4, 12, 5, 4, 3],
                borderColor: 'rgba(220, 53, 69, 1)',
                backgroundColor: 'rgba(220, 53, 69, 0.2)',
                fill: true
            }]
        };
        window.financeCharts.createCardChart('anomaly-chart', anomalyData);
    }
    
    // Algorithm Performance Card
    if (document.getElementById('algorithm-chart')) {
        const algorithmData = {
            labels: Array.from({length: 15}, (_, i) => i),
            datasets: [{
                data: [85, 86, 87, 89, 90, 92, 91, 92, 93, 94, 95, 94, 95, 96, 97],
                borderColor: 'rgba(23, 162, 184, 1)',
                backgroundColor: 'rgba(23, 162, 184, 0.2)',
                fill: true
            }]
        };
        window.financeCharts.createCardChart('algorithm-chart', algorithmData);
    }
}

/**
 * Initialize the results page with result chart
 */
function initializeResultsPage() {
    // Check if we have chart data in the page
    const chartDataElement = document.getElementById('chart-data');
    if (chartDataElement) {
        try {
            // Log the raw data first for debugging
            console.log('Raw chart data:', chartDataElement.textContent);
            
            // Try to parse the chart data
            let chartData;
            try {
                chartData = JSON.parse(chartDataElement.textContent);
            } catch (parseError) {
                // If direct parsing fails, check if the data needs any cleanup
                const cleanedData = chartDataElement.textContent.trim();
                chartData = JSON.parse(cleanedData);
            }
            
            // Log the parsed data
            console.log('Parsed chart data:', chartData);
            
            // Now create the chart
            window.financeCharts.createTimeSeriesChart('result-chart', chartData);
        } catch (error) {
            console.error('Error parsing chart data:', error);
        }
    }
    
    // Create anomaly distribution chart
    if (document.getElementById('anomaly-distribution-chart')) {
        const distributionData = {
            labels: ['Normal Points', 'Anomalies'],
            datasets: [{
                data: [
                    document.getElementById('normal-count').textContent,
                    document.getElementById('anomaly-count').textContent
                ],
                backgroundColor: [
                    'rgba(66, 135, 245, 0.7)',
                    'rgba(220, 53, 69, 0.7)'
                ],
                borderColor: [
                    'rgba(66, 135, 245, 1)',
                    'rgba(220, 53, 69, 1)'
                ],
                borderWidth: 1
            }]
        };
        window.financeCharts.createDistributionChart('anomaly-distribution-chart', distributionData);
    }
    
    // Create algorithm comparison chart if multiple algorithms were used
    if (document.getElementById('algorithm-comparison-chart')) {
        const comparisonData = {
            labels: ['Isolation Forest', 'One-Class SVM'],
            datasets: [{
                label: 'Execution Time (sec)',
                data: [0.85, 1.25],
                backgroundColor: 'rgba(66, 135, 245, 0.7)',
                borderColor: 'rgba(66, 135, 245, 1)',
                borderWidth: 1
            }, {
                label: 'Anomalies Detected',
                data: [18, 22],
                backgroundColor: 'rgba(220, 53, 69, 0.7)',
                borderColor: 'rgba(220, 53, 69, 1)',
                borderWidth: 1
            }]
        };
        window.financeCharts.createComparisonChart('algorithm-comparison-chart', comparisonData);
    }
}
