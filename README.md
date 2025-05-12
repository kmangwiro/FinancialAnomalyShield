# FinDetect: Financial Anomaly Detection System

![FinDetect Logo](generated-icon.png)

## Overview

FinDetect is a robust web-based application designed for detecting anomalies in financial time series data. Leveraging state-of-the-art machine learning algorithms, including Isolation Forest and One-Class SVM, the platform enables real-time analysis, visualization, and prediction of anomalous patterns in financial datasets.

This document provides a comprehensive guide to the system architecture, core functionality, and technical implementation details.

## Project Objectives

1. **Machine Learning Models**: Development of advanced machine learning models capable of detecting anomalies in financial time series data, focusing on irregularities that could indicate fraud, errors, market changes, or system failures.

2. **Advanced Algorithms**: Enhancement of financial anomaly detection through the utilization of Isolation Forest and One-Class Support Vector Machine (SVM) algorithms, improving detection accuracy and robustness across different datasets.

3. **Real-Time Analysis**: Enabling real-time anomaly detection in financial datasets by integrating the trained machine learning models into a web-based application that immediately analyzes uploaded data and presents results with minimal delay.

4. **Visual Representation**: Providing comprehensive graphical representations of detected anomalies, using interactive charts and graphs to make it easier for users to interpret patterns and understand identified irregularities in their financial data.

5. **Web Application**: Creation of a user-friendly web-based application that enables seamless anomaly detection in financial data, offering an intuitive interface for users to upload data, configure analysis parameters, and visualize results effectively.

## Key Features

- Upload and process financial time series data in various formats (CSV, Excel)
- Select between multiple anomaly detection algorithms
- Adjust sensitivity parameters for optimized detection
- Interactive visualization of time series data with highlighted anomalies
- Future anomaly prediction using ARIMA statistical models
- Comprehensive analysis reports with performance metrics
- Historical analysis tracking and comparison
- Responsive, modern user interface with vertical navigation
- Database integration for persistent storage of results

## System Architecture

FinDetect is built on a robust architecture utilizing:

- **Backend**: Python Flask framework with SQLAlchemy ORM
- **Frontend**: HTML5, CSS3, JavaScript with Bootstrap 5
- **Database**: PostgreSQL for data persistence
- **Visualization**: Chart.js for interactive data visualization
- **Machine Learning**: scikit-learn library for anomaly detection algorithms
- **Statistical Analysis**: statsmodels for ARIMA forecasting

### Directory Structure

```
├── instance/               # Database instance folder
├── static/                 # Static assets
│   ├── css/                # Stylesheets
│   ├── js/                 # JavaScript files
│   └── svg/                # SVG icons and graphics
├── templates/              # HTML templates
├── uploads/                # Uploaded and processed files
├── app.py                  # Main application file
├── main.py                 # Entry point
├── models.py               # Database models
└── utils.py                # Utility functions and algorithms
```

## Installation & Setup

### Prerequisites

- Python 3.8+
- PostgreSQL 12+
- Required Python packages (see requirements below)

### Environment Setup

1. Clone the repository:
   ```
   git clone https://github.com/yourusername/findetect.git
   cd findetect
   ```

2. Install required dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Set environment variables:
   ```
   export DATABASE_URL=postgresql://username:password@localhost/findetect
   ```

4. Initialize the database:
   ```
   flask db init
   flask db migrate
   flask db upgrade
   ```

5. Start the application:
   ```
   gunicorn --bind 0.0.0.0:5000 main:app
   ```

### Required Dependencies

- Flask
- Flask-SQLAlchemy
- psycopg2-binary
- scikit-learn
- numpy
- pandas
- statsmodels
- gunicorn
- Werkzeug

## User Guide

### Data Upload

1. Navigate to the "Upload Data" section
2. Select a financial time series data file (CSV format recommended)
3. Add an optional description for the dataset
4. Submit the file for processing

### Configuring Analysis

1. Choose the anomaly detection algorithm (Isolation Forest or One-Class SVM)
2. Adjust sensitivity parameters (contamination or nu) to control detection sensitivity
3. Select time-frame and other configuration options
4. Click "Analyze Data" to start processing

### Interpreting Results

The results page displays:

