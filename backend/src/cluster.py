import numpy as np
import re
import pandas as pd
def classify_fidelity_transactions(df_clustered):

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
    df_clustered.loc[mask_cluster34, 'Label'] = 'Unlabeled'
    df_clustered.loc[mask_cluster34, 'Merchant/Beneficiary'] = 'PAYDAY LOAN'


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

def classify_gt_transactions(row):
    description = str(row['Details']).upper().replace('\n',' ')
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    charges = ('CHARGE','NIP CHARGE','TELCO CHARGE', 'SMS ALERT CHARGE',
              'AIRTIME PURCHASE', 'ELECTRONIC MONEY TRANSFER LEVY', 'VAT', 'COMMISSION GTBANK')
    # ================= TRANSFER PATTERNS =================

    # Pattern 1a: TRANSFER BETWEEN CUSTOMERS MBANKING - MOVED TO TOP
    if 'TRANSFER BETWEEN CUSTOMERS MBANKING' in description and 'ANY ACCOUNT TRANSFER FROM' in description:
        if credit > 0:  # Money IN
            label = 'Transfer(In)'
            # Extract sender name from "from NAME to" pattern
            match = re.search(r'ANY ACCOUNT TRANSFER FROM\s+([A-Z][A-Z\s\-,\.]+?)\s+TO\s+[A-Z]', description)
            merchant = match.group(1).strip() if match else 'Transfer Customer'
        elif debit > 0:  # Money OUT
            label = 'Transfer(Out)'
            merchant = 'Transfer Customer'

    # Pattern 1: TRANSFER BETWEEN CUSTOMERS Via USSD - "from NAME to NAME"
    elif 'TRANSFER BETWEEN CUSTOMERS VIA USSD' in description:
        if credit > 0:  # Money IN
            label = 'Transfer(In)'
            match = re.search(r'FROM\s+([A-Z][A-Z\s\-,\.]+?)(?:\s+TO\s+[A-Z]|$)', description)
            merchant = match.group(1).strip() if match else 'Transfer Customer'
        elif debit > 0:  # Money OUT
            label = 'Transfer(Out)'
            match = re.search(r'TO\s+([A-Z][A-Z\s\-,\.]+?)(?:\s+FROM\s+[A-Z]|$)', description)
            merchant = match.group(1).strip() if match else 'Transfer Customer'

    # Pattern 2: TRANSFER BETWEEN CUSTOMERS with || or | | NAME REF: pattern (FIXED)
    elif 'TRANSFER BETWEEN CUSTOMERS' in description and 'REF:' in description and ('||' in description or '| |' in description):
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'

        # More flexible pattern to handle both || and | |
        match = re.search(r'\|\s*\|\s*([^|]+?)\s*REF\:', description)
        if match:
            merchant = match.group(1).strip()
            # Handle Palmpay special cases
            if any(x in merchant for x in ['PALMPAY', 'PALM PAY', 'PAL MPAY', 'PALMP AY']):
                if merchant in ['PALMPAY', 'PALM PAY', 'PAL MPAY', 'PALMP AY']:
                    # Extract from first part
                    name_match = re.search(r'\|([^|]+?)\|', description)
                    merchant = name_match.group(1).strip() if name_match else merchant
                elif 'PALMPAY -' in merchant:
                    name_match = re.search(r'PALMPAY\s*-\s*([^:]+)', merchant)
                    merchant = name_match.group(1).strip() if name_match else merchant

    # Pattern 3: NIBSS Instant Payment Outward - "TO NAME /amount/"
    elif 'NIBSS INSTANT PAYMENT OUTWARD' in description:
        if debit > 0:
            label = 'Transfer(Out)'
            match = re.search(r'TO\s+(.+?)\s+/\d+\.\d+', description)
            merchant = match.group(1).strip() if match else 'Transfer Customer'

    # Pattern 4: TRANSFER BETWEEN CUSTOMERS Via GTWorld - "from NAME to NAME"
    elif 'TRANSFER BETWEEN CUSTOMERS VIA GTWORLD' in description:
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'FROM\s+([A-Z][A-Z\s\-,\.]+?)\s+TO\s+[A-Z]', description)
            merchant = match.group(1).strip() if match else 'Transfer Customer'
        elif debit > 0:
            label = 'Transfer(Out)'
            match = re.search(r'TO\s+([A-Z][A-Z\s\-,\.]+?)$', description)
            merchant = match.group(1).strip() if match else 'Transfer Customer'

    # Pattern 5: TRANSFER BETWEEN CUSTOMERS with "FRM NAME TO" pattern
    elif 'TRANSFER BETWEEN CUSTOMERS' in description and 'FRM' in description and 'TO' in description:
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'FRM\s+([A-Z][A-Z\s]+?)\s+TO\s+[A-Z]', description)
            merchant = match.group(1).strip() if match else 'Transfer Customer'
        elif debit > 0:
            label = 'Transfer(Out)'
            match = re.search(r'TO\s+([A-Z][A-Z\s]+?)(?:\s*\||\s*$)', description)
            merchant = match.group(1).strip() if match else 'Transfer Customer'

    # Pattern 6: ATM/POS ACCOUNT TO ACCOUNT TRANSFER
    elif 'ATM/POS ACCOUNT TO ACCOUNT TRANSFER' in description:
        if credit > 0:
            label = 'POS Transfer(In)'
            # Try multiple patterns
            qr_match = re.search(r'QR TRF FRM\s+([A-Z][A-Z\s\-,\.]+?)(?:;|$)', description)
            if qr_match:
                merchant = qr_match.group(1).strip()
            else:
                to_match = re.search(r'([A-Z][A-Z\s\-,\.]+?)\s+TO\s*$', description)
                if to_match:
                    merchant = to_match.group(1).strip()
                else:
                    frm_match = re.search(r'FRM\s+([A-Z][A-Z\s\-,\.]+?)(?:;|$)', description)
                    if frm_match:
                        merchant = frm_match.group(1).strip()
                    else:
                        last_part = description.split(';')[-1].strip()
                        if last_part and not last_part.startswith('USD :NIP'):
                            name_match = re.search(r'^([A-Z][A-Z\s\-,\.]+?)(?:\s+\d|$)', last_part)
                            merchant = name_match.group(1).strip() if name_match else 'POS Customer'
                        elif last_part.startswith('USD :NIP'):
                            name_match = re.search(r'USD :NIP\s+([A-Z][A-Z\s\-,\.]+?)(?:\s+\d|$)', description)
                            merchant = name_match.group(1).strip() if name_match else 'POS Customer'

    # Pattern 12: POS Transfer(In) - Handle the specific formats from your data
    elif 'ATM/POS ACOUNT TO ACCOUNT TRANSFER' in description and credit > 0:
        label = 'POS Transfer(In)'

        # Format 1: QR TRF FRM NAME (most common in your examples)
        if 'QR TRF FRM' in description:
            qr_match = re.search(r'QR TRF FRM\s+([A-Z][A-Z\s\-,\.]+?)(?:;|$)', description)
            merchant = qr_match.group(1).strip() if qr_match else 'POS Customer'

        # Format 2: USD :NIP NAME
        elif 'USD :NIP' in description:
            usd_match = re.search(r'USD :NIP\s+([A-Z][A-Z\s\-,\.]+?\s+[A-Z][A-Z\s\-,\.]*?)(?:\s+\d|$)', description)
            merchant = usd_match.group(1).strip() if usd_match else 'POS Customer'

        # Format 3: NAME to (like "PETERSIDE, TAMUNOIBIM to")
        elif ' to' in description:
            to_match = re.search(r';\s*([A-Z][A-Z\s\-,\.]+?)\s+to\s*$', description)
            merchant = to_match.group(1).strip() if to_match else 'POS Customer'

        else:
            merchant = 'POS Customer'

    # ================= CHARGE PATTERNS =================
   # Pattern 7: NIP CHARGE (updated - more general)
    elif any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    # Pattern 8: VALUE ADDED TAX (updated)
    elif re.search(r'VALUE\s+ADDED\s+TAX', description):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'


    # Pattern 11: COMMISSION CHARGES
    # elif re.search(r'COMMISSION\s+GTBANK\s+TRANSFER\s+COMMISSION', description):
    #     label = 'Others'
    #     merchant = 'Airtime/SMS/Charges'


    # Pattern 17: FUNDS TRANSFER
    elif 'FUNDS TRANSFER' in description:
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        # merchant remains 'Unlabeled'



    return pd.Series([label, merchant])

