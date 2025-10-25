import pandas as pd
from datetime import datetime
import json

def parse_date(date_string):
    """Parse date from multiple formats"""
    if not date_string:
        return None
    
    # Try different date formats
    formats = [
        '%d-%b-%y',  # 01-May-25
        '%d-%m-%y',  # 01-05-25
        '%Y-%m-%d',  # 2025-05-01
        '%d/%m/%Y',  # 01/05/2025
        '%m/%d/%Y',  # 05/01/2025
    ]
    
    for fmt in formats:
        try:
            return pd.to_datetime(date_string, format=fmt)
        except ValueError:
            continue
    
    # If no format works, try pandas auto-detect
    try:
        return pd.to_datetime(date_string)
    except:
        raise ValueError(f"Unable to parse date: {date_string}")

def get_detailed_transactions(df, label, merchant, start_date=None, end_date=None, period_type='current', transaction_type=None):
    """
    Get detailed transactions for a specific merchant/category and period
    """
    print(f"🔍 DEBUG: Looking for transactions - Label: '{label}', Merchant: '{merchant}', Period: {period_type}")
    
    # Filter by transaction type
    if transaction_type == 'inflow':
        df_filtered = df[df['Credit'] > 0]
        amount_column = 'Credit'
        print(f"🔍 DEBUG: Filtering for INFLOW transactions")
    elif transaction_type == 'outflow':
        df_filtered = df[df['Debit'] > 0]
        amount_column = 'Debit'
        print(f"🔍 DEBUG: Filtering for OUTFLOW transactions")
    else:
        print(f"❌ DEBUG: Invalid transaction type: {transaction_type}")
        return []
    
    # Filter by merchant and category
    merchant_transactions = df_filtered[
        (df_filtered['Label'] == label) & 
        (df_filtered['Merchant/Beneficiary'] == merchant)
    ]
    
    print(f"🔍 DEBUG: Found {len(merchant_transactions)} total transactions for this merchant")
    
    # Parse filter dates
    start_date_dt = parse_date(start_date) if start_date else None
    end_date_dt = parse_date(end_date) if end_date else None
    
    print(f"🔍 DEBUG: Date range - Start: {start_date_dt}, End: {end_date_dt}")
    
    # Convert Transaction_Date to datetime for filtering if it's not already
    if merchant_transactions['Transaction_Date'].dtype == 'object':  # It's a string
        merchant_transactions = merchant_transactions.copy()
        merchant_transactions['Transaction_Date'] = pd.to_datetime(merchant_transactions['Transaction_Date'], format='%d-%b-%y')
    
    # Filter by period
    original_count = len(merchant_transactions)
    
    if period_type == 'current':
        if start_date_dt:
            merchant_transactions = merchant_transactions[merchant_transactions['Transaction_Date'] >= start_date_dt]
        if end_date_dt:
            merchant_transactions = merchant_transactions[merchant_transactions['Transaction_Date'] <= end_date_dt]
        print(f"🔍 DEBUG: Current period - {len(merchant_transactions)} transactions after date filter")
        
    elif period_type == 'before':
        if start_date_dt:
            merchant_transactions = merchant_transactions[merchant_transactions['Transaction_Date'] < start_date_dt]
        print(f"🔍 DEBUG: Before period - {len(merchant_transactions)} transactions before start date")
        
    elif period_type == 'after':
        if end_date_dt:
            merchant_transactions = merchant_transactions[merchant_transactions['Transaction_Date'] > end_date_dt]
        print(f"🔍 DEBUG: After period - {len(merchant_transactions)} transactions after end date")
    
    # Convert to list of dictionaries for JSON
    detailed_data = []
    for _, transaction in merchant_transactions.iterrows():
        # Handle date formatting - check if it's already a string or needs conversion
        transaction_date = transaction['Transaction_Date']
        if hasattr(transaction_date, 'strftime'):
            # It's a datetime object
            formatted_date = transaction_date.strftime('%d-%b-%y')
        else:
            # It's already a string, use as-is
            formatted_date = str(transaction_date)
        
        detailed_data.append({
            'Transaction_Date': formatted_date,
            'Value_Date': str(transaction['Value_Date']),
            'Channel': str(transaction['Channel']),
            'Details': str(transaction['Details']),
            'Amount': float(transaction[amount_column]),
            'Balance': float(transaction['Balance'])
        })
    
    print(f"✅ DEBUG: Returning {len(detailed_data)} detailed transactions")
    return detailed_data

