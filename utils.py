import os
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
import json
import time


def allowed_file(filename, allowed_extensions):
    """Check if the file has an allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def process_uploaded_file(filepath):
    """Process the uploaded file and return a pandas DataFrame."""
    if filepath.endswith('.csv'):
        df = pd.read_csv(filepath)
    elif filepath.endswith(('.xlsx', '.xls')):
        df = pd.read_excel(filepath)
    else:
        raise ValueError("Unsupported file format")
    
    # Basic data cleaning
    df = df.dropna()
    
    # Ensure there's at least one numeric column for time series analysis
    numeric_cols = df.select_dtypes(include=['number']).columns
    if len(numeric_cols) == 0:
        raise ValueError("No numeric columns found for analysis")
    
    # If there's a date column, set it as index
    date_cols = [col for col in df.columns if 'date' in col.lower() or 'time' in col.lower()]
    if date_cols:
        try:
            df[date_cols[0]] = pd.to_datetime(df[date_cols[0]])
            df = df.set_index(date_cols[0])
        except:
            # If conversion fails, keep the original format
            pass
    
    return df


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
    
    # Get numeric features
    numeric_features = df.select_dtypes(include=['number'])
    
    # Standardize the features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(numeric_features)
    
    # Train Isolation Forest
    # Make sure contamination is the right type
    if contamination == 'auto':
        use_contamination = 'auto'
    else:
        use_contamination = float(contamination)
        
    model = IsolationForest(
        contamination=use_contamination,  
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
        'execution_time_sec': elapsed_time,
        'anomaly_count': len(anomalies),
        'total_points': len(df)
    }
    
    return result_df, anomalies, performance


def detect_anomalies_one_class_svm(df, nu=0.05):
    """
    Detect anomalies using One-Class SVM algorithm.
    
    Args:
        df: pandas DataFrame with time series data
        nu: an upper bound on the fraction of training errors (anomalies)
    
    Returns:
        DataFrame with anomaly labels, list of anomalies, and performance metrics
    """
    start_time = time.time()
    
    # Get numeric features
    numeric_features = df.select_dtypes(include=['number'])
    
    # Standardize the features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(numeric_features)
    
    # Train One-Class SVM
    model = OneClassSVM(
        nu=nu,
        kernel='rbf',
        gamma='scale'
    )
    
    # Fit and predict
    model.fit(X_scaled)
    anomaly_labels = model.predict(X_scaled)
    
    # For One-Class SVM, we can calculate a rough "score" based on the decision function
    anomaly_scores = model.decision_function(X_scaled)
    
    # Create results DataFrame
    result_df = df.copy()
    result_df['anomaly_score'] = anomaly_scores
    result_df['is_anomaly'] = anomaly_labels == -1  # -1 for anomalies, 1 for normal
    
    # Get anomalies
    anomalies = result_df[result_df['is_anomaly']].index.tolist()
    
    # Calculate performance metrics
    elapsed_time = time.time() - start_time
    performance = {
        'algorithm': 'One-Class SVM',
        'nu': nu,
        'execution_time_sec': elapsed_time,
        'anomaly_count': len(anomalies),
        'total_points': len(df)
    }
    
    return result_df, anomalies, performance


def predict_future_anomalies(result_df, forecast_periods=30):
    """
    Predict future values and potential anomalies based on historical data.
    
    Args:
        result_df: pandas DataFrame with time series data and anomaly indicators
        forecast_periods: Number of periods to forecast
    
    Returns:
        DataFrame with forecasted values and predicted anomalies
    """
    from statsmodels.tsa.arima.model import ARIMA
    from scipy import stats
    
    # Get the main value column (first numeric column)
    numeric_cols = result_df.select_dtypes(include=['number']).columns
    value_col = numeric_cols[0]  # Use the first numeric column by default
    
    # If 'close', 'price', or 'value' are in columns, use one of those instead
    for col in ['close', 'price', 'value']:
        if col in result_df.columns or col.capitalize() in result_df.columns:
            value_col = col if col in result_df.columns else col.capitalize()
            break
            
    # Get the time series data
    time_series = result_df[value_col]
    
    # Check if we have a datetime index
    has_date_index = isinstance(result_df.index, pd.DatetimeIndex)
    
    # Create forecast index
    if has_date_index:
        # If we have a date index, forecast with appropriate frequency
        last_date = result_df.index[-1]
        freq = pd.infer_freq(result_df.index)
        if freq is None:
            # If frequency can't be inferred, assume daily
            freq = 'D'
        forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=freq)[1:]
    else:
        # Otherwise use numeric index
        last_idx = len(result_df)
        forecast_index = range(last_idx, last_idx + forecast_periods)
    
    try:
        # Use a simpler forecasting approach instead of ARIMA
        # Calculate forecasts using either simple growth or average of last values
        window_size = min(10, len(time_series) // 2) if len(time_series) > 4 else 2
        if window_size < 1:
            window_size = 1
            
        # Get the last few values
        last_values = time_series.iloc[-window_size:].values
        
        # Generate forecasts using either simple growth or average of last values
        forecasts = []
        if len(last_values) >= 2:
            # Calculate average growth
            growth_rates = []
            for i in range(1, len(last_values)):
                if last_values[i-1] != 0:  # Avoid division by zero
                    growth_rates.append(last_values[i] / last_values[i-1])
            
            if growth_rates:
                avg_growth = sum(growth_rates) / len(growth_rates)
                if 0.8 < avg_growth < 1.2:  # Use growth only if it's reasonable
                    last_value = last_values[-1]
                    for _ in range(forecast_periods):
                        next_value = last_value * avg_growth
                        forecasts.append(next_value)
                        last_value = next_value
                else:
                    # If growth is extreme, use average instead
                    avg_value = sum(last_values) / len(last_values)
                    forecasts = [avg_value] * forecast_periods
            else:
                # Fallback to average of last values
                avg_value = sum(last_values) / len(last_values)
                forecasts = [avg_value] * forecast_periods
        else:
            # If we don't have enough data, just repeat the last value
            forecasts = [last_values[-1]] * forecast_periods
        
        # Create forecast DataFrame
        forecast_df = pd.DataFrame(index=forecast_index)
        forecast_df[value_col] = forecasts
        
        # Calculate anomaly threshold based on historical data
        # Use 3 sigma (standard deviations) from the mean
        mean_val = time_series.mean()
        std_val = time_series.std()
        
        # Handle cases where std_val is zero or NaN
        if np.isnan(std_val) or std_val == 0:
            std_val = abs(mean_val * 0.1) if mean_val != 0 else 1.0  # Use 10% of mean as std if std is 0
            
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


def generate_chart_data(result_df, include_forecast=True):
    """Generate data for Chart.js visualization from results DataFrame."""
    # Create a copy to avoid modifying the original
    df = result_df.copy()
    
    # If include_forecast is True, add forecast data
    if include_forecast:
        try:
            forecast_df = predict_future_anomalies(result_df)
            # Combine with original data
            forecast_df = forecast_df.drop(columns=['is_forecast'], errors='ignore')
            # Concatenate original data with forecast
            df = pd.concat([df, forecast_df])
        except Exception as e:
            print(f"Error generating forecast: {str(e)}")
    
    # If DataFrame has a DatetimeIndex, convert to string format
    if isinstance(df.index, pd.DatetimeIndex):
        labels = [d.strftime('%Y-%m-%d') for d in df.index]
    else:
        labels = [str(x) for x in range(len(df))]
    
    # Get the main value column (first numeric column)
    numeric_cols = df.select_dtypes(include=['number']).columns
    value_col = numeric_cols[0]  # Use the first numeric column by default
    
    # If 'close', 'price', or 'value' are in columns, use one of those instead
    for col in ['close', 'price', 'value']:
        if col in df.columns or col.capitalize() in df.columns:
            value_col = col if col in df.columns else col.capitalize()
            break
    
    # Get values and anomaly indicators
    values = df[value_col].tolist()
    is_anomaly = df['is_anomaly'].tolist()
    
    # Check if we have forecast data
    has_forecast = 'is_forecast' in df.columns
    
    # Create separate datasets for normal and anomaly points
    normal_points = []
    anomaly_points = []
    forecast_points = []
    forecast_anomaly_points = []
    
    for i, (val, anomaly) in enumerate(zip(values, is_anomaly)):
        # Check if this point is from forecast
        is_forecast_point = False
        if has_forecast and i >= len(result_df):
            is_forecast_point = True  # Simplified logic - points after original data are forecast
        
        if is_forecast_point:
            # This is a forecast point
            if anomaly:
                forecast_points.append(None)
                forecast_anomaly_points.append(val)
                normal_points.append(None)
                anomaly_points.append(None)
            else:
                forecast_points.append(val)
                forecast_anomaly_points.append(None)
                normal_points.append(None)
                anomaly_points.append(None)
        else:
            # This is a historical point
            forecast_points.append(None)
            forecast_anomaly_points.append(None)
            if anomaly:
                normal_points.append(None)
                anomaly_points.append(val)
            else:
                normal_points.append(val)
                anomaly_points.append(None)
    
    # Create JSON structure for Chart.js
    chart_data = {
        'labels': labels,
        'datasets': [
            {
                'label': 'Normal Data',
                'data': normal_points,
                'borderColor': 'rgba(75, 192, 192, 1)',
                'backgroundColor': 'rgba(75, 192, 192, 0.2)',
                'borderWidth': 2,
                'pointRadius': 3,
                'pointHoverRadius': 5
            },
            {
                'label': 'Anomalies',
                'data': anomaly_points,
                'borderColor': 'rgba(255, 99, 132, 1)',
                'backgroundColor': 'rgba(255, 99, 132, 0.2)',
                'borderWidth': 2,
                'pointRadius': 6,
                'pointHoverRadius': 8
            }
        ]
    }
    
    # Add forecast data if available
    if include_forecast:
        chart_data['datasets'].extend([
            {
                'label': 'Forecasted Data',
                'data': forecast_points,
                'borderColor': 'rgba(153, 102, 255, 1)',
                'backgroundColor': 'rgba(153, 102, 255, 0.2)',
                'borderWidth': 2,
                'borderDash': [5, 5],
                'pointRadius': 2,
                'pointHoverRadius': 4
            },
            {
                'label': 'Predicted Anomalies',
                'data': forecast_anomaly_points,
                'borderColor': 'rgba(255, 159, 64, 1)',
                'backgroundColor': 'rgba(255, 159, 64, 0.2)',
                'borderWidth': 2,
                'pointRadius': 6,
                'pointHoverRadius': 8,
                'pointStyle': 'triangle'
            }
        ])
    
    return json.dumps(chart_data)


def generate_sample_time_series():
    """Generate a sample financial time series for demonstration."""
    np.random.seed(42)
    dates = pd.date_range(start='2022-01-01', periods=100, freq='D')
    
    # Create a price series with some trend and seasonality
    trend = np.linspace(100, 130, 100)  # Upward trend
    seasonality = 10 * np.sin(np.linspace(0, 6*np.pi, 100))  # Seasonal pattern
    noise = np.random.normal(0, 5, 100)  # Random noise
    
    # Combine components
    prices = trend + seasonality + noise
    
    # Add some anomalies
    anomaly_indices = [10, 25, 40, 70, 85]
    for idx in anomaly_indices:
        prices[idx] += np.random.choice([-30, 30])
    
    # Create DataFrame
    df = pd.DataFrame({
        'Date': dates,
        'Price': prices
    })
    
    return df