def classify_access_transactions(row):
    description = str(row['Details']).upper().replace("\n", " ")
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    # ================= ACCESS BANK PATTERNS =================
    charges = ('ELECTRONIC MONEY TRANSFER LEVY','VAT','COMMISSION','SMS ALERT FEE','AIRTIME','MOBILE BILLS PYMT','CARD ISSUANCE FEE'
                ,'CARD', 'GLO','AIRTEL','MTN','9MOBILE', 'WHT ON CREDIT INTEREST')
    #
    if any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif 'MOBILE TRF TO' in description:
        if debit > 0:
            label = 'Transfer(Out)'
            merchant = description.split('/')[-1].strip()

    # Transfers out
    elif re.search(r'^TRF(\/\/|\/[^/]*\/)FRM', description):
        if debit > 0:
            label = 'Transfer(Out)'
        receiver_match = re.search(r'TO\s+([A-Z\s]+)-', description)
        merchant = receiver_match.group(1).strip() if receiver_match else 'Unlabeled'

    # Transfer In
    elif re.search(r'^TRF(\/\/|\/[^/]*\/)TO', description):
        if credit > 0:
            label = 'Transfer(In)'
        sender_match = re.search(r'FROM\s+([A-Z\s]+)-', description)
        merchant = sender_match.group(1).strip() if sender_match else 'Unlabeled'

    elif re.search(r'^[^/]+/[^/]+(?:/[^/]+)*$', description):   #^[^/]+/[^/]+(/[^/]+)?$
        if credit > 0:
            label = 'Transfer(In)'
        merchant = description.split('/')[0]

    elif 'ATM WDL'in description:
        label = 'ATM Withdrawal'
        # merchant = '.'
    elif 'POS/WEB PMT' in description:
        label = 'Web payment'
        match = re.search(r'PMT\s+([A-Za-z0-9\s]+?)\s*\d+[A-Z]*$', description)
        merchant = match.group(1).strip() if match else 'Unlabeled'
    elif 'CREDIT INTEREST CAPITIZATION' in description:
        label = 'Bank Interest'

    return pd.Series([label, merchant])

