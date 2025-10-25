import os
import pandas as pd
from datetime import datetime

def save_uploaded_file(file):
    """Save uploaded file and return file path"""
    if not os.path.exists('uploads'):
        os.makedirs('uploads')
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"statement_{timestamp}.pdf"
    filepath = os.path.join('uploads', filename)
    file.save(filepath)
    return filepath

def save_processed_data(df, filename):
    """Save processed DataFrame"""
    if not os.path.exists('processed'):
        os.makedirs('processed')
    
    filepath = os.path.join('processed', filename)
    df.to_csv(filepath, index=False)
    return filepath

def load_processed_data(filename):
    """Load processed DataFrame"""
    filepath = os.path.join('processed', filename)
    return pd.read_csv(filepath)