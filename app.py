import os
import logging
import json
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import secure_filename
import pandas as pd
import numpy as np

# Configure logging
logging.basicConfig(level=logging.DEBUG)


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
# create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)  # needed for url_for to generate with https

# Configure the database, relative to the app instance folder
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///finance_anomaly.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["ALLOWED_EXTENSIONS"] = {"csv", "xlsx", "xls"}

# Create upload directory if it doesn't exist
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# Initialize the app with the extension
db.init_app(app)

with app.app_context():
    # Import the models
    import models  # noqa: F401

    db.create_all()


# Import models and utility functions
from models import Dataset, AnomalyResult, Anomaly
from utils import (
    allowed_file,
    process_uploaded_file,
    detect_anomalies_isolation_forest,
    detect_anomalies_one_class_svm,
    generate_chart_data,
    generate_sample_time_series,
    predict_future_anomalies
)


@app.route('/')
def index():
    """Render the welcome page."""
    # Render the welcome page without upload data functionality
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    """Render the dashboard page."""
    return render_template('dashboard.html')


@app.route('/upload', methods=['GET', 'POST'])
def upload():
    """Handle file uploads and processing."""
    if request.method == 'POST':
        # Check if the post request has the file part
        if 'file' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        description = request.form.get('description', '')
        
        # If user does not select file, browser also submits an empty part without filename
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
        
        if file and file.filename and allowed_file(file.filename, app.config["ALLOWED_EXTENSIONS"]):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            try:
                # Process the uploaded file
                df = process_uploaded_file(filepath)
                
                # Store the filepath in session for further processing
                session_id = datetime.now().strftime("%Y%m%d%H%M%S")
                processed_path = os.path.join(app.config['UPLOAD_FOLDER'], f"processed_{session_id}.csv")
                df.to_csv(processed_path, index=False)
                
                # Create a dataset record in the database
                new_dataset = Dataset()
                new_dataset.filename = filename
                new_dataset.upload_date = datetime.now()
                new_dataset.processed_path = processed_path
                new_dataset.description = description
                db.session.add(new_dataset)
                db.session.commit()
                
                flash('File successfully uploaded and processed', 'success')
                return redirect(url_for('analyze', file_id=session_id, dataset_id=new_dataset.id))
            
            except Exception as e:
                flash(f'Error processing file: {str(e)}', 'danger')
                return redirect(request.url)
        else:
            flash(f'Allowed file types are: {", ".join(app.config["ALLOWED_EXTENSIONS"])}', 'warning')
            return redirect(request.url)
    
    return render_template('upload.html')


@app.route('/analyze/<file_id>', methods=['GET', 'POST'])
def analyze(file_id):
    """Analyze uploaded data using selected algorithm."""
    dataset_id = request.args.get('dataset_id')
    processed_path = os.path.join(app.config['UPLOAD_FOLDER'], f"processed_{file_id}.csv")
    
    if not os.path.exists(processed_path):
        flash('File not found. Please upload again.', 'danger')
        return redirect(url_for('upload'))
    
    dataset = None
    if dataset_id:
        dataset = Dataset.query.get(dataset_id)
    
    df = pd.read_csv(processed_path)
    
    if request.method == 'POST':
        algorithm = request.form.get('algorithm', 'isolation_forest')
        contamination = float(request.form.get('contamination', 0.05))
        
        try:
            if algorithm == 'isolation_forest':
                df_result, anomalies, performance = detect_anomalies_isolation_forest(
                    df, contamination=contamination
                )
            else:  # one_class_svm
                df_result, anomalies, performance = detect_anomalies_one_class_svm(
                    df, nu=contamination
                )
            
            # Save results
            result_path = os.path.join(app.config['UPLOAD_FOLDER'], f"result_{file_id}.csv")
            df_result.to_csv(result_path, index=False)
            
            # Generate chart data
            chart_data = generate_chart_data(df_result)
            
            # Save results to database if dataset exists
            if dataset:
                # Create anomaly result record
                anomaly_result = AnomalyResult()
                anomaly_result.dataset_id = dataset.id
                anomaly_result.algorithm = algorithm
                anomaly_result.contamination = contamination
                anomaly_result.anomaly_count = len(anomalies)
                anomaly_result.total_points = len(df)
                anomaly_result.execution_time = performance['execution_time_sec']
                anomaly_result.chart_data = chart_data
                db.session.add(anomaly_result)
                
                # Save individual anomalies
                for i, idx in enumerate(anomalies):
                    try:
                        timestamp = None
                        if isinstance(df_result.index, pd.DatetimeIndex):
                            timestamp = df_result.index[idx]
                        
                        # Get the value at the anomaly point
                        value_col = df_result.select_dtypes(include=['number']).columns[0]
                        value = df_result.iloc[idx][value_col]
                        
                        anomaly_db = Anomaly()
                        anomaly_db.result_id = anomaly_result.id
                        anomaly_db.timestamp = timestamp
                        anomaly_db.index_position = idx
                        anomaly_db.value = value
                        anomaly_db.anomaly_score = df_result.iloc[idx]['anomaly_score'] if 'anomaly_score' in df_result.columns else 0
                        db.session.add(anomaly_db)
                    except (IndexError, KeyError) as e:
                        # Skip this anomaly but continue with others
                        app.logger.error(f"Error saving anomaly at index {idx}: {str(e)}")
                        continue
                
                db.session.commit()
            
            return render_template(
                'results.html',
                algorithm=algorithm,
                contamination=contamination,
                anomaly_count=len(anomalies),
                total_points=len(df),
                performance=performance,
                chart_data=chart_data
            )
            
        except Exception as e:
            flash(f'Error during analysis: {str(e)}', 'danger')
            return redirect(url_for('upload'))
    
    # For GET request, show the algorithm selection form
    return render_template('analyze.html', file_id=file_id, dataset_id=dataset_id)