def classify_fbn_transactions(row):
    description = str(row['Details']).upper().replace('\n',' ')
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    # ================= FIRST BANK PATTERNS =================

    if 'ELEC MONEY TRSF LEVY' in description or 'ELECTRONIC MONEY TRANSFER LEVY' in description:
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif 'FIP:' in description:
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'

        if 'FIP:MB:' in description:
            match = re.search(r'FIP:MB:([^/]+)/([^/\n]+(?:\n[^/\n]+)*?)(?=/|$)', description)
            merchant = match.group(2).replace('\n', ' ').strip() if match else 'Unlabeled'
        # # Extract merchant based on FIP type
        elif 'FIP:VMB/FINCRA/' in description and 'SENT FROM' in description:
            # For Fincra transfers, extract name after "SENT FROM"
            match = re.search(r'SENT FROM ([A-Z][A-Z\s]+?)(?:\n|/)', description)
            merchant = match.group(1).strip() if match else 'Fincra Customer'
        elif 'FIP:/TRF/' in description and 'SENT -FROM-' in description:
            # For TRF transfers, extract name after "SENT -FROM-"
            match = re.search(r'SENT -FROM- ([A-Z][A-Z\s]+?)(?:\s|$)', description)
            merchant = match.group(1).strip() if match else 'TRF Customer'

        elif 'FIP:PLP/' in description and 'PALMPAY' in description:
            # For Palmpay transfers, extract name after "PALMPAY - " or "PALMPAY/"
            if 'PALMPAY - ' in description:
                match = re.search(r'PALMPAY - ([A-Z][A-Z\s]+?)(?:\n|/)', description)
                merchant = match.group(1).strip() if match else 'PalmPay Customer'
            else:
                match = re.search(r'PALMPAY/([A-Z][A-Z\s\n]+?)(?:\n|/)', description)
                merchant = match.group(1).replace('\n', ' ').strip() if match else 'PalmPay Customer'
        elif 'FIP:ACC/' in description:
            # For FIP:ACC/ extract name after ACC/ and before /
            match = re.search(r'FIP:ACC/([^/]+)', description)
            merchant = match.group(1).strip() if match else 'Access Bank Customer'
        elif 'FIP:/' in description:
            # For FIP:/ (no bank code) extract name after FIP:/ and before /
            match = re.search(r'FIP:/([^/]+)', description)
            merchant = match.group(1).strip() if match else 'FIP Customer'
        elif re.search(r'FIP:[A-Z]+/', description):
            # For ALL FIP bank codes, extract name after bank code and before / (allow spaces)
            match = re.search(r'FIP:[A-Z]+/([^/]+)', description)
            merchant = match.group(1).strip() if match else 'FIP Customer'
        else:
            # For other FIP patterns, extract after FIP: and before / or space
            match = re.search(r'FIP:([^/\s]+)', description)
            merchant = match.group(1).strip() if match else 'FIP Customer'

    elif 'FBNMOBILE:' in description:
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        # Extract sender name after FBNMOBILE: and before / or newline
        match = re.search(r'FBNMOBILE:([^/\n]+)', description)
        merchant = match.group(1).strip() if match else 'FBNMobile Customer'

    elif 'FIP CHARGES' in description or 'VAT' in description or 'CARD MNTCE':
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif 'FIP:MB:' in description:
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        # Extract name between first / and second / or newline
        match = re.search(r'FIP:MB:[A-Z]+/([^/\n]+)', description)
        merchant = match.group(1).strip() if match else 'FIP Customer'

    elif 'QS' in description and ':TRF:' in description:
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        # Extract name after :TRF: and before / or newline
        match = re.search(r':TRF:([^/\n]+)', description)
        merchant = match.group(1).strip() if match else 'QS Customer'

    elif 'AIRTIME' in description:
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    return pd.Series([label, merchant])

