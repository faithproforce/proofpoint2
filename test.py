# quick_test.py - Test the aggregation
import sys
import os
sys.path.append('src')

from anomaly import AnomalyDetector
import pandas as pd

def test_aggregation():
    # Create test data with multiple anomalies for same merchant
    test_data = []
    
    # Rule 2: Repeated small credits (same merchant, same day)
    for i in range(4):
        test_data.append({
            'Transaction_Date': '20-Jan-25',
            'Value_Date': '20-Jan-25',
            'Channel': 'POS',
            'Details': f'Small Credit {i+1}',
            'Credit': 50000,
            'Debit': 0,
            'Balance': 150000 + (i * 50000),
            'Label': 'Transfer',
            'Merchant/Beneficiary': 'Test Merchant'
        })
    
    # Rule 3: High frequency (same merchant, same day, different amounts)
    for i in range(4):
        test_data.append({
            'Transaction_Date': '20-Jan-25',
            'Value_Date': '20-Jan-25', 
            'Channel': 'ATM',
            'Details': f'High Freq {i+1}',
            'Credit': 0,
            'Debit': 20000 + (i * 5000),
            'Balance': 80000 - (i * 20000),
            'Label': 'Transfer',
            'Merchant/Beneficiary': 'Test Merchant'
        })
    
    df = pd.DataFrame(test_data)
    detector = AnomalyDetector(df)
    anomalies = detector.detect_all_anomalies()
    
    print(f"Found {len(anomalies)} anomaly groups:")
    for anomaly in anomalies:
        print(f"  - {anomaly['category']} | {anomaly['merchant']} | {anomaly['anomaly_type']}")
        print(f"    Amount: ₦{anomaly['total_amount']:,.2f}, Transactions: {anomaly['transaction_count']}")
        print(f"    Explanation: {anomaly['explanation']}")

if __name__ == "__main__":
    test_aggregation()