1. A time series chart with highlighted anomalies
2. Statistical summary of detected anomalies
3. Performance metrics of the algorithm used
4. Forecast of potential future anomalies
5. Options to download results or share analysis

### Viewing History

Access previous analyses through:

1. Navigate to "Analysis History"
2. Browse historical results by date or dataset
3. Compare multiple analyses
4. Re-analyze historical data with different parameters

## Appendix A: Technical Details

### Database Schema

The application uses three main database models:

1. **Dataset**: Stores information about uploaded datasets
   - Primary key: id (Integer)
   - filename (String): Original file name
   - upload_date (DateTime): When the file was uploaded
   - processed_path (String): Path to processed CSV file
   - result_path (String): Path to results CSV file
   - description (String): Optional dataset description

2. **AnomalyResult**: Records results from anomaly detection algorithms
   - Primary key: id (Integer)
   - dataset_id (ForeignKey): Reference to Dataset
   - algorithm (String): Algorithm used
   - contamination (Float): Sensitivity parameter
   - anomaly_count (Integer): Number of anomalies detected
   - total_points (Integer): Total data points
   - execution_time (Float): Processing time in seconds
   - created_at (DateTime): When analysis was performed
   - chart_data (Text): JSON string of chart data

3. **Anomaly**: Stores individual anomaly data points
   - Primary key: id (Integer)
   - result_id (ForeignKey): Reference to AnomalyResult
   - timestamp (DateTime): When anomaly occurred (if available)
   - index_position (Integer): Position in the dataset
   - value (Float): The anomalous value
   - anomaly_score (Float): Score indicating anomaly severity

### Algorithm Parameters

#### Isolation Forest
- **contamination**: Proportion of outliers in the dataset (default: 0.05)
- **random_state**: Controls random number generation for reproducibility (default: 42)
- **n_estimators**: Number of base estimators in the ensemble (default: 100)

#### One-Class SVM
- **nu**: An upper bound on the fraction of training errors (default: 0.05)
- **kernel**: Specifies the kernel type (default: 'rbf')
- **gamma**: Kernel coefficient (default: 'scale')

### Time Series Forecasting

ARIMA (AutoRegressive Integrated Moving Average) model is used for forecasting future values:
- **order**: ARIMA parameters (p,d,q) - default: (5,1,0)
- **forecast_periods**: Number of periods to forecast (default: 30)

## Appendix B: Code Snippets and Algorithms

### Isolation Forest Implementation

```python
def detect_anomalies_isolation_forest(df, contamination=0.05):
    """
    Detect anomalies using Isolation Forest algorithm.
    
    Args:
        df: pandas DataFrame with time series data
        contamination: proportion of outliers in the data
    
    Returns:
        DataFrame with anomaly scores, list of anomalies, and performance metrics
    """
    start_time = time.time()
    
    # Extract numeric features for anomaly detection
    numeric_features = df.select_dtypes(include=['number'])
    
    # Standardize the features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(numeric_features)
    
    # Train Isolation Forest
    model = IsolationForest(
        contamination=contamination,
        random_state=42,
        n_estimators=100
    )
    
    # Fit and predict
    model.fit(X_scaled)
    anomaly_scores = model.decision_function(X_scaled)
    anomaly_labels = model.predict(X_scaled)
    
    # Create results DataFrame
    result_df = df.copy()
    result_df['anomaly_score'] = anomaly_scores
    result_df['is_anomaly'] = anomaly_labels == -1  # -1 for anomalies, 1 for normal
    
    # Get anomalies
    anomalies = result_df[result_df['is_anomaly']].index.tolist()
    
    # Calculate performance metrics
    elapsed_time = time.time() - start_time
    performance = {
        'algorithm': 'Isolation Forest',
        'contamination': contamination,
        'anomaly_count': len(anomalies),
        'total_points': len(df),
        'execution_time': elapsed_time
    }
    
    return result_df, anomalies, performance
```

### Future Anomaly Prediction