def classify_stanbic_transactions(row):
    description = str(row['Details']).upper().replace("\n", " ")
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    # ================= STANBIC BANK PATTERNS =================
    charges = ('ELECTRONICLEVY', 'ELECTRONIC LEVY','VAT-FEE','ALERT CHARGE','NIP-FEE')
    # Pattern 0: Electronic Money Transfer Levy
    if any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    # Transfers
    elif re.search(r'^[^|]+\|([^|]+)\|', description):
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        match = re.search(r'^[^|]+\|([^|]+)\|', description)
        merchant = match.group(1) if match else 'Unlabeled'

    # Airtime purchases
    elif any(term in description for term in ('AIRTEL','GLO','MTN','9MOBILE','ETISALAT','AIRTIME')):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif 'INT.PD'in description:
        label = 'Others'
        merchant = 'Bank Interest'

    return pd.Series([label, merchant])

def classify_opay_transactions(row):
    description = str(row['Details']).upper().replace("\n", " ")
    debit = row['Debit']
    credit = row['Credit']
    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    # ================= OPAY PATTERNS =================
    charges = ('CHARGE', 'ELECTRONIC MONEY TRANSFER LEVY', 'CARD MAINTENANCE FEE')
    # Transfers
    if re.search(r'TRANSFER\s+(?:TO|FROM)\s+(.*?)\s*\|', description):
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        match = re.search(r'TRANSFER\s+(?:TO|FROM)\s+(.*?)\s*\|', description)
        merchant = match.group(1) if match else 'Unlabeled'

    # Charges
    elif any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif 'AUTO-SAVE' in description:
    # if debit > 0:
        label = 'Auto-save to OWealth'

    elif re.search(r'^(.*?)\s+TO\s+', description):
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'^(.*?)\s+TO\s+', description)
            merchant = match.group(1) if match else 'Unlabeled'

    elif 'OWEALTH INTEREST EARNED' in description:
        label = 'Others'
        merchant = 'OWealth Interest'

    elif 'REFUND' in description:
        if debit > 0:
            label = 'OWealth Refund'
    elif 'REVERSAL' in description:
        if credit > 0:
            label = 'Reversal'

    elif 'OWEALTH DEPOSIT' in description:
        if credit > 0:
            label = 'OWealth Deposit'

    elif 'OWEALTH WITHDRAWAL' in description or 'TRANSACTION PAYMENT' in description:
        if credit > 0 or debit > 0:
            label = 'OWealth Withdrawal'

    elif 'SPEND & SAVE' in description:
        if debit > 0:
            label = 'Spend & Save Deposit'

    elif 'LOAN' in description:
        if debit > 0:
            label = 'Loan Repayment'

    # Airtime purchases
    elif any(term in description for term in ('MOBILE DATA','AIRTIME','AIRTEL','GLO','MTN','9MOBILE','ETISALAT')):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'


    elif 'OPAY CARD PAYMENT' in description:
        if len(description.split('|')) > 1:
            merchant = description.split('|')[-1].strip()
        if debit > 0:
            label = 'Card Payment'


    return pd.Series([label, merchant])

