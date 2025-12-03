import camelot
import pandas as pd
import re, os
import numpy as np
import pdfplumber
import logging

logger = logging.getLogger(__name__)

# ========================================================================
# MAIN EXTRACTION WRAPPER FUNCTION
# ========================================================================

def extract_bank_statement(file_path, bank_type='auto'):
    """
    Main extraction function that routes to appropriate bank-specific extractor

    Args:
        file_path (str): Path to the PDF file
        bank_type (str): Bank identifier - supports:
            'auto', 'access', 'gtb', 'zenith', 'first', 'uba', 'union',
            'wema', 'fidelity', 'stanbic', 'opay', 'moniepoint', 'mfb', 'suntrust'

    Returns:
        tuple: (DataFrame, extraction_method)
    """
    logger.info(f"Starting extraction with bank_type={bank_type}")

    try:
        # Fidelity Bank
        if bank_type == 'fidelity':
            df = extract_fidelity_bank_statement(file_path)
            return df, "Fidelity Bank - Camelot"

        # Stanbic IBTC
        elif bank_type == 'stanbic':
            df = extract_stanbic_statement(file_path)
            return df, "Stanbic IBTC - PDFPlumber"

        # OPay
        elif bank_type == 'opay':
            df = extract_opay_statement(file_path)
            return df, "OPay - Camelot"

        # Union Bank
        elif bank_type == 'union':
            df = extract_union_bank_statement(file_path)
            return df, "Union Bank - Camelot"

        # UBA
        elif bank_type == 'uba':
            df = extract_uba_statement(file_path)
            return df, "UBA - Camelot (Lattice)"

        # Wema Bank
        elif bank_type == 'wema':
            df = extract_wema_statement(file_path)
            return df, "Wema Bank - Camelot"

        # Moniepoint (MFB)
        elif bank_type in ['moniepoint', 'mfb']:
            df = extract_moniepoint_statement(file_path)
            return df, "Moniepoint - Camelot"

        # Suntrust Bank
        elif bank_type == 'suntrust':
            df = extract_suntrust_statement(file_path)
            return df, "Suntrust Bank - Camelot"

        # Kuda Bank
        elif bank_type == 'kuda':
            df = extract_kuda_statement(file_path)
            return df, "Kuda Bank - Camelot"

        # Generic banks (Access, GTB, Zenith, First, etc.)
        elif bank_type in ['access', 'gtb', 'zenith', 'first']:
            df = extract_bank_statement_from_pdf(file_path)
            return df, f"{bank_type.upper()} - PDFPlumber"

        else:
            raise ValueError(f"Unsupported bank type: {bank_type}")

    except Exception as e:
        logger.error(f"Extraction failed for {bank_type}: {e}", exc_info=True)
        raise

# ========================================================================
# BANK-SPECIFIC EXTRACTION FUNCTIONS
# ========================================================================

def extract_fidelity_bank_statement(pdf_path):
    """
    Extract bank statement using Camelot with optimized settings for Fidelity Bank
    """
    logger.info("Extracting with Camelot (Fidelity)...")

    try:
        tables = camelot.read_pdf(
            pdf_path,
            pages='all',
            flavor='stream',
            row_tol=10,
            edge_tol=50,
            strip_text='\n'
        )

        logger.info(f"Found {tables.n} tables")

        if tables.n > 0:
            all_dfs = []
            for _, table in enumerate(tables):
                df = table.df
                df_cleaned = clean_camelot_data(df)
                if df_cleaned is not None and len(df_cleaned) > 0:
                    all_dfs.append(df_cleaned)

            if all_dfs:
                combined_df = pd.concat(all_dfs, ignore_index=True)
                logger.info(f"Extracted {len(combined_df)} total rows")
                return combined_df

    except Exception as e:
        logger.error(f"Fidelity extraction failed: {e}")
        raise

    return pd.DataFrame()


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
        df = df.iloc[:, :7]
        df.columns = ['Transaction_Date', 'Value_Date', 'Channel', 'Details', 'Credit', 'Debit', 'Balance']
    elif len(df.columns) == 6:
        df.columns = ['Transaction_Date', 'Value_Date', 'Channel', 'Details', 'Debit', 'Balance']
        df['Credit'] = '0'
        df = df[['Transaction_Date', 'Value_Date', 'Channel', 'Details', 'Credit', 'Debit', 'Balance']]
    else:
        logger.warning(f"Unexpected number of columns: {len(df.columns)}")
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


