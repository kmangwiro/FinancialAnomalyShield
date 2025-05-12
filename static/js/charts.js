/**
 * Charts.js - Handles all chart creation and management for the application
 */

class FinanceCharts {
    /**
     * Initialize charts functionality
     */
    constructor() {
        this.charts = {};
        this.colorPalette = {
            primary: '#1a3c6e',
            secondary: '#4287f5',
            success: '#28a745',
            danger: '#dc3545',
            warning: '#ffc107',
            info: '#17a2b8',
            light: '#f8f9fa',
            dark: '#212529',
            gray: '#6c757d'
        };
        
        // Default chart options
        this.defaultOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    backgroundColor: 'rgba(26, 60, 110, 0.8)',
                    titleFont: {
                        size: 14,
                        weight: 'bold'
                    },
                    bodyFont: {
                        size: 13
                    },
                    padding: 10,
                    borderColor: 'rgba(66, 135, 245, 0.8)',
                    borderWidth: 1
                },
                legend: {
                    position: 'top',
                    labels: {
                        font: {
                            size: 12
                        },
                        usePointStyle: true,
                        padding: 20
                    }
                }
            },
            animation: {
                duration: 1000,
                easing: 'easeOutQuart'
            }
        };
    }
    
    /**
     * Create a time series chart with anomalies highlighted
     * 
     * @param {string} elementId - The ID of the canvas element
     * @param {object} data - Chart data object with labels and datasets
     * @param {object} options - Additional chart options (optional)
     * @returns {Chart} The created chart instance
     */
    createTimeSeriesChart(elementId, data, options = {}) {
        const canvas = document.getElementById(elementId);
        if (!canvas) {
            console.error(`Canvas element with ID '${elementId}' not found!`);
            return null;
        }
        
        const ctx = canvas.getContext('2d');
        
        // Default options for time series
        const timeSeriesOptions = {
            scales: {
                x: {
                    type: 'time',
                    time: {
                        unit: 'day',
                        tooltipFormat: 'MMM d, yyyy',
                        displayFormats: {
                            day: 'MMM d'
                        }
                    },
                    grid: {
                        display: false
                    },
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45
                    }
                },
                y: {
                    beginAtZero: false,
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                }
            }
        };
        
        // Merge default options with time series options and any custom options
        const mergedOptions = {
            ...this.defaultOptions,
            ...timeSeriesOptions,
            ...options
        };
        
        // Create the chart
        this.charts[elementId] = new Chart(ctx, {
            type: 'line',
            data: data,
            options: mergedOptions
        });
        
        return this.charts[elementId];
    }
    
    /**
     * Create a financial metrics dashboard card chart (small chart)
     * 
     * @param {string} elementId - The ID of the canvas element
     * @param {object} data - Chart data object with labels and datasets
     * @param {string} type - Chart type ('line', 'bar', etc.)
     * @returns {Chart} The created chart instance
     */
    createCardChart(elementId, data, type = 'line') {
        const canvas = document.getElementById(elementId);
        if (!canvas) {
            console.error(`Canvas element with ID '${elementId}' not found!`);
            return null;
        }
        
        const ctx = canvas.getContext('2d');
        
        // Card chart specific options - minimal and clean
        const cardOptions = {
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    enabled: true,
                    displayColors: false,
                    backgroundColor: 'rgba(26, 60, 110, 0.8)',
                    titleFont: {
                        size: 12
                    },
                    bodyFont: {
                        size: 11
                    },
                    padding: 6
                }
            },
            scales: {
                x: {
                    display: false
                },
                y: {
                    display: false
                }
            },
            elements: {
                line: {
                    tension: 0.4,
                    borderWidth: 2
                },
                point: {
                    radius: 0,
                    hitRadius: 5,
                    hoverRadius: 4
                }
            }
        };
        
        // Create the chart
        this.charts[elementId] = new Chart(ctx, {
            type: type,
            data: data,
            options: {
                ...this.defaultOptions,
                ...cardOptions
            }
        });
        
        return this.charts[elementId];
    }
    
    /**
     * Create a anomaly distribution chart (pie or doughnut)
     * 
     * @param {string} elementId - The ID of the canvas element
     * @param {object} data - Chart data object
     * @param {string} type - Chart type ('pie' or 'doughnut')
     * @returns {Chart} The created chart instance
     */
    createDistributionChart(elementId, data, type = 'doughnut') {
        const canvas = document.getElementById(elementId);
        if (!canvas) {
            console.error(`Canvas element with ID '${elementId}' not found!`);
            return null;
        }
        
        const ctx = canvas.getContext('2d');
        
        // Distribution chart specific options
        const distributionOptions = {
            plugins: {
                legend: {
                    position: 'right'
                }
            },
            cutout: type === 'doughnut' ? '60%' : 0
        };
        
        // Create the chart
        this.charts[elementId] = new Chart(ctx, {
            type: type,
            data: data,
            options: {
                ...this.defaultOptions,
                ...distributionOptions
            }
        });
        
        return this.charts[elementId];
    }
    
    /**
     * Create a comparison chart for algorithm performance
     * 
     * @param {string} elementId - The ID of the canvas element
     * @param {object} data - Chart data object
     * @returns {Chart} The created chart instance
     */
    createComparisonChart(elementId, data) {
        const canvas = document.getElementById(elementId);
        if (!canvas) {
            console.error(`Canvas element with ID '${elementId}' not found!`);
            return null;
        }
        
        const ctx = canvas.getContext('2d');
        
        // Comparison chart specific options
        const comparisonOptions = {
            scales: {
                x: {
                    grid: {
                        display: false
                    }
                },
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                }
            }
        };
        
        // Create the chart
        this.charts[elementId] = new Chart(ctx, {
            type: 'bar',
            data: data,
            options: {
                ...this.defaultOptions,
                ...comparisonOptions
            }
        });
        
        return this.charts[elementId];
    }
    
    /**
     * Update an existing chart with new data
     * 
     * @param {string} chartId - The ID of the chart to update
     * @param {object} newData - New data for the chart
     */
    updateChart(chartId, newData) {
        if (!this.charts[chartId]) {
            console.error(`Chart with ID '${chartId}' not found!`);
            return;
        }
        
        const chart = this.charts[chartId];
        chart.data = newData;
        chart.update();
    }
    
    /**
     * Destroy a chart instance
     * 
     * @param {string} chartId - The ID of the chart to destroy
     */
    destroyChart(chartId) {
        if (!this.charts[chartId]) {
            console.error(`Chart with ID '${chartId}' not found!`);
            return;
        }
        
        this.charts[chartId].destroy();
        delete this.charts[chartId];
    }
    
    /**
     * Creates a dashboard overview chart with sample data
     * 
     * @param {string} elementId - The ID of the canvas element
     */
    createDashboardOverview(elementId) {
        const canvas = document.getElementById(elementId);
        if (!canvas) {
            console.error(`Canvas element with ID '${elementId}' not found!`);
            return null;
        }
        
        // Sample data for dashboard overview
        const labels = Array.from({length: 30}, (_, i) => {
            const date = new Date();
            date.setDate(date.getDate() - 29 + i);
            return date;
        });
        
        const normalData = Array.from({length: 30}, () => 
            Math.random() * 50 + 100
        );
        
        // Add some anomalies
        const anomalyIndices = [5, 12, 18, 25];
        const anomalyData = Array(30).fill(null);
        
        anomalyIndices.forEach(idx => {
            anomalyData[idx] = normalData[idx] + (Math.random() > 0.5 ? 30 : -30);
            normalData[idx] = null;
        });
        
        const data = {
            labels: labels,
            datasets: [
                {
                    label: 'Stock Price',
                    data: normalData,
                    borderColor: this.colorPalette.secondary,
                    backgroundColor: 'rgba(66, 135, 245, 0.1)',
                    fill: true,
                    tension: 0.4
                },
                {
                    label: 'Anomalies',
                    data: anomalyData,
                    borderColor: this.colorPalette.danger,
                    backgroundColor: this.colorPalette.danger,
                    pointRadius: 6,
                    pointHoverRadius: 8
                }
            ]
        };
        
        return this.createTimeSeriesChart(elementId, data);
    }
}

// Initialize charts when the DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.financeCharts = new FinanceCharts();
});