def classify_globus_transactions(row):
    description = str(row['Details']).upper().replace("\n", " ")
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    # ================= GLOBUS BANK PATTERNS =================
    charges = ('CHARGE', 'STAMPDUTY','ELECTRONIC MONEY TRANSFER LEVY','VAT-FEE','SMSALERT','CARD MAINTENANCE FEE')
    # Pattern 0: Electronic Money Transfer Levy
    if any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    # Transfers
    elif re.search(r'^[^/]+/[^/]+/([^/]+)/', description):
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'^(?:(?:FT/[^/]+/)|(?:\d+/FT/[^/]+/[^/]+/))([A-Za-z\s]+?)\s*(?=/|:|$)', description)
            merchant = match.group(1) if match else 'Unlabeled'
        elif debit > 0:
            label = 'Transfer(Out)'
            match = re.search(r'^(?:[^/]*/){2,}([A-Za-z\s]+)(?:/|$)', description)
            merchant = match.group(1) if match else 'Unlabeled'

    # Airtime purchases
    elif any(term in description for term in ('AIRTIME','AIRTEL','GLO','MTN','9MOBILE','ETISALAT',)):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'


    return pd.Series([label, merchant])

def classify_zenith_transactions(row):
    description = str(row['Details']).upper().replace('\n',' ')
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    charges = ('NIP CHARGE + VAT', 'USSD SESSION CHARGE', 'AIRTIME PURCHASE','SMS NOTIFICATION CHARGE',
               'STAMP DUTY CHARGE','BALANCE ENQUIRY CHARGE', 'ON-US TRANSFER CHARGE VAT', 'ELECTRONIC MONEY TRANSFER LEVY',
                'CARD MAINTENANCE FEE', 'CAPITALIZED INTEREST CREDIT','CARD ISSUANCE FEE','VAT')

    # ================= TRANSFER PATTERNS =================
    if 'NIP CR/USSD/' in description:
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        # Extract name after NIP CR/USSD/ and before /
        match = re.search(r'NIP CR/USSD/([^/]+)', description)
        merchant = match.group(1).strip() if match else 'USSD Customer'

    elif re.search(r'NIP/(?:CR/|ABN/|PALM/|OPAY/|GTB/|FBN/|STB/|UBA/)', description):
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'

        # For PALM transfers, extract name after "Palmpay - "
        if 'NIP/PALM/' in description and 'PALMPAY - ' in description:
            match = re.search(r'PALMPAY - ([A-Z][A-Z\s]+)', description)
            merchant = match.group(1).strip() if match else 'PalmPay Customer'
        else:
            # For other NIP transfers, extract name after bank identifier
            match = re.search(r'NIP/(?:CR/|ABN/|PALM/|OPAY/|GTB/|FBN/|STB/|UBA/)([^/\n]+)', description)
            merchant = match.group(1).strip() if match else 'NIP Customer'

    elif 'NIP CR/' in description:
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        # Extract name after NIP CR/ and before / or newline
        match = re.search(r'NIP CR/([^/\n]+)', description)
        merchant = match.group(1).strip() if match else 'NIP Customer'

    #charges
    elif any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    # ISW POS Purchases
    elif ('ISW POS PRCHS-' in description) or ('ISW POS BILL PYT-' in description):
        if debit > 0:
            if 'POS PRCHS' in description:
                label = 'POS Purchase'
            else:
                label = 'POS Bill Payment'

        match = re.search(r'--([A-Z][A-Za-z\s\n]+?)(?=\s*(?:LA LANG|LL?A? LANG|\d{6,}|$))', description)
        merchant = match.group(1).replace('\n', ' ').strip() if match else 'POS Merchant'
        merchant = re.sub(r'^[A-Z]\s+', '', merchant)
        merchant = re.sub(r'\s+', ' ', merchant)

    # Internal transfers - TRF FRM NAME TO NAME
    elif 'TRF FRM' in description and ' TO ' in description:
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'TRF FRM ([A-Z][A-Z\s\n]+?) TO [A-Z]', description)
            merchant = match.group(1).replace('\n', ' ').strip() if match else 'Unlabeled'
        elif debit > 0:
            label = 'Transfer(Out)'
            match = re.search(r' TO ([A-Z][A-Z\s\n]+?)$', description)
            merchant = match.group(1).replace('\n', ' ').strip() if match else 'Unlabeled'

    # Online Purchase from Paystack
    elif 'ONLINE PURCHASE' in description and 'PAYSTACK' in description:
        label = 'Web Purchase'
        merchant = 'Paystack'

    # ISW Web Purchases - extract merchant after newline
    elif 'ISW WEB PRCHS-' in description:
        if credit > 0:
            label = 'Web Purchase'
        elif debit > 0:
            label = 'Web Purchase'
        match = re.search(r'--\s*([A-Za-z]+)_', description)
        merchant = match.group(1).replace('\n', ' ').strip() if match else 'Web Purchase'

    # NIP/STACK, NIP/STB, and NIP/TIPAY transfers
    elif re.search(r'NIP/(STACK|STB|TIPAY)/', description):
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        match = re.search(r'([A-Za-z0-9]+)', description)
        merchant = match.group(1).strip() if match else 'Unlabeled'

    #  ATM Withdrawals
    elif 'ISW ATM WDL-' in description:
        label = 'Withdrawal'
        # Extract location before LANG
        match = re.search(r'--(.*?)LANG-', description)
        merchant = match.group(1).strip() if match else 'ATM'


    return pd.Series([label, merchant])