def extract_stanbic_statement(file_path, password=None):
    """
    Extract Stanbic IBTC bank statement using PDFPlumber
    """
    logger.info("Extracting Stanbic IBTC statement...")

    data = []
    with pdfplumber.open(file_path, password=password) as pdf:
        for page in pdf.pages:
            table = page.extract_table({
                "vertical_strategy": "text",
                "horizontal_strategy": "text",
                "snap_y_tolerance": 8,
                "snap_x_tolerance": 35
            })
            if table:
                min_columns = 6
                filtered_table = [row for row in table if len(row) == min_columns]
                if filtered_table:
                    df = pd.DataFrame(filtered_table)
                    data.append(df)

    df = pd.concat(data, ignore_index=True)
    df.iloc[:, 0] = df.iloc[:, 0].astype(str).str.replace('\n', ' ')
    df.iloc[:, 1] = df.iloc[:, 1].astype(str).str.replace('\n', ' ')

    merged_rows = []
    current_transaction = None

    for _, row in df.iterrows():
        if re.fullmatch(r'\d{2} [A-Za-z]{3}', str(row.iloc[0])):
            row.iloc[0] += ' 2025'
            row.iloc[1] += ' 2025'

        if pd.notna(row.iloc[0]) and (re.match(r'\d{2}/\d{2}/\d{4}', str(row.iloc[0])) or re.match(r'\d{2} [A-Za-z]{3} \d{4}', str(row.iloc[0]))):
            if current_transaction is not None:
                merged_rows.append(current_transaction)
            current_transaction = row.copy()
        else:
            if current_transaction is not None:
                desc_col = 2
                if pd.isna(current_transaction.iloc[desc_col]):
                    current_transaction.iloc[desc_col] = row.iloc[desc_col]
                elif pd.notna(row.iloc[desc_col]):
                    current_transaction.iloc[desc_col] = str(current_transaction.iloc[desc_col]) + ' ' + str(row.iloc[desc_col])

    if current_transaction is not None:
        merged_rows.append(current_transaction)

    final_df = pd.DataFrame(merged_rows).reset_index(drop=True)
    final_df.columns = ['Post Date', "Value Date", "Narration", 'Debit', 'Credit', 'Balance']

    final_df = standardize_bank_columns(final_df)
    final_df = clean_df(final_df)
    return final_df


def extract_opay_statement(pdf_path):
    """
    Extract OPay bank statement using Camelot
    """
    logger.info("Extracting with Camelot (OPay)...")

    try:
        tables = camelot.read_pdf(
            pdf_path,
            pages='all',
            flavor='stream',
            row_tol=15,
            edge_tol=50,
            strip_text='\n'
        )
        logger.info(f"Found {tables.n} tables")

        if tables.n > 0:
            all_dfs = []
            for _, table in enumerate(tables):
                df = table.df
                all_dfs.append(df)

            if all_dfs:
                combined_df = pd.concat(all_dfs, ignore_index=True)
                df = combined_df.drop_duplicates()
                df.columns = df.iloc[0]
                df = df[1:].reset_index(drop=True)
                df = df.dropna().reset_index(drop=True)

        df = standardize_bank_columns(df)
        df = fix_broken_opay_cells(df)
        df = clean_df(df)

    except Exception as e:
        logger.error(f"OPay extraction failed: {e}")
        raise

    return df


def fix_broken_opay_cells(df):
    """
    Fix broken cells specific to OPay statements
    """
    merged_rows = []
    i = 0

    while i < len(df):
        current_row = df.iloc[i].copy()
        no_date = (pd.isna(current_row['Transaction_Date']) or
                  str(current_row['Transaction_Date']).strip() == '')

        if no_date and 'Transfer' in str(current_row['Details']):
            # Merge with NEXT row
            if i < len(df) - 1:
                next_row = df.iloc[i + 1]
                current_row['Details'] = f"{current_row['Details']} {next_row['Details']}"
                current_row['Reference'] = f"{current_row['Reference']}{next_row['Reference']}"
                current_row['Transaction_Date'] = next_row['Transaction_Date']
                current_row['Value_Date'] = next_row['Value_Date']
                current_row['Credit'] = next_row['Credit']
                current_row['Debit'] = next_row['Debit']
                current_row['Channel'] = next_row['Channel']
                current_row['Balance'] = next_row['Balance']
                merged_rows.append(current_row)
                i += 2
            else:
                merged_rows.append(current_row)
                i += 1

        elif no_date and merged_rows:
            # Merge with PREVIOUS row
            merged_rows[-1]['Details'] = f"{merged_rows[-1]['Details']} {current_row['Details']}"
            merged_rows[-1]['Reference'] = f"{merged_rows[-1]['Reference']}{current_row['Reference']}"
            i += 1

        else:
            merged_rows.append(current_row)
            i += 1

    fixed_df = pd.DataFrame(merged_rows).reset_index(drop=True)

    fixed_df.loc[fixed_df['Details'] == 'Spend & Save)', 'Details'] = 'OWealth Deposit(from Spend & Save)'
    return fixed_df


