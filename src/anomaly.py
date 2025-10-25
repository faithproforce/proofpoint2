# src/anomaly.py - Fixed grouping logic
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

class AnomalyDetector:
    def __init__(self, df):
        """
        Initialize anomaly detector with transaction data
        """
        self.df = df.copy()
        self.anomalies = []
        
        # Convert date columns to datetime
        self.df['Transaction_Date'] = pd.to_datetime(self.df['Transaction_Date'], format='%d-%b-%y')
        self.df['Date'] = self.df['Transaction_Date'].dt.date
        
        # Define excluded categories and merchants
        self.excluded_categories = ['Others', 'Unlabeled', 'Airtime/Bill/Service Charge', 'Withdrawal']
        self.excluded_merchants = ['Others', 'Unlabeled', 'Not Available', 'Self']
    
    def should_exclude_transaction(self, category, merchant):
        """Check if transaction should be excluded from anomaly detection"""
        return (category in self.excluded_categories or 
                merchant in self.excluded_merchants)
    
    def calculate_dynamic_severity(self, anomaly_type, data):
        """
        Calculate dynamic severity based on how much things differ
        """
        if anomaly_type == 'Unusual Credit Spike':
            # For credit spikes, severity based on Z-score
            credit_amounts = data['Credit']
            mean_credit = credit_amounts.mean()
            std_credit = credit_amounts.std()
            
            if std_credit == 0:
                return 'Medium'
            
            # Calculate max Z-score in this group
            max_z_score = ((credit_amounts.max() - mean_credit) / std_credit)
            
            if max_z_score >= 5:
                return 'High'
            elif max_z_score >= 3:
                return 'Medium'
            else:
                return 'Low'
                
        elif anomaly_type == 'Repeated Small Credits':
            # Severity based on frequency
            transaction_count = len(data)
            
            if transaction_count >= 6:
                return 'High'
            elif transaction_count >= 4:
                return 'Medium'
            else:
                return 'Low'
                
        elif anomaly_type == 'High Transaction Frequency':
            # Severity based on frequency
            transaction_count = len(data)
            
            if transaction_count >= 8:
                return 'High'
            elif transaction_count >= 5:
                return 'Medium'
            else:
                return 'Low'
                
        elif anomaly_type == 'Repeated Amount Pattern':
            # Severity based on repetition count
            transaction_count = len(data)
            
            if transaction_count >= 5:
                return 'High'
            elif transaction_count >= 3:
                return 'Medium'
            else:
                return 'Low'
        
        return 'Medium'
    
    def generate_simple_explanation(self, anomaly_type, data):
        """
        Generate user-friendly explanations without statistical terms
        """
        explanations = {
            'Unusual Credit Spike': "Unusually large deposit compared to your typical transaction patterns",
            'Repeated Small Credits': "Multiple small deposits from the same merchant within one day",
            'High Transaction Frequency': "Unusually high number of transactions with this merchant in one day", 
            'Repeated Amount Pattern': "Same transaction amount repeated multiple times from this merchant"
        }
        return explanations.get(anomaly_type, "Unusual transaction pattern detected")

    def detect_unusual_credit_spikes(self):
        """
        Rule 1: Credit amounts > 3 standard deviations from mean
        """
        # Filter only credit transactions and exclude specified categories/merchants
        credit_df = self.df[
            (self.df['Credit'] > 0) & 
            (~self.df['Label'].isin(self.excluded_categories)) &
            (~self.df['Merchant/Beneficiary'].isin(self.excluded_merchants))
        ].copy()
        
        if len(credit_df) < 2:
            return []
        
        # Calculate mean and standard deviation
        credit_amounts = credit_df['Credit']
        mean_credit = credit_amounts.mean()
        std_credit = credit_amounts.std()
        
        if std_credit == 0:
            return []
        
        # Find outliers (Z-score > 3)
        threshold = mean_credit + (3 * std_credit)
        spike_transactions = credit_df[credit_df['Credit'] > threshold]
        
        # Group by category + merchant
        grouped = spike_transactions.groupby(['Label', 'Merchant/Beneficiary'])
        
        anomalies_list = []
        for (category, merchant), group in grouped:
            total_amount = group['Credit'].sum()
            transaction_count = len(group)
            
            # Calculate dynamic severity
            severity = self.calculate_dynamic_severity('Unusual Credit Spike', group)
            
            anomalies_list.append({
                'category': category,
                'merchant': merchant,
                'anomaly_type': 'Unusual Credit Spike',
                'total_amount': total_amount,
                'transaction_count': transaction_count,
                'severity': severity,
                'transactions': group.to_dict('records'),
                'explanation': self.generate_simple_explanation('Unusual Credit Spike', group)
            })
        
        return anomalies_list

    def detect_repeated_small_credits(self):
        """
        Rule 2: Multiple small credit transactions (≤ ₦100,000) 
        from same merchant in one day (> 3 transactions)
        """
        # Filter small credit transactions and exclude specified categories/merchants
        small_credits = self.df[
            (self.df['Credit'] > 0) & 
            (self.df['Credit'] <= 100000) &
            (~self.df['Label'].isin(self.excluded_categories)) &
            (~self.df['Merchant/Beneficiary'].isin(self.excluded_merchants))
        ].copy()
        
        if small_credits.empty:
            return []
        
        # Group by merchant, date, category and count transactions
        grouped = small_credits.groupby(['Label', 'Merchant/Beneficiary', 'Date']).size().reset_index(name='count')
        
        # Find groups with > 3 small credits in one day
        repeated_groups = grouped[grouped['count'] > 3]
        
        anomalies_list = []
        for _, group_row in repeated_groups.iterrows():
            category = group_row['Label']
            merchant = group_row['Merchant/Beneficiary']
            date = group_row['Date']
            
            # Get the actual transactions
            transactions = small_credits[
                (small_credits['Label'] == category) & 
                (small_credits['Merchant/Beneficiary'] == merchant) & 
                (small_credits['Date'] == date)
            ]
            
            total_amount = transactions['Credit'].sum()
            transaction_count = len(transactions)
            
            # Calculate dynamic severity
            severity = self.calculate_dynamic_severity('Repeated Small Credits', transactions)
            
            anomalies_list.append({
                'category': category,
                'merchant': merchant,
                'anomaly_type': 'Repeated Small Credits',
                'total_amount': total_amount,
                'transaction_count': transaction_count,
                'severity': severity,
                'transactions': transactions.to_dict('records'),
                'explanation': self.generate_simple_explanation('Repeated Small Credits', transactions)
            })
        
        return anomalies_list

    def detect_high_frequency_transactions(self):
        """
        Rule 3: Too many transactions from same merchant in one day (> 3)
        """
        # Filter out excluded categories/merchants
        filtered_df = self.df[
            (~self.df['Label'].isin(self.excluded_categories)) &
            (~self.df['Merchant/Beneficiary'].isin(self.excluded_merchants))
        ].copy()
        
        # Group by merchant, date, category and count all transactions
        grouped = filtered_df.groupby(['Label', 'Merchant/Beneficiary', 'Date']).size().reset_index(name='count')
        
        # Find groups with > 3 transactions in one day
        high_freq_groups = grouped[grouped['count'] > 3]
        
        anomalies_list = []
        for _, group_row in high_freq_groups.iterrows():
            category = group_row['Label']
            merchant = group_row['Merchant/Beneficiary']
            date = group_row['Date']
            
            # Get the actual transactions
            transactions = filtered_df[
                (filtered_df['Label'] == category) & 
                (filtered_df['Merchant/Beneficiary'] == merchant) & 
                (filtered_df['Date'] == date)
            ]
            
            total_amount = transactions[['Credit', 'Debit']].max(axis=1).sum()
            transaction_count = len(transactions)
            
            # Calculate dynamic severity
            severity = self.calculate_dynamic_severity('High Transaction Frequency', transactions)
            
            anomalies_list.append({
                'category': category,
                'merchant': merchant,
                'anomaly_type': 'High Transaction Frequency',
                'total_amount': total_amount,
                'transaction_count': transaction_count,
                'severity': severity,
                'transactions': transactions.to_dict('records'),
                'explanation': self.generate_simple_explanation('High Transaction Frequency', transactions)
            })
        
        return anomalies_list

    def detect_repeated_amounts(self):
        """
        Rule 4: Same amount repeated ≥ 3 times from same merchant in same day
        """
        # Filter out excluded categories/merchants
        filtered_df = self.df[
            (~self.df['Label'].isin(self.excluded_categories)) &
            (~self.df['Merchant/Beneficiary'].isin(self.excluded_merchants))
        ].copy()
        
        # Use absolute amount for comparison
        filtered_df['Amount'] = filtered_df[['Credit', 'Debit']].max(axis=1)
        
        # Filter out zero amounts
        non_zero_df = filtered_df[filtered_df['Amount'] > 0].copy()
        
        if non_zero_df.empty:
            return []
        
        # Group by merchant, date, amount, category and count occurrences
        grouped = non_zero_df.groupby(['Label', 'Merchant/Beneficiary', 'Date', 'Amount']).size().reset_index(name='count')
        
        # Find repeated amounts (≥ 3 times)
        repeated_groups = grouped[grouped['count'] >= 3]
        
        anomalies_list = []
        for _, group_row in repeated_groups.iterrows():
            category = group_row['Label']
            merchant = group_row['Merchant/Beneficiary']
            date = group_row['Date']
            amount = group_row['Amount']
            
            # Get the actual transactions
            transactions = non_zero_df[
                (non_zero_df['Label'] == category) & 
                (non_zero_df['Merchant/Beneficiary'] == merchant) & 
                (non_zero_df['Date'] == date) & 
                (non_zero_df['Amount'] == amount)
            ]
            
            total_amount = transactions['Amount'].sum()
            transaction_count = len(transactions)
            
            # Calculate dynamic severity
            severity = self.calculate_dynamic_severity('Repeated Amount Pattern', transactions)
            
            anomalies_list.append({
                'category': category,
                'merchant': merchant,
                'anomaly_type': 'Repeated Amount Pattern',
                'total_amount': total_amount,
                'transaction_count': transaction_count,
                'severity': severity,
                'transactions': transactions.to_dict('records'),
                'explanation': self.generate_simple_explanation('Repeated Amount Pattern', transactions)
            })
        
        return anomalies_list

    def group_anomalies_by_merchant(self, all_anomalies):
        """
        Group anomalies by category + merchant, combining multiple anomaly types
        """
        grouped_anomalies = {}
        
        for anomaly in all_anomalies:
            key = (anomaly['category'], anomaly['merchant'])
            
            if key not in grouped_anomalies:
                grouped_anomalies[key] = {
                    'category': anomaly['category'],
                    'merchant': anomaly['merchant'],
                    'anomaly_types': [],
                    'all_transactions': [],
                    'severities': [],
                    'total_amounts': [],
                    'transaction_counts': [],
                    'transactions_by_type': {}
                }
            
            # Add this anomaly type's data
            if anomaly['anomaly_type'] not in grouped_anomalies[key]['anomaly_types']:
                grouped_anomalies[key]['anomaly_types'].append(anomaly['anomaly_type'])
            
            grouped_anomalies[key]['all_transactions'].extend(anomaly['transactions'])
            grouped_anomalies[key]['severities'].append(anomaly['severity'])
            grouped_anomalies[key]['total_amounts'].append(anomaly['total_amount'])
            grouped_anomalies[key]['transaction_counts'].append(anomaly['transaction_count'])
            
            # Store transactions by type for modal display
            grouped_anomalies[key]['transactions_by_type'][anomaly['anomaly_type']] = {
                'transactions': anomaly['transactions'],
                'explanation': anomaly['explanation'],
                'severity': anomaly['severity'],
                'total_amount': anomaly['total_amount'],
                'transaction_count': anomaly['transaction_count']
            }
        
        # Create final grouped anomalies
        final_anomalies = []
        for key, group_data in grouped_anomalies.items():
            # Get highest transaction count and total amount
            max_transaction_count = max(group_data['transaction_counts'])
            max_total_amount = max(group_data['total_amounts'])
            
            # Get highest severity
            severity_order = {'High': 3, 'Medium': 2, 'Low': 1}
            highest_severity = max(group_data['severities'], key=lambda x: severity_order.get(x, 0))
            
            # Sort anomaly types for consistent display
            sorted_anomaly_types = sorted(group_data['anomaly_types'])
            
            final_anomalies.append({
                'category': group_data['category'],
                'merchant': group_data['merchant'],
                'anomaly_types': sorted_anomaly_types,
                'anomaly_type': ', '.join(sorted_anomaly_types),  # For table display
                'total_amount': max_total_amount,
                'transaction_count': max_transaction_count,
                'severity': highest_severity,
                'transactions_by_type': group_data['transactions_by_type'],
                'all_transactions': group_data['all_transactions']
            })
        
        return final_anomalies

    def detect_all_anomalies(self):
        """
        Run all anomaly detection rules and return grouped results
        """
        print("🔍 Running anomaly detection rules...")
        
        # Run all detection methods
        all_anomalies = []
        all_anomalies.extend(self.detect_unusual_credit_spikes())
        all_anomalies.extend(self.detect_repeated_small_credits())
        all_anomalies.extend(self.detect_high_frequency_transactions())
        all_anomalies.extend(self.detect_repeated_amounts())
        
        # Group anomalies by category + merchant
        grouped_anomalies = self.group_anomalies_by_merchant(all_anomalies)
        
        print(f"✅ Found {len(grouped_anomalies)} grouped anomaly groups")
        self.anomalies = grouped_anomalies
        return grouped_anomalies

    def get_anomaly_summary(self):
        """
        Get summary statistics of detected anomalies
        """
        if not self.anomalies:
            return {
                'total_anomalies': 0,
                'by_type': {},
                'by_severity': {}
            }
        
        anomaly_types = {}
        severity_counts = {}
        
        for anomaly in self.anomalies:
            # Count by type (count each type in the list)
            for anomaly_type in anomaly['anomaly_types']:
                anomaly_types[anomaly_type] = anomaly_types.get(anomaly_type, 0) + 1
            
            # Count by severity
            severity = anomaly['severity']
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        return {
            'total_anomalies': len(self.anomalies),
            'by_type': anomaly_types,
            'by_severity': severity_counts
        }

    def get_aggregated_anomalies(self):
        """
        Return anomalies in format ready for frontend display
        """
        return self.anomalies

# Helper function for easy usage
def detect_anomalies(df):
    """
    Convenience function to detect anomalies in transaction data
    """
    detector = AnomalyDetector(df)
    anomalies = detector.detect_all_anomalies()
    summary = detector.get_anomaly_summary()
    
    return detector, anomalies, summary