import pandas as pd
from datetime import datetime
from src.database import statement_db
import logging

logger = logging.getLogger(__name__)


def analyze_bank_statement_from_db(df, session_id, search_query=None, top_n=10):
    """
    Analyze bank statement data from database DataFrame

    Args:
        df: DataFrame from database query
        session_id: Statement session ID
        search_query: Optional merchant search filter
        top_n: Limit results to top N entries

    Returns:
        dict: Analysis results in JSON format
    """
    try:
        # Ensure proper data types
        df = df.copy()
        df['transaction_date'] = pd.to_datetime(df['transaction_date'], errors='coerce')
        df['credit'] = pd.to_numeric(df['credit'], errors='coerce').fillna(0)
        df['debit'] = pd.to_numeric(df['debit'], errors='coerce').fillna(0)

        # Calculate total inflow and outflow
        total_inflow = float(df['credit'].sum())
        total_outflow = float(df['debit'].sum())

        # Apply search filter if provided
        if search_query:
            df = df[df['merchant_beneficiary'].str.contains(search_query, case=False, na=False)]

        # Group by category and merchant
        grouped_data = []

        for (label, merchant), group in df.groupby(['label', 'merchant_beneficiary']):
            # Current period stats
            current_amount = float(group['debit'].sum() if 'debit' in group.columns else 0)
            current_count = int(len(group))

            # Get all transactions for this merchant (for before/after comparison)
            all_merchant_transactions = statement_db.get_transactions(
                session_id,
                limit=999999,
                offset=0,
                filters={'category': label, 'merchant': merchant}
            )

            # Note: Before/after calculations would need date filters
            # For now, we'll return 0 for before/after
            # You can enhance this by passing start_date/end_date to the function

            grouped_data.append({
                'Category': label,
                'Name': merchant,
                'Amount': current_amount,
                'No_of_trans': current_count,
                'Amount_before': 0.0,  # Can be calculated if dates provided
                'No_of_trans_before': 0,
                'Amount_after': 0.0,  # Can be calculated if dates provided
                'No_of_trans_after': 0
            })

        # Convert to DataFrame for sorting
        result_df = pd.DataFrame(grouped_data)

        # Sort by amount and limit
        if not result_df.empty:
            result_df = result_df.sort_values('Amount', ascending=False).head(top_n)

        # Prepare response
        response = {
            'cards': {
                'total_inflow': total_inflow,
                'total_outflow': total_outflow,
                'net_flow': total_inflow - total_outflow
            },
            'table_data': result_df.to_dict('records')
        }

        return response

    except Exception as e:
        logger.error(f"❌ Analysis error: {e}", exc_info=True)
        raise


def get_detailed_transactions_from_db(session_id, category, merchant,
                                     start_date=None, end_date=None,
                                     period_type='current', transaction_type='outflow'):
    """
    Get detailed transactions from database for specific merchant/category

    Args:
        session_id: Statement session ID
        category: Transaction category/label
        merchant: Merchant/beneficiary name
        start_date: Filter start date
        end_date: Filter end date
        period_type: 'current', 'before', or 'after'
        transaction_type: 'inflow' or 'outflow'

    Returns:
        list: List of transaction dictionaries
    """
    try:
        logger.info(f"🔍 Getting transactions - Category: {category}, Merchant: {merchant}, Period: {period_type}")

        # Build filters
        filters = {
            'category': category,
            'merchant': merchant,
            'transaction_type': transaction_type
        }

        # Add date filters based on period type
        if period_type == 'current':
            if start_date:
                filters['start_date'] = start_date
            if end_date:
                filters['end_date'] = end_date
        elif period_type == 'before' and start_date:
            # Get all transactions before start_date
            filters['end_date'] = start_date
            # We'll need to manually filter out start_date in the query
        elif period_type == 'after' and end_date:
            # Get all transactions after end_date
            filters['start_date'] = end_date
            # We'll need to manually filter out end_date in the query

        # Get transactions from database
        df = statement_db.get_transactions(
            session_id,
            limit=999999,
            offset=0,
            filters=filters
        )

        # Additional date filtering for before/after periods
        if not df.empty:
            df['transaction_date'] = pd.to_datetime(df['transaction_date'], errors='coerce')

            if period_type == 'before' and start_date:
                start_dt = pd.to_datetime(start_date)
                df = df[df['transaction_date'] < start_dt]
            elif period_type == 'after' and end_date:
                end_dt = pd.to_datetime(end_date)
                df = df[df['transaction_date'] > end_dt]

        logger.info(f"✅ Found {len(df)} transactions")

        # Format response
        detailed_data = []
        amount_column = 'credit' if transaction_type == 'inflow' else 'debit'

        for _, row in df.iterrows():
            # Handle date formatting
            trans_date = row['transaction_date']
            if pd.notna(trans_date):
                if hasattr(trans_date, 'strftime'):
                    formatted_date = trans_date.strftime('%d-%b-%y')
                else:
                    formatted_date = str(trans_date)
            else:
                formatted_date = 'N/A'

            detailed_data.append({
                'transaction_date': formatted_date,
                'value_date': str(row.get('value_date', '')),
                'channel': str(row.get('channel', '')),
                'details': str(row.get('details', '')),
                'amount': float(row.get(amount_column, 0)),
                'balance': float(row.get('balance', 0))
            })

        return detailed_data

    except Exception as e:
        logger.error(f"❌ Get detailed transactions error: {e}", exc_info=True)
        raise


def get_spending_trends(session_id, start_date=None, end_date=None,
                       group_by='month', category=None):
    """
    Get spending trends over time from database

    Args:
        session_id: Statement session ID
        start_date: Optional start date filter
        end_date: Optional end date filter
        group_by: 'day', 'week', 'month', or 'year'
        category: Optional category filter

    Returns:
        dict: Trends data
    """
    try:
        filters = {}
        if start_date:
            filters['start_date'] = start_date
        if end_date:
            filters['end_date'] = end_date
        if category:
            filters['category'] = category

        df = statement_db.get_transactions(session_id, limit=999999, offset=0, filters=filters)

        if df.empty:
            return {'trends': []}

        df['transaction_date'] = pd.to_datetime(df['transaction_date'], errors='coerce')

        # Group by time period
        if group_by == 'day':
            df['period'] = df['transaction_date'].dt.date
        elif group_by == 'week':
            df['period'] = df['transaction_date'].dt.to_period('W')
        elif group_by == 'month':
            df['period'] = df['transaction_date'].dt.to_period('M')
        elif group_by == 'year':
            df['period'] = df['transaction_date'].dt.to_period('Y')

        # Aggregate data
        trends = df.groupby('period').agg({
            'credit': 'sum',
            'debit': 'sum',
            'balance': 'last'
        }).reset_index()

        trends['period'] = trends['period'].astype(str)
        trends['net'] = trends['credit'] - trends['debit']

        return {
            'trends': trends.to_dict('records'),
            'group_by': group_by
        }

    except Exception as e:
        logger.error(f"❌ Trends error: {e}", exc_info=True)
        raise