def extract_union_bank_statement(pdf_path, password=None):
    """
    Extract Union bank statement using Camelot
    """
    logger.info("Extracting Union Bank statement...")

    try:
        tables = camelot.read_pdf(
            pdf_path,
            pages='all',
            flavor='stream',
            row_tol=10,
            edge_tol=50,
            strip_text='\n',
            password=password
        )

        if tables.n > 0:
            all_dfs = []
            for _, table in enumerate(tables):
                df = table.df
                if df is not None and len(df) > 0:
                    all_dfs.append(df)

            if all_dfs:
                combined_df = pd.concat(all_dfs, ignore_index=True)
                logger.info(f"Extracted {len(combined_df)} total rows")

                # Remove header/footer rows
                combined_df = combined_df.replace(
                    r'Opening Balance:?|Closing Balance:?|Bank Statement',
                    np.nan,
                    regex=True
                ).dropna()

            df_all = combined_df.dropna().drop_duplicates()
            df = df_all.rename(columns=df_all.iloc[0]).drop(df_all.index[0]).reset_index(drop=True)

            df = standardize_bank_columns(df)
            df = fix_broken_cells(df)
            df = clean_df(df)

            return df

    except Exception as e:
        logger.error(f"Union Bank extraction failed: {e}", exc_info=True)
        raise

    return pd.DataFrame()


def extract_uba_statement(pdf_path):
    """
    Extract UBA bank statement using Camelot
    """
    logger.info("Extracting UBA statement...")

    try:
        tables = camelot.read_pdf(
            pdf_path,
            pages='all',
            flavor='lattice',  # Note: UBA uses 'lattice' flavor
            line_scale=40,
            strip_text="\n"
        )

        if tables.n > 0:
            all_dfs = []
            for _, table in enumerate(tables):
                df = table.df
                if df is not None and len(df) > 0:
                    all_dfs.append(df)

            if all_dfs:
                df = pd.concat(all_dfs, ignore_index=True)

            # Set specific column names for UBA
            df.columns = [
                'TRANS DATE', 'VALUE DATE', 'NARRATION',
                'CHQ NO', 'DEBIT', 'CREDIT', 'BALANCE'
            ]

            # Remove header/footer rows
            extras = ['Opening Balance', 'Closing Balance']
            for x in extras:
                df = df.replace(x, np.nan).dropna()

            df = df.dropna()
            df = standardize_bank_columns(df)
            df = fix_broken_cells(df)
            df = clean_df(df)

            return df

    except Exception as e:
        logger.error(f"UBA extraction failed: {e}", exc_info=True)
        raise

    return pd.DataFrame()


def extract_wema_statement(pdf_path, password=None):
    """
    Extract Wema bank statement using Camelot
    """
    logger.info("Extracting Wema Bank statement...")

    try:
        tables = camelot.read_pdf(
            pdf_path,
            pages='all',
            flavor='stream',
            row_tol=10,
            edge_tol=50,
            strip_text='\n',
            password=password
        )

        if tables.n > 0:
            all_dfs = []
            for _, table in enumerate(tables):
                df = table.df
                if df is not None and len(df) > 0:
                    all_dfs.append(df)

            if all_dfs:
                combined_df = pd.concat(all_dfs, ignore_index=True)
                logger.info(f"Extracted {len(combined_df)} total rows")

            # Remove header/footer rows INCLUDING website URLs
            combined_df = combined_df.replace(
                r'Opening Balance:?|Closing Balance:?|Bank Statement|alat.ng|wemabank.com',
                np.nan,
                regex=True
            ).dropna()

            df_all = combined_df.dropna().drop_duplicates()
            df = df_all.rename(columns=df_all.iloc[0]).drop(df_all.index[0]).reset_index(drop=True)

            # Additional cleanup for repeated headers
            df = df.replace(r'Date|Reference Number', np.nan, regex=True).dropna()

            df = standardize_bank_columns(df)
            df = fix_broken_cells(df)
            df = clean_df(df)

            # Drop rows with too many NaN values
            df = df.dropna(thresh=len(df.columns) - 2)

            return df

    except Exception as e:
        logger.error(f"Wema Bank extraction failed: {e}", exc_info=True)
        raise

    return pd.DataFrame()


