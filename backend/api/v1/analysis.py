from flask import Blueprint, request, jsonify
from src.auth_service import token_required
from src.database import statement_db
import logging
import pandas as pd

logger = logging.getLogger(__name__)

analysis_bp = Blueprint('analysis', __name__, url_prefix='/api/v1/analysis')


@analysis_bp.route('/<session_id>/summary', methods=['POST'])
@token_required
def analyze_summary(current_user, session_id):
    """
    Get comprehensive analysis summary from DATABASE

    Headers:
    Authorization: Bearer <access_token>

    Request Body:
    {
        "start_date": "2025-01-01",
        "end_date": "2025-12-31",
        "category": "Transfer(Out)",
        "transaction_type": "outflow",
        "search_query": "GTB",
        "top_n": 5
    }
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Get analysis parameters
        data = request.get_json() or {}
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        category = data.get('category')
        transaction_type = data.get('transaction_type', 'outflow')
        search_query = data.get('search_query')
        top_n = int(data.get('top_n', 10))

        # Load ALL data first
        df = statement_db.get_transactions(
            session_id,
            limit=999999,
            offset=0,
            filters={}
        )

        if df.empty:
            return jsonify({'error': 'No transactions found in database'}), 404

        # --- Apply filters manually ---

        # Filter by category (case-insensitive)
        if category:
            df = df[df['label'].str.lower() == category.lower()]

        # Filter by transaction type
        if transaction_type == 'inflow':
            df = df[df['credit'] > 0]
        elif transaction_type == 'outflow':
            df = df[df['debit'] > 0]

        # Date filtering
        if start_date or end_date:
            try:
                df['parsed_date'] = pd.to_datetime(df['transaction_date'], format='%d-%b-%y', errors='coerce')
                if start_date:
                    df = df[df['parsed_date'] >= pd.to_datetime(start_date)]
                if end_date:
                    df = df[df['parsed_date'] <= pd.to_datetime(end_date)]
            except Exception:
                # Silently fail date filtering if dates are bad, or return an error
                pass

        if df.empty:
            return jsonify({'error': 'No transactions found for the given filters'}), 404

        # Calculate total inflow and outflow (for cards) on the filtered data
        total_inflow = float(df['credit'].sum())
        total_outflow = float(df['debit'].sum())

        # Apply search filter
        if search_query:
            df = df[df['merchant_beneficiary'].str.contains(search_query, case=False, na=False)]

        # Determine amount column
        amount_column = 'credit' if transaction_type == 'inflow' else 'debit'

        # Group by category and merchant
        grouped_data = []
        for (label, merchant), group in df.groupby(['label', 'merchant_beneficiary']):
            grouped_data.append({
                'Category': label,
                'Name': merchant,
                'Amount': float(group[amount_column].sum()),
                'No_of_trans': int(len(group))
            })

        # Sort by amount and limit
        grouped_data = sorted(grouped_data, key=lambda x: x['Amount'], reverse=True)
        if top_n:
            grouped_data = grouped_data[:top_n]

        # Prepare response
        response = {
            'cards': {
                'total_inflow': total_inflow,
                'total_outflow': total_outflow,
                'net_flow': total_inflow - total_outflow
            },
            'table_data': grouped_data
        }
        return jsonify(response), 200

    except Exception as e:
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500


@analysis_bp.route('/<session_id>/transactions', methods=['POST'])
@token_required
def get_transactions(current_user, session_id):
    """
    Get detailed transactions with filters from DATABASE

    Headers:
    Authorization: Bearer <access_token>

    Request Body:
    {
        "category": "Transfer(Out)",
        "merchant": "GTB",
        "period_type": "current",
        "transaction_type": "outflow",
        "start_date": "2025-01-01",
        "end_date": "2025-12-31"
    }
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Get request parameters
        data = request.get_json() or {}
        category = data.get('category')
        merchant = data.get('merchant')
        period_type = data.get('period_type', 'current')
        transaction_type = data.get('transaction_type')
        start_date = data.get('start_date')
        end_date = data.get('end_date')

        # Build filters
        filters = {}
        if category:
            filters['category'] = category
        if merchant:
            filters['merchant'] = merchant
        if transaction_type:
            filters['transaction_type'] = transaction_type
        if start_date:
            filters['start_date'] = start_date
        if end_date:
            filters['end_date'] = end_date

        # Get transactions from database
        df = statement_db.get_transactions(
            session_id,
            limit=999999,
            offset=0,
            filters=filters
        )

        if df.empty:
            return jsonify({
                'session_id': session_id,
                'transactions': [],
                'total_transactions': 0,
                'total_amount': 0
            }), 200

        # Additional period filtering
        if period_type == 'before' and start_date:
            df['transaction_date'] = pd.to_datetime(df['transaction_date'])
            df = df[df['transaction_date'] < pd.to_datetime(start_date)]
        elif period_type == 'after' and end_date:
            df['transaction_date'] = pd.to_datetime(df['transaction_date'])
            df = df[df['transaction_date'] > pd.to_datetime(end_date)]

        # Format response
        amount_column = 'credit' if transaction_type == 'inflow' else 'debit'
        detailed_data = df.to_dict('records')
        total_amount = float(df[amount_column].sum())

        return jsonify({
            'session_id': session_id,
            'category': category,
            'merchant': merchant,
            'period_type': period_type,
            'transactions': detailed_data,
            'total_amount': total_amount,
            'total_transactions': len(detailed_data)
        }), 200

    except Exception as e:
        logger.error(f"❌ Get transactions error: {e}", exc_info=True)
        return jsonify({'error': f'Failed to get transactions: {str(e)}'}), 500