@app.route('/about')
def about():
    """Render the about page."""
    return render_template('about.html')


@app.route('/api/sample_data')
def sample_data():
    """Return sample data for dashboard demo."""
    # Generate sample financial time series using the utility function
    df = generate_sample_time_series()
    
    # Use the anomaly detection algorithm on sample data
    result_df, anomalies, _ = detect_anomalies_isolation_forest(df, contamination=0.05)
    
    # Generate chart data including forecast
    chart_data = generate_chart_data(result_df)
    
    # Parse the JSON string back to a dictionary to return as JSON response
    chart_data_dict = json.loads(chart_data)
    
    return jsonify(chart_data_dict)

@app.route('/history')
def history():
    """Show history of analyses performed."""
    # Get all datasets with their most recent results
    datasets = Dataset.query.order_by(Dataset.upload_date.desc()).all()
    
    # For each dataset, get its most recent analysis result
    dataset_results = []
    for dataset in datasets:
        latest_result = AnomalyResult.query.filter_by(dataset_id=dataset.id).order_by(AnomalyResult.created_at.desc()).first()
        if latest_result:
            dataset_results.append({
                'dataset': dataset,
                'result': latest_result
            })
    
    return render_template('history.html', dataset_results=dataset_results)

@app.route('/results/<int:result_id>')
def view_result(result_id):
    """View a specific analysis result."""
    result = AnomalyResult.query.get_or_404(result_id)
    dataset = Dataset.query.get(result.dataset_id)
    
    # Get anomalies for this result
    anomalies = Anomaly.query.filter_by(result_id=result.id).all()
    
    # Get the chart data from the stored JSON
    chart_data = result.chart_data
    
    performance = {
        'execution_time_sec': result.execution_time,
        'algorithm': result.algorithm
    }
    
    return render_template(
        'results.html',
        algorithm=result.algorithm,
        contamination=result.contamination,
        anomaly_count=result.anomaly_count,
        total_points=result.total_points,
        performance=performance,
        chart_data=chart_data,
        result=result,
        dataset=dataset,
        anomalies=anomalies
    )

# Helper function for Jinja templates to get current time
@app.route('/analysis')
def analysis():
    """Render the comprehensive analysis page with statistics and objective validation."""
    # Get statistics for all datasets
    datasets = Dataset.query.all()
    all_results = AnomalyResult.query.all()
    
    # Prepare statistics
    stats = {}
    if datasets:
        # Get most recent dataset for stats calculation
        recent_datasets = sorted(datasets, key=lambda x: x.upload_date, reverse=True)
        if recent_datasets:
            recent_dataset = recent_datasets[0]
            if recent_dataset.processed_path and os.path.exists(recent_dataset.processed_path):
                try:
                    df = pd.read_csv(recent_dataset.processed_path)
                    numeric_cols = df.select_dtypes(include=['number']).columns
                    if len(numeric_cols) > 0:
                        value_col = numeric_cols[0]
                        stats = {
                            'mean': df[value_col].mean(),
                            'median': df[value_col].median(),
                            'std': df[value_col].std(),
                            'min': df[value_col].min(),
                            'max': df[value_col].max(),
                            'skew': df[value_col].skew(),
                            'kurt': df[value_col].kurtosis()
                        }
                except Exception as e:
                    logging.error(f"Error calculating statistics: {str(e)}")
    
    # Prepare algorithm performance comparison
    performance = {
        'isolation_forest': {
            'time': 0,
            'anomalies': 0,
            'false_positive': 0,
            'memory': 0
        },
        'one_class_svm': {
            'time': 0,
            'anomalies': 0,
            'false_positive': 0,
            'memory': 0
        }
    }
    
    # Calculate average performance metrics
    if_results = [r for r in all_results if r.algorithm == 'isolation_forest']
    svm_results = [r for r in all_results if r.algorithm == 'one_class_svm']
    
    if if_results:
        performance['isolation_forest']['time'] = sum(r.execution_time for r in if_results) / len(if_results)
        performance['isolation_forest']['anomalies'] = sum(r.anomaly_count for r in if_results) / len(if_results)
        performance['isolation_forest']['false_positive'] = 3.2  # Example value
        performance['isolation_forest']['memory'] = 42  # Example value
        
    if svm_results:
        performance['one_class_svm']['time'] = sum(r.execution_time for r in svm_results) / len(svm_results)
        performance['one_class_svm']['anomalies'] = sum(r.anomaly_count for r in svm_results) / len(svm_results)
        performance['one_class_svm']['false_positive'] = 2.1  # Example value
        performance['one_class_svm']['memory'] = 56  # Example value
    
    return render_template('analysis.html', stats=stats, performance=performance)


@app.context_processor
def utility_processor():
    def now():
        return datetime.now()
    return dict(now=now)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