def analyze_bank_statement(df, start_date=None, end_date=None, category=None, transaction_type=None, search_query=None, top_n=None):
    """
    Analyze bank statement data and return results in JSON format
    """
    # Convert date columns to datetime
    df = df.copy()
    df['Transaction_Date'] = pd.to_datetime(df['Transaction_Date'], format='%d-%b-%y')
    
    # Parse filter dates
    start_date_dt = parse_date(start_date) if start_date else None
    end_date_dt = parse_date(end_date) if end_date else None
    
    # Calculate total inflow and outflow for cards (within date range)
    if start_date_dt is not None:
        df_cards = df[df['Transaction_Date'] >= start_date_dt]
    else:
        df_cards = df.copy()
        
    if end_date_dt is not None:
        df_cards = df_cards[df_cards['Transaction_Date'] <= end_date_dt]
    
    total_inflow = float(df_cards['Credit'].sum())
    total_outflow = float(df_cards['Debit'].sum())
    
    # Filter by transaction type (inflow/outflow)
    if transaction_type == 'inflow':
        df_filtered = df[df['Credit'] > 0]
        amount_column = 'Credit'
    elif transaction_type == 'outflow':
        df_filtered = df[df['Debit'] > 0]
        amount_column = 'Debit'
    else:
        raise ValueError("transaction_type must be 'inflow' or 'outflow'")
    
    # Apply date filter for CURRENT period
    if start_date_dt is not None:
        df_current = df_filtered[df_filtered['Transaction_Date'] >= start_date_dt]
    else:
        df_current = df_filtered.copy()
        
    if end_date_dt is not None:
        df_current = df_current[df_current['Transaction_Date'] <= end_date_dt]
    
    # Apply category filter if provided
    if category:
        df_current = df_current[df_current['Label'] == category]
    
    # Apply search filter if provided
    if search_query:
        df_current = df_current[df_current['Merchant/Beneficiary'].str.contains(search_query, case=False, na=False)]
    
    # Group by category and merchant/beneficiary for CURRENT period
    grouped_data = []
    
    # Debug: Check what merchants we're finding
    unique_merchants = df_current[['Label', 'Merchant/Beneficiary']].drop_duplicates()
    print(f"🔍 DEBUG: Found {len(unique_merchants)} unique merchant/category combinations")
    
    for (label, merchant), group in df_current.groupby(['Label', 'Merchant/Beneficiary']):
        print(f"🔍 DEBUG: Processing - Label: '{label}', Merchant: '{merchant}', Transactions: {len(group)}")
        
        # Current period stats (within date range)
        current_amount = float(group[amount_column].sum())
        current_count = int(len(group))
        
        # Find ALL transactions for this merchant/category (across all time)
        merchant_all_transactions = df_filtered[
            (df_filtered['Label'] == label) & 
            (df_filtered['Merchant/Beneficiary'] == merchant)
        ]
        
        print(f"🔍 DEBUG: Found {len(merchant_all_transactions)} total transactions for this merchant across all time")
        
        # Before period: transactions BEFORE the start date
        if start_date_dt is not None:
            before_transactions = merchant_all_transactions[
                merchant_all_transactions['Transaction_Date'] < start_date_dt
            ]
            before_amount = float(before_transactions[amount_column].sum())
            before_count = int(len(before_transactions))
            print(f"🔍 DEBUG: Before period - {before_count} transactions, Amount: {before_amount}")
        else:
            before_amount = 0.0
            before_count = 0
        
        # After period: transactions AFTER the end date  
        if end_date_dt is not None:
            after_transactions = merchant_all_transactions[
                merchant_all_transactions['Transaction_Date'] > end_date_dt
            ]
            after_amount = float(after_transactions[amount_column].sum())
            after_count = int(len(after_transactions))
            print(f"🔍 DEBUG: After period - {after_count} transactions, Amount: {after_amount}")
        else:
            after_amount = 0.0
            after_count = 0
        
        grouped_data.append({
            'Category': label,
            'Name': merchant,
            'Amount': current_amount,
            'No_of_trans': current_count,
            'Amount_before': before_amount,
            'No_of_trans_before': before_count,
            'Amount_after': after_amount,
            'No_of_trans_after': after_count
        })
    
    # Convert to DataFrame for sorting and limiting
    result_df = pd.DataFrame(grouped_data)
    
    # Sort by amount (descending) and apply top_n if provided
    if not result_df.empty:
        result_df = result_df.sort_values('Amount', ascending=False)
        if top_n:
            result_df = result_df.head(top_n)
    
    # Prepare final JSON response
    response = {
        'cards': {
            'total_inflow': total_inflow,
            'total_outflow': total_outflow
        },
        'table_data': result_df.to_dict('records')
    }
    return response
# Helper function for notebook display
def display_analysis_results(results):
    """Display the analysis results in a notebook-friendly format"""
    
    print("=== CARDS ===")
    print(f"Total Inflow: N{results['cards']['total_inflow']:,.2f}")
    print(f"Total Outflow: N{results['cards']['total_outflow']:,.2f}")
    print("\n")
    
    print("=== TABLE DATA ===")
    if results['table_data']:
        table_df = pd.DataFrame(results['table_data'])
        print(table_df.to_string())
    else:
        print("No data found for the given filters")
    
    return results