@analysis_bp.route('/<session_id>/spending-by-category', methods=['GET'])
@token_required
def spending_by_category(current_user, session_id):
    """
    Get spending breakdown by category from DATABASE

    Headers:
    Authorization: Bearer <access_token>

    Query Parameters:
    start_date: Start date (optional)
    end_date: End date (optional)
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Get date filters
        filters = {}
        if request.args.get('start_date'):
            filters['start_date'] = request.args.get('start_date')
        if request.args.get('end_date'):
            filters['end_date'] = request.args.get('end_date')

        # Load data from database
        df = statement_db.get_transactions(session_id, limit=999999, offset=0, filters=filters)

        if df.empty:
            return jsonify({'error': 'No transactions found'}), 404

        # Calculate spending by category
        category_spending = df.groupby('label')['debit'].sum().sort_values(ascending=False)

        result = {
            'session_id': session_id,
            'categories': [
                {
                    'category': cat,
                    'amount': float(amount),
                    'percentage': float(amount / category_spending.sum() * 100) if category_spending.sum() > 0 else 0
                }
                for cat, amount in category_spending.items()
            ],
            'total_spending': float(category_spending.sum())
        }

        return jsonify(result), 200

    except Exception as e:
        logger.error(f"❌ Spending by category error: {e}")
        return jsonify({'error': f'Failed to calculate spending: {str(e)}'}), 500


@analysis_bp.route('/<session_id>/monthly-trends', methods=['GET'])
@token_required
def monthly_trends(current_user, session_id):
    """
    Get monthly spending and income trends from DATABASE

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Load data from database
        df = statement_db.get_transactions(session_id, limit=999999, offset=0)

        if df.empty:
            return jsonify({'error': 'No transactions found'}), 404

        # Convert date column to datetime
        df['transaction_date'] = pd.to_datetime(df['transaction_date'])

        # Extract month
        df['month'] = df['transaction_date'].dt.to_period('M')

        # Calculate monthly totals
        monthly_data = df.groupby('month').agg({
            'debit': 'sum',
            'credit': 'sum',
            'balance': 'last'
        }).reset_index()

        monthly_data['month'] = monthly_data['month'].astype(str)
        monthly_data['net'] = monthly_data['credit'] - monthly_data['debit']

        result = {
            'session_id': session_id,
            'trends': monthly_data.to_dict('records')
        }

        return jsonify(result), 200

    except Exception as e:
        logger.error(f"❌ Monthly trends error: {e}")
        return jsonify({'error': f'Failed to calculate trends: {str(e)}'}), 500


@analysis_bp.route('/<session_id>/top-merchants', methods=['GET'])
@token_required
def top_merchants(current_user, session_id):
    """
    Get top merchants by spending from DATABASE

    Headers:
    Authorization: Bearer <access_token>

    Query Parameters:
    limit: Number of merchants to return (default: 10)
    start_date: Filter by start date
    end_date: Filter by end date
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        limit = request.args.get('limit', 10, type=int)

        filters = {}
        if request.args.get('start_date'):
            filters['start_date'] = request.args.get('start_date')
        if request.args.get('end_date'):
            filters['end_date'] = request.args.get('end_date')

        # Load data from database
        df = statement_db.get_transactions(session_id, limit=999999, offset=0, filters=filters)

        if df.empty:
            return jsonify({'error': 'No transactions found'}), 404

        # Calculate top merchants
        top = df.groupby('merchant_beneficiary')['debit'].agg(['sum', 'count']).sort_values('sum', ascending=False).head(limit)

        result = {
            'session_id': session_id,
            'merchants': [
                {
                    'merchant': merchant,
                    'total_spent': float(row['sum']),
                    'transaction_count': int(row['count'])
                }
                for merchant, row in top.iterrows()
            ]
        }

        return jsonify(result), 200

    except Exception as e:
        logger.error(f"❌ Top merchants error: {e}")
        return jsonify({'error': f'Failed to get top merchants: {str(e)}'}), 500