def classify_wema_transactions(row):
    description = str(row['Details']).upper().replace('\n',' ')
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    charges = ('SMS ALERT CHARGES', 'VAT', 'COMM ALAT', 'AIRTIME', 'DATA', 'ELECTRONIC MONEY TRANSFER LEVY',
    'CARD ISSUANCE FEE', 'CARD MAINTENANCE FEE', 'STAMP DUTY')

    if any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif 'ALAT NIP TRANSFER TO' in description:
        if debit > 0:
            label ='Transfer(Out)'
        else:
            label ='Reversal'
    elif ('REVERSAL' in description) or ('REV:' in description):
        if credit > 0:
            label ='Reversal'

    elif 'ALAT TRANSFER' in description:
        if debit > 0:
            label = 'Transfer(In)'
        if credit > 0:
            label ='Transfer(Out)'
        match = re.search( r'ALAT TRANSFER (?:TO|FROM)\s+(\w+\s+\w+)', description)
        merchant = match.group(1) if match else 'Unlabeled'

    elif 'ALAT WEB BUY' in description:
        if debit > 0:
            label = 'Web Purchase'

    elif 'POS PURCHASE' in description:
        if debit > 0:
            label = 'POS Purchase'
        if credit > 0:
            label = 'POS Purchase Reversal'

    elif 'NIP:' in description:
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'NIP:([^-]+)-', description)
            merchant = match.group(1) if match else 'Unlabeled'

    elif 'ATM WD' in description:
        label = 'ATM Withdrawal'
        match = re.search(r'@([A-Za-z\s]+)', description)
        merchant = match.group(1) if match else 'Unlabeled'

    elif 'ATM TRF' in description:
        label = 'ATM Transfer'
        match = re.search(r'@([A-Za-z\s]+)', description)
        merchant = match.group(1) if match else 'Unlabeled'

    elif 'CASH WDR' in description:
        label = 'Cash Withdrawal'

    elif 'TRFFRM' in description:
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'TRFFRM\s+(.+?)\s+TO', description)
            merchant = match.group(1) if match else 'Unlabeled'

    elif 'LOAN REPAYMENT' in description:
        if debit > 0:
            label = 'Loan Repayment'

    elif 'LOAN DISBURSEMENT' in description:
        if credit > 0:
            label = 'Loan Disbursement'

    elif 'INT.PD' in description:
        label = 'Bank Interest'

    return pd.Series([label, merchant])

def classify_union_transactions(row):
    description = str(row['Details']).upper().replace('\n',' ')
    debit = row['Debit']
    credit = row['Credit']
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    charges = ('CHARGES + VAT', 'CHARGES','TELCO CHARGE', 'AIRTIME','SMS CHARGES','ELECTRONIC MONEY TRANSFER LEVY',
                'VAT','STAMP DUTY','CARD MAINTENANCE FEE', 'INTEREST CREDIT','CARD ISSUANCE FEE')

    if any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif 'TRANSFER TO' in description:
        if credit > 0:
            label = 'Transfer(In)'
        elif debit > 0:
            label = 'Transfer(Out)'
        if 'TRANSFER TO' in description:
            match = re.search(r'MOBILE/UNION TRANSFER TO\s+(.+)', description)
            merchant = match.group(1).strip() if match else 'Unlabeled'

    elif 'SALARY' in description:
        if credit > 0:
            label = 'Transfer(In)'
            merchant = 'Salary'

    return pd.Series([label, merchant])

