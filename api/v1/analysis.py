from flask import Blueprint, request, jsonify
from src.auth_service import token_required
from src.utils import load_processed_data
from src.analysis import analyze_bank_statement, get_detailed_transactions
from src.anomaly import detect_anomalies
import logging

logger = logging.getLogger(__name__)

analysis_bp = Blueprint('analysis', __name__, url_prefix='/api/v1/analysis')


@analysis_bp.route('/<session_id>/summary', methods=['POST'])
@token_required
def analyze_summary(current_user, session_id):
    """
    Get comprehensive analysis summary

    Headers:
    Authorization: Bearer <access_token>

    Request Body:
    {
        "start_date": "2024-01-01",
        "end_date": "2024-12-31",
        "category": "Food & Dining",
        "transaction_type": "outflow",
        "search_query": "uber",
        "top_n": 10
    }
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Load clustered data
        clustered_filename = f"{session_id}_clustered.csv"
        df_clustered = load_processed_data(clustered_filename)

        # Get analysis parameters
        data = request.get_json() or {}
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        category = data.get('category')
        transaction_type = data.get('transaction_type', 'outflow')
        search_query = data.get('search_query')
        top_n = data.get('top_n')

        if top_n:
            top_n = int(top_n)

        # Run analysis
        results = analyze_bank_statement(
            df=df_clustered,
            start_date=start_date,
            end_date=end_date,
            category=category,
            transaction_type=transaction_type,
            search_query=search_query,
            top_n=top_n
        )

        logger.info(f"✅ Analysis completed for session: {session_id}")

        return jsonify(results), 200

    except FileNotFoundError:
        return jsonify({'error': 'Statement not found'}), 404
    except Exception as e:
        logger.error(f"❌ Analysis error: {e}")
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500


@analysis_bp.route('/<session_id>/transactions', methods=['POST'])
@token_required
def get_transactions(current_user, session_id):
    """
    Get detailed transactions with filters

    Headers:
    Authorization: Bearer <access_token>

    Request Body:
    {
        "category": "Food & Dining",
        "merchant": "Uber Eats",
        "period_type": "monthly",
        "transaction_type": "outflow",
        "start_date": "2024-01-01",
        "end_date": "2024-12-31"
    }
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Load clustered data
        clustered_filename = f"{session_id}_clustered.csv"
        df_clustered = load_processed_data(clustered_filename)

        # Get request parameters
        data = request.get_json() or {}
        category = data.get('category')
        merchant = data.get('merchant')
        period_type = data.get('period_type')
        transaction_type = data.get('transaction_type')
        start_date = data.get('start_date')
        end_date = data.get('end_date')

        # Get detailed transactions
        detailed_data = get_detailed_transactions(
            df_clustered,
            category,
            merchant,
            start_date,
            end_date,
            period_type,
            transaction_type
        )

        return jsonify({
            'session_id': session_id,
            'category': category,
            'merchant': merchant,
            'period_type': period_type,
            'transactions': detailed_data,
            'total_amount': sum(t['Amount'] for t in detailed_data),
            'total_transactions': len(detailed_data)
        }), 200

    except FileNotFoundError:
        return jsonify({'error': 'Statement not found'}), 404
    except Exception as e:
        logger.error(f"❌ Get transactions error: {e}")
        return jsonify({'error': f'Failed to get transactions: {str(e)}'}), 500


@analysis_bp.route('/<session_id>/spending-by-category', methods=['GET'])
@token_required
def spending_by_category(current_user, session_id):
    """
    Get spending breakdown by category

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

        # Load clustered data
        clustered_filename = f"{session_id}_clustered.csv"
        df = load_processed_data(clustered_filename)

        # Get date filters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        # Filter by date if provided
        if start_date:
            df = df[df['Transaction_Date'] >= start_date]
        if end_date:
            df = df[df['Transaction_Date'] <= end_date]

        # Calculate spending by category
        category_spending = df.groupby('Label')['Debit'].sum().sort_values(ascending=False)

        result = {
            'session_id': session_id,
            'categories': [
                {
                    'category': cat,
                    'amount': float(amount),
                    'percentage': float(amount / category_spending.sum() * 100)
                }
                for cat, amount in category_spending.items()
            ],
            'total_spending': float(category_spending.sum())
        }

        return jsonify(result), 200

    except FileNotFoundError:
        return jsonify({'error': 'Statement not found'}), 404
    except Exception as e:
        logger.error(f"❌ Spending by category error: {e}")
        return jsonify({'error': f'Failed to calculate spending: {str(e)}'}), 500


@analysis_bp.route('/<session_id>/monthly-trends', methods=['GET'])
@token_required
def monthly_trends(current_user, session_id):
    """
    Get monthly spending and income trends

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Load clustered data
        clustered_filename = f"{session_id}_clustered.csv"
        df = load_processed_data(clustered_filename)

        # Convert date column to datetime
        import pandas as pd
        df['Transaction_Date'] = pd.to_datetime(df['Transaction_Date'])

        # Extract month
        df['Month'] = df['Transaction_Date'].dt.to_period('M')

        # Calculate monthly totals
        monthly_data = df.groupby('Month').agg({
            'Debit': 'sum',
            'Credit': 'sum',
            'Balance': 'last'
        }).reset_index()

        monthly_data['Month'] = monthly_data['Month'].astype(str)
        monthly_data['Net'] = monthly_data['Credit'] - monthly_data['Debit']

        result = {
            'session_id': session_id,
            'trends': monthly_data.to_dict('records')
        }

        return jsonify(result), 200

    except FileNotFoundError:
        return jsonify({'error': 'Statement not found'}), 404
    except Exception as e:
        logger.error(f"❌ Monthly trends error: {e}")
        return jsonify({'error': f'Failed to calculate trends: {str(e)}'}), 500


@analysis_bp.route('/<session_id>/top-merchants', methods=['GET'])
@token_required
def top_merchants(current_user, session_id):
    """
    Get top merchants by spending

    Headers:
    Authorization: Bearer <access_token>

    Query Parameters:
    limit: Number of merchants to return (default: 10)
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        limit = request.args.get('limit', 10, type=int)

        # Load clustered data
        clustered_filename = f"{session_id}_clustered.csv"
        df = load_processed_data(clustered_filename)

        # Calculate top merchants
        top = df.groupby('Merchant/Beneficiary')['Debit'].agg(['sum', 'count']).sort_values('sum', ascending=False).head(limit)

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

    except FileNotFoundError:
        return jsonify({'error': 'Statement not found'}), 404
    except Exception as e:
        logger.error(f"❌ Top merchants error: {e}")
        return jsonify({'error': f'Failed to get top merchants: {str(e)}'}), 500
