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


def generate_chart_data(result_df):
    """Generate data for Chart.js visualization from results DataFrame."""
    # If DataFrame has a DatetimeIndex, convert to string format
    if isinstance(result_df.index, pd.DatetimeIndex):
        labels = result_df.index.strftime('%Y-%m-%d').tolist()
    else:
        labels = [str(x) for x in range(len(result_df))]
    
    # Get the main value column (first numeric column)
    numeric_cols = result_df.select_dtypes(include=['number']).columns
    value_col = numeric_cols[0]  # Use the first numeric column by default
    
    # If 'close', 'price', or 'value' are in columns, use one of those instead
    for col in ['close', 'price', 'value']:
        if col in result_df.columns or col.capitalize() in result_df.columns:
            value_col = col if col in result_df.columns else col.capitalize()
            break
    
    # Get values and anomaly indicators
    values = result_df[value_col].tolist()
    is_anomaly = result_df['is_anomaly'].tolist()
    
    # Create separate datasets for normal and anomaly points
    normal_points = []
    anomaly_points = []
    
    for i, (val, anomaly) in enumerate(zip(values, is_anomaly)):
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