def fix_broken_timestamps(df):
    """
    More robust function to fix broken timestamp rows (for Moniepoint)
    """
    df_fixed = df.copy()
    rows_to_drop = []

    # Expected timestamp pattern: '2025-07-04T16:00:37'
    timestamp_pattern = r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?$'

    i = 0
    while i < len(df_fixed) - 1:
        # Use lowercase column name for Moniepoint
        current_date = str(df_fixed.iloc[i]['transaction_date'])

        # If current row timestamp is invalid
        if not re.match(timestamp_pattern, current_date):
            next_date = str(df_fixed.iloc[i + 1]['transaction_date'])

            # Check if next row has valid timestamp
            next_is_valid = re.match(timestamp_pattern, next_date)

            # Merge the two rows
            for col in df_fixed.columns:
                current_val = df_fixed.iloc[i][col]
                next_val = df_fixed.iloc[i + 1][col]

                if col == 'transaction_date':
                    # Prefer valid timestamp, otherwise concatenate
                    if next_is_valid:
                        df_fixed.at[i, col] = next_date
                    else:
                        df_fixed.at[i, col] = f"{current_date} {next_date}"
                else:
                    # Smart merging for other columns
                    if pd.isna(current_val) and not pd.isna(next_val):
                        df_fixed.at[i, col] = next_val
                    elif not pd.isna(current_val) and pd.isna(next_val):
                        df_fixed.at[i, col] = current_val
                    elif not pd.isna(current_val) and not pd.isna(next_val):
                        df_fixed.at[i, col] = f"{current_val} {next_val}"
                    # If both are NaN, leave as NaN

            rows_to_drop.append(i + 1)
            i += 1  # Skip next row since we merged it

        i += 1

    # Remove merged rows
    df_fixed = df_fixed.drop(rows_to_drop).reset_index(drop=True)
    return df_fixed


def extract_moniepoint_statement(pdf_path):
    """
    Extract Moniepoint bank statement using Camelot
    """
    logger.info("Extracting Moniepoint statement...")

    try:
        tables = camelot.read_pdf(
            pdf_path,
            pages='all',
            flavor='stream',
            row_tol=45,
            edge_tol=100,
            strip_text="\n"
        )

        if tables.n > 0:
            all_dfs = []
            for _, table in enumerate(tables):
                df = table.df

                # Handle extra columns
                if df.shape[1] > 17:
                    df = df.drop([4, 5], axis=1).reset_index(drop=True)
                    df.columns = range(len(df.columns))

                if df is not None and len(df) > 0:
                    all_dfs.append(df)

            if all_dfs:
                combined_df = pd.concat(all_dfs, ignore_index=True)
                df = combined_df.dropna().reset_index(drop=True)
                df = df.rename(columns=df.iloc[0]).drop(df.index[0]).reset_index(drop=True)

                # Drop unnecessary columns (safely)
                columns_to_drop = [
                    'Account Name', 'Transaction Status', 'Source',
                    'Source Institution', 'Transaction Type', 'Beneficiary Institution',
                    'Balance Before', 'Reversal Status', 'Charge',
                    'Beneficiary', 'Transaction Amount'
                ]
                df = df.drop([col for col in columns_to_drop if col in df.columns], axis=1)

                df = standardize_bank_columns(df)
                df = fix_broken_timestamps(df)
                df = clean_df(df)

                return df

    except Exception as e:
        logger.error(f"Moniepoint extraction failed: {e}", exc_info=True)
        raise

    return pd.DataFrame()