```python
def predict_future_anomalies(result_df, forecast_periods=30):
    """
    Predict future values and potential anomalies based on historical data.
    
    Args:
        result_df: pandas DataFrame with time series data and anomaly indicators
        forecast_periods: Number of periods to forecast
    
    Returns:
        DataFrame with forecasted values and predicted anomalies
    """
    try:
        # Get the first numeric column as the value column
        numeric_cols = result_df.select_dtypes(include=['number']).columns
        value_col = numeric_cols[0]
        
        # Try to find a more meaningful column if available
        for col in ['close', 'price', 'value']:
            if col in result_df.columns or col.capitalize() in result_df.columns:
                value_col = col if col in result_df.columns else col.capitalize()
                break
        
        # Extract time series
        time_series = result_df[value_col]
        
        # Create forecast index
        if isinstance(result_df.index, pd.DatetimeIndex):
            # If we have datetime index, extend it
            last_date = result_df.index[-1]
            freq = pd.infer_freq(result_df.index)
            if freq is None:
                # Try to estimate frequency
                if len(result_df) >= 2:
                    freq = (result_df.index[1] - result_df.index[0])
                else:
                    freq = pd.Timedelta(days=1)
            
            forecast_index = pd.date_range(
                start=last_date + freq, 
                periods=forecast_periods, 
                freq=freq
            )
        else:
            # For non-datetime index, use integers
            last_idx = len(result_df)
            forecast_index = range(last_idx, last_idx + forecast_periods)
        
        # Fit ARIMA model
        model = ARIMA(time_series, order=(5,1,0))
        model_fit = model.fit()
        
        # Forecast future values
        forecast = model_fit.forecast(steps=forecast_periods)
        
        # Create forecast DataFrame
        forecast_df = pd.DataFrame(index=forecast_index)
        forecast_df[value_col] = forecast
        
        # Calculate anomaly threshold based on historical data
        # Use 3 sigma (standard deviations) from the mean
        mean_val = time_series.mean()
        std_val = time_series.std()
        lower_threshold = mean_val - 3 * std_val
        upper_threshold = mean_val + 3 * std_val
        
        # Predict anomalies in forecast
        forecast_df['is_anomaly'] = (forecast_df[value_col] < lower_threshold) | (forecast_df[value_col] > upper_threshold)
        forecast_df['is_forecast'] = True
        
        # Add other necessary columns
        forecast_df['anomaly_score'] = forecast_df[value_col].apply(lambda x: abs((x - mean_val) / std_val) if std_val > 0 else 0)
        
        return forecast_df
    
    except Exception as e:
        print(f"Error in forecast: {str(e)}")
        # Return empty DataFrame with same structure if forecasting fails
        forecast_df = pd.DataFrame(index=forecast_index)
        forecast_df[value_col] = np.nan
        forecast_df['is_anomaly'] = False
        forecast_df['is_forecast'] = True
        forecast_df['anomaly_score'] = 0
        return forecast_df
```

## Appendix C: Data Dictionaries

### Input Data Format

The system accepts CSV files with the following structure:
- At least one numeric column representing the financial value (e.g., price, amount)
- Optional datetime column (will be used as index if available)
- Additional metadata columns (optional)

Example CSV format:
```
date,price,volume,metadata
2025-01-01,105.25,10000,regular
2025-01-02,106.75,12000,regular
2025-01-03,107.25,9500,regular
2025-01-04,150.00,30000,dividend
```

### Output Data Format

The analysis results are stored in the following format:
- Original data columns
- anomaly_score: Numerical score indicating deviation from normal patterns
- is_anomaly: Boolean flag (True for anomalous points)
- is_forecast: Boolean flag for forecasted values (when applicable)

Example output:
```
date,price,volume,metadata,anomaly_score,is_anomaly,is_forecast
2025-01-01,105.25,10000,regular,0.12,False,False
2025-01-02,106.75,12000,regular,0.08,False,False
2025-01-03,107.25,9500,regular,0.15,False,False
2025-01-04,150.00,30000,dividend,0.89,True,False
2025-01-05,108.50,11000,regular,0.10,False,False
```

### Chart Data Format

Chart visualization data is structured as JSON with the following components:
- labels: Time or index labels for the x-axis
- datasets: Multiple data series including:
  - mainData: Original financial time series
  - normalPoints: Non-anomalous data points
  - anomalyPoints: Detected anomalies
  - forecastPoints: Predicted future values
  - forecastAnomalyPoints: Predicted future anomalies

## Contributors

FinDetect was developed by a team of experts in machine learning, financial analysis, and web development.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

---

© 2025 FinDetect. All rights reserved.