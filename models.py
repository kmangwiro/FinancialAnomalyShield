from app import db
from datetime import datetime
import json


class Dataset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(128), nullable=False)
    upload_date = db.Column(db.DateTime, nullable=False, default=datetime.now)
    processed_path = db.Column(db.String(256), nullable=True)
    result_path = db.Column(db.String(256), nullable=True)
    description = db.Column(db.String(512), nullable=True)
    
    # Relationships
    results = db.relationship('AnomalyResult', backref='dataset', lazy=True, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f'<Dataset {self.filename}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'upload_date': self.upload_date.strftime('%Y-%m-%d %H:%M:%S'),
            'description': self.description
        }


class AnomalyResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey('dataset.id'), nullable=False)
    algorithm = db.Column(db.String(64), nullable=False)
    contamination = db.Column(db.Float, nullable=False)
    anomaly_count = db.Column(db.Integer, nullable=False)
    total_points = db.Column(db.Integer, nullable=False)
    execution_time = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    chart_data = db.Column(db.Text, nullable=True)  # JSON string of chart data
    
    # Relationships
    anomalies = db.relationship('Anomaly', backref='result', lazy=True, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f'<AnomalyResult {self.id} - {self.algorithm}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'dataset_id': self.dataset_id,
            'algorithm': self.algorithm,
            'contamination': self.contamination,
            'anomaly_count': self.anomaly_count,
            'total_points': self.total_points,
            'execution_time': self.execution_time,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def get_chart_data(self):
        if self.chart_data:
            return json.loads(self.chart_data)
        return None


class Anomaly(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    result_id = db.Column(db.Integer, db.ForeignKey('anomaly_result.id'), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=True)
    index_position = db.Column(db.Integer, nullable=False)
    value = db.Column(db.Float, nullable=False)
    anomaly_score = db.Column(db.Float, nullable=False)
    
    def __repr__(self):
        return f'<Anomaly {self.id} - Score: {self.anomaly_score}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'result_id': self.result_id,
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S') if self.timestamp else None,
            'index_position': self.index_position,
            'value': self.value,
            'anomaly_score': self.anomaly_score
        }
