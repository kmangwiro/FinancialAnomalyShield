import os
import logging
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


# Import utility functions
from utils import (
    allowed_file,
    process_uploaded_file,
    detect_anomalies_isolation_forest,
    detect_anomalies_one_class_svm,
    generate_chart_data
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
        
        # If user does not select file, browser also submits an empty part without filename
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
        
        if file and allowed_file(file.filename, app.config["ALLOWED_EXTENSIONS"]):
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
                
                flash('File successfully uploaded and processed', 'success')
                return redirect(url_for('analyze', file_id=session_id))
            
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
    processed_path = os.path.join(app.config['UPLOAD_FOLDER'], f"processed_{file_id}.csv")
    
    if not os.path.exists(processed_path):
        flash('File not found. Please upload again.', 'danger')
        return redirect(url_for('upload'))
    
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
    return render_template('analyze.html', file_id=file_id)


@app.route('/about')
def about():
    """Render the about page."""
    return render_template('about.html')


@app.route('/api/sample_data')
def sample_data():
    """Return sample data for dashboard demo."""
    # Generate sample time series data with anomalies
    np.random.seed(42)
    dates = pd.date_range(start='2022-01-01', periods=100, freq='D')
    values = np.random.normal(loc=100, scale=10, size=100)
    
    # Add some anomalies
    anomaly_indices = [10, 25, 40, 70, 85]
    for idx in anomaly_indices:
        values[idx] += np.random.choice([-40, 40])
    
    # Create a Series with date index
    data = pd.Series(values, index=dates)
    
    # Return as JSON
    return jsonify({
        'dates': data.index.strftime('%Y-%m-%d').tolist(),
        'values': data.values.tolist(),
        'anomalies': anomaly_indices
    })

# Helper function for Jinja templates to get current time
@app.context_processor
def utility_processor():
    def now():
        return datetime.now()
    return dict(now=now)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