def classify_moniepoint_transactions(row):
    description = str(row['Details']).upper().replace("\n", " ")
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    charges = ('CHARGES', 'NIP COMMISSION', 'NIP VAT', 'AIRTIME', 'STAMP DUTY', 'SMS CHARGES', 'ELECTRONIC MONEY TRANSFER LEVY',
    'CARD ISSUANCE FEE')
    #
    if any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    # Transfers out
    elif 'TRANSFER TO' in description:
        if debit > 0:
            label = 'Transfer(Out)'
        match = re.search(r'TRANSFER TO\s+((?:[a-zA-Z0-9\-\']+\s+){2}[a-zA-Z0-9\-\']+)', description)
        merchant = match.group(1) if match else 'Unlabeled'

    elif 'TRANSFER FROM' in description:
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'TRANSFER\s+FROM\s+(.+)', description, re.IGNORECASE)
            merchant = match.group(1).strip() if match else 'Unlabeled'

    elif re.search(r'From:\s*([A-Z\s]+?)(?=\s+To:|\s*$)', description, re.IGNORECASE):
            if credit > 0:
                label = 'Transfer(In)'
                match = re.search(r'From:\s*([A-Z\s]+?)(?=\s+To:|\s*$)', description, re.IGNORECASE)
                merchant = re.sub(r'\s+', ' ', match.group(1).strip())

    return pd.Series([label, merchant])

def classify_suntrust_transactions(row):
    description = str(row['Details']).upper().replace("\n", " ")
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    charges = ('CHARGES', 'NIP COMMISSION', 'NIP VAT', 'AIRTIME', 'STAMP DUTY', 'SMS CHARGES', 'ELECTRONIC MONEY TRANSFER LEVY',
    'CARD ISSUANCE FEE', 'INT.COLL')

    if any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    # Transfers out
    elif 'NIP OUTWARD TRANSFER' in description:
        if debit > 0:
            label = 'Transfer(Out)'
        try:
            merchant = description.split('|')[3]
        except:
            merchant = 'Unlabeled'

    elif 'NIP INWARD TRANSFER' in description:
        if credit > 0:
            label = 'Transfer(In)'
        try:
            merchant = description.split('|')[2].replace('TRANSFER FROM','').strip()
        except:
            merchant = 'Unlabeled'

    elif 'REVERSAL' in description:
        if credit > 0:
            label = 'Reversal'
            merchant = 'Unlabeled'

    elif 'CASH WITHD'in description:
        label = 'Cash Withdrawal'

    return pd.Series([label, merchant])

def classify_uba_transactions(row):
    description = str(row['Details']).upper().replace("\n", " ")
    debit = row['Debit']
    credit = row['Credit']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    # ================= ACCESS BANK PATTERNS =================
    charges = ('CHARGES', 'ACCT MAINT CHARGES', 'VAT', 'MOB TOP', 'STAMP DUTY', 'SMS CHARGES', 'STAMPDUTY', 'CARD MAINT','MASTERCARD', 'INT.COLL', 'WHT ON INTEREST',
    'INTEREST PAID','ELECTRONIC MONEY TRANSFER LEVY','AIRTIME', 'CARD ISSUANCE FEE')
    #
    if any(term in description for term in charges):
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif re.search(r'FROM\s+(.+?)\s+TO', description):
        if credit > 0:
            label = 'Transfer(In)'
            match = re.search(r'FROM\s+(.+?)\s+TO', description, re.IGNORECASE)
            merchant =  match.group(1) if match else 'Unlabeled'

    elif 'TNF-' in description:
        if credit > 0:
            label = 'Transfer(In)'
        match = re.search(r'TNF-([^/:]+)', description)
        merchant = match.group(1).strip() if match else 'Unlabeled'

    elif 'REV/MOB' in description:
        label = 'Reversal'

    elif 'MOB/UTO/' in description or 'MOB/UTU/' in description:
        if debit > 0:
            label = 'Transfer(Out)'
        if credit > 0:
            label = 'Transfer(In)'
        merchant = description.split('/')[2]

    elif 'MOB/BPT' in description or 'MOB/RBPT' in description:
        if debit > 0:
            label = 'Bill Payment'
            try:
                merchant = description.split('/')[4]
            except:
                merchant= 'Unlabeled'

    elif re.search(r'TRF.*FRM', description):
        if credit > 0:
            label = 'Transfer(In)'
        match = re.search(r'FRM\s+([A-Z\s]+)\s+TO\s+', description)
        merchant = match.group(1).strip() if match else 'Unlabeled'

    elif 'POS PUR' in description:
        if debit > 0:
            label = 'POS Purchase'
            match = re.search(r'-\s*([^/]+?)(?=\s*\d+\s*/|$)', description)
            merchant = match.group(1).strip() if match else 'Unlabeled'

    elif 'POS TRF' in description:
        if debit > 0:
            label = 'POS Transfer'
            match = re.search(r'-\s*([A-Za-z0-9\s,@-]+?)(?=\s+[0-9/]|/[0-9]|$)', description)
            merchant = match.group(1).strip() if match else 'Unlabeled'
            merchant = re.sub(r'([A-Za-z])[- ]?\d+$', r'\1', merchant).strip()

    elif 'WEB PUR' in description:
        if debit > 0:
            label = 'Web Purchase'
            match = re.search(r'-\s*([A-Za-z0-9\s]+?)(?=\s+[0-9/]|/[0-9]|$)', description)

    elif 'LOAN REPAYMENT' in description:
        if debit > 0:
            label = 'Loan Repayment'

    elif 'TRANSFER FROM' in description:
        if credit > 0:
            label = "Transfer(In)"
        match = re.search(r'TRANSFER FROM ([A-Za-z\s]+?)(?=\d|$)', description)
        merchant =  match.group(1).strip() if match else 'Unlabeled'

    elif 'CASH WITHD'in description or 'ATM CWD' in description:
        label = 'Cash Withdrawal'

    return pd.Series([label, merchant])

