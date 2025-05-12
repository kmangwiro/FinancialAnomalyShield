from app import db


class Dataset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(128), nullable=False)
    upload_date = db.Column(db.DateTime, nullable=False)
    processed_path = db.Column(db.String(256), nullable=True)
    result_path = db.Column(db.String(256), nullable=True)
    
    def __repr__(self):
        return f'<Dataset {self.filename}>'


class AnomalyResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey('dataset.id'), nullable=False)
    algorithm = db.Column(db.String(64), nullable=False)
    contamination = db.Column(db.Float, nullable=False)
    anomaly_count = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False)
    
    def __repr__(self):
        return f'<AnomalyResult {self.id} - {self.algorithm}>'