def extract_suntrust_statement(pdf_path):
    """
    Extract Suntrust bank statement using Camelot
    """
    logger.info("Extracting Suntrust Bank statement...")

    try:
        tables = camelot.read_pdf(
            pdf_path,
            pages='all',
            flavor='stream',
            row_tol=10,
            edge_tol=60,
            strip_text='\n'
        )

        if tables.n > 0:
            all_dfs = []
            for _, table in enumerate(tables):
                df = table.df
                if df is not None and len(df) > 0:
                    all_dfs.append(df)

            if all_dfs:
                combined_df = pd.concat(all_dfs, ignore_index=True)

                # Remove header/footer rows
                combined_df = combined_df.replace(
                    r'Opening Balance:?|Closing Balance:?|Total Credit',
                    np.nan,
                    regex=True
                ).dropna()

                df_all = combined_df.dropna().drop_duplicates()

                # Set specific column names for Suntrust
                columns = [
                    'Date', 'Transaction Narration', 'Reference',
                    'Value Date', 'Debit', 'Credit', 'Balance'
                ]
                df_all.columns = columns
                df = df_all.drop(df_all.index[0]).reset_index(drop=True)

                df = standardize_bank_columns(df)
                df = fix_broken_cells(df)
                df = fix_broken_cells(df)  # Called twice intentionally in original
                df = clean_df(df)

                return df

    except Exception as e:
        logger.error(f"Suntrust Bank extraction failed: {e}", exc_info=True)
        raise

    return pd.DataFrame()


def extract_kuda_statement(pdf_path, password=None):
    """
    Extract bank statement using Camelot
    """
    try:
        tables = camelot.read_pdf(
            pdf_path,
            pages='all',
            flavor='stream',
            row_tol=24,
            edge_tol=100,
            strip_text='\n',
            password=password
        )

        if tables.n > 0:
            all_dfs = []
            for _, table in enumerate(tables):
                df = table.df
                if df is not None and len(df) > 0:
                    all_dfs.append(df)

            if all_dfs:
                combined_df = pd.concat(all_dfs, ignore_index=True)
                print(f"Extracted {len(combined_df)} total rows")

            combined_df = combined_df.replace(r'Opening Balance:?|Closing Balance:?|Bank Statement', np.nan, regex=True).dropna()
            df_all = combined_df.dropna().drop_duplicates()
            df_all = df_all.replace("\t"," ", regex=True)
            df = df_all.rename(columns=df_all.iloc[0]).drop(df_all.index[0]).reset_index(drop=True)
            df = standardize_bank_columns(df)
            df = fix_broken_cells(df)
            df = clean_df(df)
            df = fix_broken_datetime(df)
            df = clean_df(df)
            df['category'] = df['category'].replace({"outwardtransfer":"outward transfer", "inwardtransfer":"inward transfer","webpayment":"web payment",
                                            "localfundstransfer":"local funds transfer", "fixedsavings": "fixed savings",
                                            "localfunds transfer":"local funds transfer", "local fundstransfer":"local funds transfer"})

            df['Transaction_Date'] = df['Transaction_Date'].astype(str).str.replace(r'(\d{2}/\d{2}/\d{2})(\d{1,2}:\d{2}:\d{2})',
                                                                                        r'\1 \2', regex=True)
    except Exception as e:
        print(f"Extraction failed {e}")
    return df


# ========================================================================
# GENERIC PDF EXTRACTION
# ========================================================================

def extract_bank_statement_from_pdf(file_path, password=None):
    """
    Generic PDF extraction for banks like Access, GTB, Zenith, First
    """
    logger.info("Extracting with PDFPlumber (Generic)...")

    data = []
    with pdfplumber.open(file_path, password=password) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    df = pd.DataFrame(table)
                    data.append(df)
            else:
                logger.warning("No tables found on page")

    if not data:
        return pd.DataFrame()

    df_all = pd.concat(data, ignore_index=True)

    # Remove common header/footer rows
    extras = ['Opening Balance', 'Closing Balance', 'Transaction', 'OpeningBalance', 'ClosingBalance']
    for x in extras:
        df_all = df_all.replace(x, np.nan).dropna()

    df_all = df_all.dropna().drop_duplicates()
    df = df_all.rename(columns=df_all.iloc[0]).drop(df_all.index[0]).reset_index(drop=True)

    df = standardize_bank_columns(df)
    df = fix_broken_cells(df)
    df = clean_df(df)

    return df


# ========================================================================
# UTILITIES
# ========================================================================

def clean_text(s):
    if not s:
        return ""
    s = re.sub(r'\s+', ' ', str(s)).strip()
    s = re.sub(r'[^\x00-\x7F]+', ' ', s)
    return s.strip()


def clean_amount_to_float(text):
    """Return float or np.nan"""
    if text is None:
        return np.nan
    s = str(text).strip()
    if s == '':
        return np.nan
    s = s.replace('(', '-').replace(')', '')
    s = re.sub(r'[^\d\-,\.]', '', s)
    s = s.replace(',', '')
    try:
        return float(s)
    except Exception:
        return np.nan