def classify_kuda_transactions(row):
    description = str(row['Details'])
    debit = row['Debit']
    credit = row['Credit']
    category = row['category']
    merch = row['to / from']

    # Initialize default values
    label = 'Unlabeled'
    merchant = 'Unlabeled'

    if category == 'bills' or category == 'airtime':
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'

    elif 'stamp duty' in description:
        label = 'Others'
        merchant = 'Airtime/SMS/Charges'
    elif 'reversal' in description:
        if credit > 0:
            label = 'Reversal'
            merchant = 'Unlabeled'

    elif category == "outward transfer":
        if debit > 0:
            label = 'Transfer(Out)'
        try:
            merchant = merch.split('/')[0].strip()
        except:
            merchant = 'Unlabeled'

    elif category == "inward transfer":
        if credit > 0:
            label = 'Transfer(In)'
        try:
            merchant = merch.split('/')[0].strip()
        except:
            merchant = 'Unlabeled'

    elif category == "web payment":
        label = 'Web Payment'
        match = re.search(r'^([a-zA-Z\s]+?)(?=\d|$)', description)
        merchant =  match.group(1).strip() if match else 'Unlabeled'

    elif category == "pos":
        label = "POS"
        merchant = description

    elif category == "local funds transfer":
        if credit > 0:
            label = "Transfer(In)"
        if debit > 0:
            label = "Transfer(Out)"
        try:
            merchant = merch.split('/')[0].strip()
        except:
            merchant = 'Unlabeled'

    elif category == "fixed savings":
        label ="Fixed savings"
        merchant = re.sub(r'[\s\-]*\d+$', '', description)


    return pd.Series([label, merchant])

def cluster_and_label_transactions(df, bank):
    df_clustered = df.copy()
    df_clustered['Label'] = 'Unlabeled'
    df_clustered['Merchant/Beneficiary'] = 'Unlabeled'

    if bank.upper() == 'GTB':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_gt_transactions, axis=1)

    elif bank.upper() == 'FIDELITY':
        df_clustered = classify_fidelity_transactions(df_clustered)

    elif bank.upper() == 'FBN':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_fbn_transactions, axis=1)

    elif bank.upper() == 'ZENITH':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_zenith_transactions, axis=1)

    elif bank.upper() == 'ACCESS':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_access_transactions, axis=1)

    elif bank.upper() == 'WEMA':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_wema_transactions, axis=1)

    elif bank.upper() == 'UBA':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_uba_transactions, axis=1)

    elif bank.upper() == 'STANBIC':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_stanbic_transactions, axis=1)

    elif bank.upper() == 'OPAY':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_opay_transactions, axis=1)

    elif bank.upper() == 'UNION':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_union_transactions, axis=1)

    elif bank.upper() == 'MFB':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_moniepoint_transactions, axis=1)

    elif bank.upper() == 'KUDA':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_kuda_transactions, axis=1)

    elif bank.upper() == 'SUNTRUST':
        df_clustered[['Label', 'Merchant/Beneficiary']] = df_clustered.apply(classify_suntrust_transactions, axis=1)


    return df_clustered
