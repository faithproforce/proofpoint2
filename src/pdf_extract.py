import camelot
import pandas as pd
import re
import os

def extract_bank_statement(pdf_path):
    """
    Extract bank statement using Camelot with optimized settings for your PDF
    """
    print("Extracting with Camelot...")
    
    # Try different approaches
    methods = [
        {'flavor': 'stream', 'row_tol': 10, 'edge_tol': 50, 'strip_text': '\n'},
        {'flavor': 'stream', 'row_tol': 5, 'edge_tol': 100, 'strip_text': '\n'},
        {'flavor': 'lattice', 'line_scale': 40, 'strip_text': '\n'},
    ]
    best_df = None
    best_method = None
    
    for i, method in enumerate(methods):
        print(f"\nTrying method {i+1}: {method}")
        try:
            if method['flavor'] == 'stream':
                tables = camelot.read_pdf(
                    pdf_path,
                    pages='all',
                    flavor='stream',
                    row_tol=method['row_tol'],
                    edge_tol=method['edge_tol'],
                    strip_text=method['strip_text']
                )
            else:
                tables = camelot.read_pdf(
                    pdf_path,
                    pages='all',
                    flavor='lattice',
                    line_scale=method['line_scale'],
                    strip_text=method['strip_text']
                )
            
            print(f"Found {tables.n} tables")
            
            if tables.n > 0:
                all_dfs = []
                for table_idx, table in enumerate(tables):
                    df = table.df
                    print(f"Table {table_idx+1}: {df.shape} rows x columns")
                    
                    # Clean the dataframe
                    df_cleaned = clean_camelot_data(df)
                    if df_cleaned is not None and len(df_cleaned) > 0:
                        all_dfs.append(df_cleaned)
                
                if all_dfs:
                    combined_df = pd.concat(all_dfs, ignore_index=True)
                    print(f"Method {i+1} extracted {len(combined_df)} total rows")
                    
                    if best_df is None or len(combined_df) > len(best_df):
                        best_df = combined_df
                        best_method = f"Method {i+1}"
                        
        except Exception as e:
            print(f"Method {i+1} failed: {e}")
            continue
    return best_df, best_method

def clean_camelot_data(df):
    """
    Clean and process the extracted Camelot data
    """
    if df.empty:
        return None
    
    # Remove completely empty rows and columns
    df = df.replace('', pd.NA).dropna(how='all').dropna(axis=1, how='all')
    df = df.fillna('')
    
    # Remove header rows and footer rows
    df = remove_non_transaction_rows(df)
    
    if df.empty:
        return None
    
    # Ensure we have the right number of columns
    if len(df.columns) >= 7:
        # Take first 7 columns
        df = df.iloc[:, :7]
        df.columns = ['Transaction_Date', 'Value_Date', 'Channel', 'Details', 'Credit', 'Debit', 'Balance']
    elif len(df.columns) == 6:
        # Assume missing Pay_In column
        df.columns = ['Transaction_Date', 'Value_Date', 'Channel', 'Details', 'Debit', 'Balance']
        df['Credit'] = '0'
        df = df[['Transaction_Date', 'Value_Date', 'Channel', 'Details', 'Credit', 'Debit', 'Balance']]
    else:
        print(f"Unexpected number of columns: {len(df.columns)}")
        return None
    
    # Clean each column
    for col in df.columns:
        df[col] = df[col].astype(str).str.strip()
    
    # Remove non-transaction rows
    df = df[df['Transaction_Date'].str.match(r'\d{1,2}-[A-Za-z]{3}-\d{2}', na=False)]
    
    # Convert numeric columns
    numeric_cols = ['Credit', 'Debit', 'Balance']
    for col in numeric_cols:
        df[col] = df[col].str.replace(',', '', regex=False)
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    
    return df

def remove_non_transaction_rows(df):
    """
    Remove header, footer, and other non-transaction rows
    """
    if df.empty:
        return df
    # Remove rows that contain header text
    header_patterns = [
        'Transaction Date', 'Value Date', 'Channel', 'Details', 
        'Credit', 'Debit', 'Balance', 'Opening Balance'
    ]
    
    mask = ~df.astype(str).apply(
        lambda x: x.str.contains('|'.join(header_patterns), case=False, na=False)
    ).any(axis=1)
    
    df = df[mask]
    
    # Remove footer rows
    footer_patterns = ['Henry Asiegbu', 'FIDELITY BANK', 'Page', 'of']
    mask = ~df.astype(str).apply(
        lambda x: x.str.contains('|'.join(footer_patterns), case=False, na=False)
    ).any(axis=1)
    
    df = df[mask]
    
    return df