def standardize_bank_columns(df):
    """Dynamically standardizes bank statement column names using keyword matching"""
    # Normalize column names
    df.columns = df.columns.str.strip().str.lower()

    # Define keyword-based mapping rules
    keyword_map = {
        'Value_Date': ['value date', 'value. date', 'val date', 'value'],
        'Transaction_Date': ['date/time', 'date', 'trans. date', 'transaction date', 'txn date', 'post date', 'posted date', 'trans. time'],
        'Reference': ['ref', 'reference', 'reference number', 'ref. number', 'Ref/Cheque No.', 'chq no', 'chq'],
        'Details': ['description', 'details', 'narration', 'remarks'],
        'Debit': ['withdrawal', 'debit', 'money out', 'pay out', 'debits', 'debit(₦)'],
        'Credit': ['deposit', 'credit', 'money in', 'pay in', 'credits', 'credit(₦)'],
        'Balance': ['balance', 'balance after(₦)'],
        'Channel': ['channel']
    }

    # Create a new mapping based on keyword matches
    new_columns = {}
    for col in df.columns:
        matched = False
        for standard, keywords in keyword_map.items():
            if any(kw in col for kw in keywords):
                new_columns[col] = standard
                matched = True
                break
        if not matched:
            new_columns[col] = col

    df = df.rename(columns=new_columns)
    return df


def fix_broken_cells(df):
    """Fix rows where transaction details are split across multiple rows"""
    merged_rows = []
    i = 0

    while i < len(df):
        current_row = df.iloc[i]

        # If this row has transaction data but next row is continuation
        if (i < (len(df) - 1) and
            pd.notna(current_row['Transaction_Date']) and (current_row['Transaction_Date'] != '') and
            (pd.isna(df.iloc[i + 1]['Transaction_Date']) or df.iloc[i + 1]['Transaction_Date'] == '')):

            # Merge with next row
            merged_remarks = str(current_row['Details']) + ' ' + str(df.iloc[i + 1]['Details'])
            merged_row = current_row.copy()
            merged_row['Details'] = merged_remarks
            merged_rows.append(merged_row)
            i += 2
        else:
            merged_rows.append(current_row)
            i += 1

    df_merged = pd.DataFrame(merged_rows).reset_index(drop=True)
    return df_merged


def clean_df(df):
    extras = ['Value_Date', 'Originating Branch']
    for col in extras:
        if col in df.columns:
            df = df.drop(col, axis=1)
    # Clean Debit/Credit amounts and convert to float
    for col in ['Debit', 'Credit', 'Balance']:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: float(clean_amount_to_float(x)) if x else np.nan)
            df[col] = df[col].fillna(0)

    # --- Handle merged Date+Reference cells ---
    if 'Transaction_Date' in df.columns and 'Reference' in df.columns:
        # Sometimes first 3 letters of Date repeat; remove duplicates
        df['Transaction_Date'] = df['Transaction_Date'].apply(lambda x: re.search(r'\d{1,2}[-/][A-Za-z]{3}[-/]\d{2,4}', str(x)).group(0)
                                      if re.search(r'\d{1,2}[-/][A-Za-z]{3}[-/]\d{2,4}', str(x)) else x)

    return df


def fix_broken_datetime(df):
    fixed_rows = []
    skip_next = False

    for i in range(len(df)):
        if skip_next:
            skip_next = False
            continue

        current_row = df.iloc[i].copy()
        current_val = str(current_row["Transaction_Date"]).strip()

        # Last row - cannot merge
        if i == len(df) - 1:
            fixed_rows.append(current_row)
            continue

        next_row = df.iloc[i+1].copy()
        next_val = str(next_row["Transaction_Date"]).strip()

        # Broken condition: date-only followed by time-only
        if is_date_only(current_val) and is_time_only(next_val):
            # Merge date + time
            current_row["Transaction_Date"] = current_val + " " + next_val

            # Merge other columns
            for col in df.columns:
                if col == "Transaction_Date":
                    continue
                v1 = str(current_row[col]) if pd.notna(current_row[col]) else ""
                v2 = str(next_row[col]) if pd.notna(next_row[col]) else ""
                if v2 and v2 != "nan":
                    current_row[col] = (v1 + " " + v2).strip()

            fixed_rows.append(current_row)
            skip_next = True

        else:
            fixed_rows.append(current_row)

    return pd.DataFrame(fixed_rows)
