import numpy as np
import re

def cluster_and_label_transactions(df):
    df_clustered = df.copy()
    # Ensure string dtype to avoid float issues
    df_clustered['Label'] = 'Unlabeled'
    df_clustered['Merchant/Beneficiary'] = 'Unlabeled'
    df_clustered['Merchant/Beneficiary'] = df_clustered.get('Merchant/Beneficiary', '').astype(str)
    # =========================
    # 🔹 CLUSTER 0: Transfers (Out) - ONB TRF TO
    # =========================
    mask_transfer_out = df_clustered['Details'].str.contains(r'\bONB\s+TRF\s+TO\b', case=False, regex=True)

    df_clustered.loc[mask_transfer_out, 'Label'] = 'Transfer(Out)'
    df_clustered.loc[mask_transfer_out, 'Merchant/Beneficiary'] = (
        df_clustered.loc[mask_transfer_out, 'Details']
        .str.extract(r'ONB TRF TO\s+(.*)', expand=False)
        .astype(str)
        .str.strip()
    )


    # ===== Cluster 1: SMS Alerts =====
    mask_sms = df_clustered['Details'].str.contains(r'\bSMS\s+ALERT\s+CH(?:ARGES|RG)\b', case=False, regex=True)
    df_clustered.loc[mask_sms, 'Label'] = 'Others'
    df_clustered.loc[mask_sms, 'Merchant/Beneficiary'] = 'Airtime/Bill/Service Charge'

    # 🔹 CLUSTER 2: Company Payment
    # Expanded Company Payment pattern
    company_pattern = (
        r'\b(?:PAYROLL|SALARY|REIMBURSABLES?|REIMBURSE|REFENG\d*|WK\s?\d+|'
        r'DISBURSEMENT(?:\s+CREDIT)?|COMPANY|ENTERPRISES|LTD|LIMITED)\b'
    )

    mask_company = df_clustered['Details'].str.contains(company_pattern, case=False, regex=True)

    df_clustered.loc[mask_company, 'Label'] = 'Company Payment'

    # Extract company name (everything before the first slash) or fallback to Not Available
    df_clustered.loc[mask_company, 'Merchant/Beneficiary'] = (
        df_clustered.loc[mask_company, 'Details']
        .str.extract(r'^([A-Z0-9 ]{3,}(?:LTD|LIMITED|NIGERIA|ENTERPRISES|)?)', expand=False)
        .fillna('Not Available')
        .str.strip()
    )


    # ===== Cluster 3: Airtime/Bill/Service Charge =====
    cluster3_pattern = r'(?:ringo|isec|etransact|ekedc|onbcharges|bill\.easy|charges?)'
    mask_cluster3 = df_clustered['Details'].str.contains(cluster3_pattern, flags=re.IGNORECASE, regex=True)
    df_clustered.loc[mask_cluster3, ['Label', 'Merchant/Beneficiary']] = ['Others', 'Airtime/Bill/Service Charge']

    # ===== Cluster 4: Electronic Money Transfer Levy =====
    cluster4_pattern = r'\bELECTRONIC\s+MONEY\s+TRANSFER\s+LEVY\b'
    mask_cluster4 = df_clustered['Details'].str.contains(cluster4_pattern, flags=re.IGNORECASE, regex=True)
    df_clustered.loc[mask_cluster4, ['Label', 'Merchant/Beneficiary']] = ['Others', 'Airtime/Bill/Service Charge']

    # ===== Cluster 6: DATAPEX / Utility Payments =====
    cluster6_pattern = r'\bDATAPEX(?:\s+TECH|(?:\s+DRIFTY\s+TECHNOLOGIES)?)?\b'
    mask_cluster6 = df_clustered['Details'].str.contains(cluster6_pattern, flags=re.IGNORECASE, regex=True)
    df_clustered.loc[mask_cluster6, ['Label', 'Merchant/Beneficiary']] = ['Others', 'Airtime/Bill/Service Charge']

    # =========================
    # 🔹 CLUSTER 7: Airtime / Session / USSD Fees
    # =========================
    session_pattern = r'\b(?:USSD|SESSION\s+FEE|AIRTIME|TELCO|DATA|GLO|MTN|AIRTEL|9MOBILE|ETISALAT)\b'

    mask_session = df_clustered['Details'].str.contains(session_pattern, case=False, regex=True)
    mask_session = mask_session & ~mask_company  # prevent overlap with company payments

    df_clustered.loc[mask_session, 'Label'] = 'Others'
    df_clustered.loc[mask_session, 'Merchant/Beneficiary'] = 'Airtime/Bill/Service Charge'

    # =========================
    # 🔹 CLUSTER 8: Transfer (In) - Robust
    transfer_in_pattern = r'(?:TRANSFER|TRF|USSD|NIP|MOB)'

    # Mask for transfers in
    mask_transfer_in = df_clustered['Details'].str.contains(transfer_in_pattern, case=False, regex=True)

    # Exclude conflicts
    mask_transfer_in = mask_transfer_in & ~mask_company & ~mask_session & ~mask_transfer_out  # <-- exclude Cluster 0

    # Exclude ELECTRONIC MONEY TRANSFER explicitly
    mask_transfer_in = mask_transfer_in & ~df_clustered['Details'].str.contains(r'\bELECTRONIC MONEY TRANSFER\b', case=False, regex=True)
    # Label them
    df_clustered.loc[mask_transfer_in, 'Label'] = 'Transfer (In)'

    # Extract recipient/sender names robustly
    df_clustered.loc[mask_transfer_in, 'Merchant/Beneficiary'] = (
        df_clustered.loc[mask_transfer_in, 'Details']
        # Case 1: After TRANSFER or TRF keywords
        .str.extract(r'(?:TRANSFER\s+(?:TO|FROM)|TRF\s+FOR\s+CUSTOMER|TRF\s+FROM)?[:/\\]?\s*([A-Z]{2,}(?:\s+[A-Z]{2,}){0,2})', expand=False)
        # Case 2: After NIP/MOB/USSD keyword
        .fillna(
            df_clustered.loc[mask_transfer_in, 'Details']
            .str.extract(r'\b(?:NIP|USSD|MOB)[A-Z\s]*[:/\\]?\s*([A-Z]{2,}(?:\s+[A-Z]{2,}){0,2})', expand=False)
        )
        # Case 3: Fallback: first two or three consecutive uppercase words (likely a name)
        .fillna(
            df_clustered.loc[mask_transfer_in, 'Details']
            .str.extract(r'\b([A-Z]{2,}(?:\s+[A-Z]{2,}){1,2})\b', expand=False)
        )
        .str.strip()
    )
    # Fallback for missing
    df_clustered['Merchant/Beneficiary'] = (
        df_clustered['Merchant/Beneficiary'].replace('', 'Not Available')
    )

    # =========================
    # 🔹 CLUSTER 9: Federal / Government Payments
    # =========================
    # Pattern for extraction (capture the merchant/beneficiary)
    cluster9_extract_pattern = r'/([A-Z\s]+):'

    # Non-capturing pattern for str.contains to avoid warning
    cluster9_contains_pattern = r'/[A-Z\s]+:'

    # Mask for rows matching the pattern AND having Credit > 0
    mask_cluster9 = df_clustered['Details'].str.contains(cluster9_contains_pattern, flags=re.IGNORECASE, regex=True) & (df_clustered['Credit'] > 0)

    # Assign Label
    df_clustered.loc[mask_cluster9, 'Label'] = 'Transfer (In)'

    # Extract Merchant/Beneficiary
    df_clustered.loc[mask_cluster9, 'Merchant/Beneficiary'] = (
        df_clustered.loc[mask_cluster9, 'Details']
        .str.extract(cluster9_extract_pattern, expand=False)
        .str.strip()
    )
    # =========================
    # 🔹 CLUSTER 11: Card Maintenance / Issuance Fees
    # =========================
    cluster11_pattern = r'\b(?:CARD\s+MTCE\s+FEE|ISSUANCE\s+FEE|VERVE\s+CARD|VISA\s+CARD)\b'

    mask_cluster11 = df_clustered['Details'].str.contains(cluster11_pattern, flags=re.IGNORECASE, regex=True)

    df_clustered.loc[mask_cluster11, ['Label', 'Merchant/Beneficiary']] = ['Others', 'Airtime/Bill/Service Charge']

    # =========================
    # 🔹 CLUSTER 15: Withdrawals / ATM Transactions
    # =========================
    cluster15_pattern = r'\b(?:WITHDRAWAL\s+BY|ATM\s+(?:REMOTE\s+)?WDR|ATM\s+WITHDRAWAL|ATM\s+TRANSFER)\b'

    mask_cluster15 = df_clustered['Details'].str.contains(cluster15_pattern, flags=re.IGNORECASE, regex=True)

    df_clustered.loc[mask_cluster15, ['Label', 'Merchant/Beneficiary']] = ['Withdrawal', 'Self']
    # =========================
    # 🔹 CLUSTER 18: Purchases / Merchant Payments
    # =========================
    cluster18_pattern = r'\bPURCHASE\b'

    mask_cluster18 = df_clustered['Details'].str.contains(cluster18_pattern, case=False, regex=True)

    df_clustered.loc[mask_cluster18, 'Label'] = 'Others'

    # Extract merchant/beneficiary: text after '-' and before first space
    df_clustered.loc[mask_cluster18, 'Merchant/Beneficiary'] = (
        df_clustered.loc[mask_cluster18, 'Details']
        .str.extract(r'-(\S+)', expand=False)
        .str.strip()
        .fillna('Not Available')
    )


    # ===== Cluster 11: Remitter Debit =====
    # Pattern for extraction (capture everything after the second colon)
    cluster11_extract_pattern = r'TR:[^:]+:(.*)'

    # Non-capturing pattern for str.contains to avoid warning
    cluster11_contains_pattern = r'TR:[^:]+:'

    # Mask for rows matching the pattern AND having Debit > 0
    mask_remitter = df_clustered['Details'].str.contains(cluster11_contains_pattern, flags=re.IGNORECASE, regex=True) & (df_clustered['Debit'] > 0)

    # Assign Label
    df_clustered.loc[mask_remitter, 'Label'] = 'Remitter'

    # Extract Merchant/Beneficiary
    df_clustered.loc[mask_remitter, 'Merchant/Beneficiary'] = (
        df_clustered.loc[mask_remitter, 'Details']
        .str.extract(cluster11_extract_pattern, expand=False)
        .str.strip()
    )

    # ===== Cluster 34: Payday Loan Transactions =====
    cluster34_pattern = r'PAYDAY LOAN'  # match anything with 'PAYDAY LOAN'

    # Mask for rows containing the pattern
    mask_cluster34 = df_clustered['Details'].str.contains(cluster34_pattern, flags=re.IGNORECASE, regex=True)

    # Assign Label and Merchant/Beneficiary
    df_clustered.loc[mask_cluster34, 'Label'] = 'Loan'
    df_clustered.loc[mask_cluster34, 'Merchant/Beneficiary'] = 'Fidelity Bank'


    # 🔹 CLUSTER 35: Electronic Money Transfer / Others
    emt_pattern = r'\b(?:ELECTRONIC MONEY TRANSFER|EMT|E-MONEY TRANSFER)\b'

    mask_emt = df_clustered['Details'].str.contains(emt_pattern, case=False, regex=True)
    # Exclude conflicts if needed
    mask_emt = mask_emt & ~mask_company & ~mask_session & ~mask_transfer_in  # Exclude other clusters

    # Label them
    df_clustered.loc[mask_emt, 'Label'] = 'Airtime/Bill/Service Charge'
    df_clustered.loc[mask_emt, 'Merchant/Beneficiary'] = 'Airtime/Bill/Service Charge'

    # ===== Fill Remaining =====
    df_clustered['Label'] = df_clustered['Label'].replace('nan', np.nan).fillna('Others')
    df_clustered['Merchant/Beneficiary'] = df_clustered['Merchant/Beneficiary'].replace('nan', np.nan).fillna('Others')

    return df_clustered
