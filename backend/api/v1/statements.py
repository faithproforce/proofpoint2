from flask import Blueprint, request, jsonify, current_app
from src.auth_service import token_required
from src.pdf_extract import extract_bank_statement
from src.cluster import cluster_and_label_transactions
from src.utils import save_uploaded_file
from src.database import statement_db
from config import allowed_file
import os
import logging
import uuid

logger = logging.getLogger(__name__)

statements_bp = Blueprint('statements', __name__, url_prefix='/api/v1/statements')


@statements_bp.route('/upload', methods=['POST'])
@token_required
def upload_statement(current_user):
    """
    Upload and process a bank statement PDF
    Headers:
    Authorization: Bearer <access_token>

    Form Data:
    file: PDF file
    bank_type: string (optional) - one of: 'auto', 'access', 'gtb', 'zenith', 'first', 'uba', 'union', 'wema', 'fidelity', 'stanbic', 'opay'
    """
    session_id = None
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Only PDF files are allowed'}), 400

        # Get bank type from form data (optional)
        bank_type = request.form.get('bank_type', 'auto').lower()

        # Validate bank type
        valid_banks = [
            'auto', 'access', 'gtb', 'zenith', 'first', 'uba', 'union', 'kuda',
            'wema', 'fidelity', 'stanbic', 'opay', 'moniepoint', 'mfb', 'suntrust'
        ]

        if bank_type not in valid_banks:
            return jsonify({
                'error': f'Invalid bank type. Must be one of: {", ".join(valid_banks)}'
            }), 400

        # Generate session ID early
        session_id = f"{current_user.id}_{uuid.uuid4()}"

        # Get organization_id from current_user
        organization_id = getattr(current_user, 'organization_id', 1)

        # Create statement record with 'processing' status - NOW INCLUDES bank_type
        statement_db.save_statement(
            session_id=session_id,
            user_id=current_user.id,
            organization_id=organization_id,
            filename=file.filename,
            bank_type=bank_type,  # <- ADD THIS
            total=0
        )

        # Save uploaded file
        filepath = save_uploaded_file(file)
        logger.info(f"📁 File saved: {filepath}")

        # Use bank-specific extraction
        logger.info(f"🏦 Using {bank_type.upper()} bank extraction method")
        df_extracted, method_used = extract_bank_statement(filepath, bank_type=bank_type)
        extraction_method = f"{bank_type.upper()} - {method_used}"

        if df_extracted is None or len(df_extracted) == 0:
            statement_db.update_statement(
                session_id,
                status='failed'
            )
            return jsonify({'error': 'No transactions found in PDF'}), 400

        logger.info(f"✅ Extracted {len(df_extracted)} transactions using {extraction_method}")

        # Apply clustering and labeling - pass bank type
        df_clustered = cluster_and_label_transactions(df_extracted, bank=bank_type)

        print(df_clustered)

        # Get date range from transactions
        start_date = df_clustered['Transaction_Date'].min()
        end_date = df_clustered['Transaction_Date'].max()

        # Log DataFrame columns for debugging
        logger.info(f"📋 Clustered DataFrame columns: {list(df_clustered.columns)}")
        logger.info(f"📊 Sample data:\n{df_clustered.head(2)}")

        # Insert into database (PERSISTENT STORAGE)
        statement_db.insert_transactions(df_clustered, session_id)

        # Update statement with final counts and status
        statement_db.update_statement(
            session_id=session_id,
            total=len(df_clustered),
            status='completed',
            start_date=start_date,
            end_date=end_date
        )

        logger.info(f"✅ Statement processed for user {current_user.username}")

        return jsonify({
            'message': 'Statement uploaded and processed successfully',
            'session_id': session_id,
            'filename': file.filename,
            'total_transactions': len(df_clustered),
            'status': 'completed',
            'bank_type': bank_type,
            'extraction_method': extraction_method,
            'date_range': {
                'start': start_date,
                'end': end_date
            },
            'preview': df_clustered.head(10).to_dict('records')
        }), 201

    except Exception as e:
        logger.error(f"❌ Upload error: {e}", exc_info=True)
        if session_id:
            statement_db.update_statement(
                session_id,
                status='failed'
            )
        return jsonify({'error': f'Failed to process statement: {str(e)}'}), 500


@statements_bp.route('/banks', methods=['GET'])
@token_required
def get_supported_banks(current_user):
    """
    Get list of supported banks
    Headers:
    Authorization: Bearer <access_token>
    """
    banks = [
        {
            'id': 'access',
            'name': 'Access Bank',
            'description': 'Access Bank statement format',
            'icon': '🏦'
        },
        {
            'id': 'gtb',
            'name': 'GTBank',
            'description': 'Guaranty Trust Bank format',
            'icon': '🏦'
        },
        {
            'id': 'zenith',
            'name': 'Zenith Bank',
            'description': 'Zenith Bank statement format',
            'icon': '🏦'
        },
        {
            'id': 'first',
            'name': 'First Bank',
            'description': 'First Bank of Nigeria format',
            'icon': '🏦'
        },
        {
            'id': 'uba',
            'name': 'UBA',
            'description': 'United Bank for Africa format',
            'icon': '🏦'
        },
        {
            'id': 'union',
            'name': 'Union Bank',
            'description': 'Union Bank statement format',
            'icon': '🏦'
        },
        {
            'id': 'wema',
            'name': 'Wema Bank',
            'description': 'Wema Bank statement format',
            'icon': '🏦'
        },
        {
            'id': 'fidelity',
            'name': 'Fidelity Bank',
            'description': 'Fidelity Bank statement format',
            'icon': '🏦'
        },
        {
            'id': 'stanbic',
            'name': 'Stanbic IBTC',
            'description': 'Stanbic IBTC Bank format',
            'icon': '🏦'
        },
        {
            'id': 'opay',
            'name': 'OPay',
            'description': 'OPay digital bank format',
            'icon': '💳'
        },
        {
            'id': 'globus',
            'name': 'Globus Bank',
            'description': 'Globus Bank statement format',
            'icon': '🏦'
        },
        {
            'id': 'mfb',
            'name': 'Moniepoint MFB',
            'description': 'Moniepoint Microfinance Bank format',
            'icon': '🏦'
        },
        {
            'id': 'kuda',
            'name': 'Kuda Bank',
            'description': 'Kuda digital bank format',
            'icon': '📱'
        },
        {
            'id': 'suntrust',
            'name': 'SunTrust Bank',
            'description': 'SunTrust Bank statement format',
            'icon': '🏦'
        }
    ]

    return jsonify({
        'banks': banks,
        'total': len(banks)
    }), 200


@statements_bp.route('/<session_id>', methods=['GET'])
@token_required
def get_statement(current_user, session_id):
    """
    Get statement data by session ID from DATABASE

    Headers:
    Authorization: Bearer <access_token>

    Query Parameters:
    limit: Number of transactions to return (default: 100)
    offset: Offset for pagination (default: 0)
    category: Filter by category
    merchant: Filter by merchant
    start_date: Filter by start date
    end_date: Filter by end date
    transaction_type: 'inflow' or 'outflow'
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)

        # Build filters from query params
        filters = {}
        if request.args.get('category'):
            filters['category'] = request.args.get('category')
        if request.args.get('merchant'):
            filters['merchant'] = request.args.get('merchant')
        if request.args.get('start_date'):
            filters['start_date'] = request.args.get('start_date')
        if request.args.get('end_date'):
            filters['end_date'] = request.args.get('end_date')
        if request.args.get('transaction_type'):
            filters['transaction_type'] = request.args.get('transaction_type')

        # Load data from DATABASE (not CSV)
        df = statement_db.get_transactions(session_id, limit, offset, filters)

        if df.empty:
            return jsonify({'error': 'Statement not found or no matching transactions'}), 404

        # Get total count without pagination
        df_count = statement_db.get_transactions(session_id, limit=999999, offset=0, filters=filters)
        total = len(df_count)

        transactions = df.to_dict('records')

        return jsonify({
            'session_id': session_id,
            'total_transactions': total,
            'returned': len(transactions),
            'limit': limit,
            'offset': offset,
            'filters': filters,
            'transactions': transactions
        }), 200

    except Exception as e:
        logger.error(f"❌ Get statement error: {e}", exc_info=True)
        return jsonify({'error': f'Failed to retrieve statement: {str(e)}'}), 500


@statements_bp.route('/', methods=['GET'])
@token_required
def list_statements(current_user):
    """
    List all statements for the current user from DATABASE

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        statements = statement_db.get_all_user_statements(current_user.id)

        # Format the response
        formatted_statements = []
        for stmt in statements:
            formatted_statements.append({
                'session_id': stmt['session_id'],
                'filename': stmt['filename'],
                'total_transactions': stmt['total_transactions'],
                'status': stmt.get('status', 'unknown'),
                'date_range': {
                    'start': stmt.get('start_date') or stmt.get('earliest_date'),
                    'end': stmt.get('end_date') or stmt.get('latest_date')
                },
                'created_at': stmt['created_at']
            })

        return jsonify({
            'statements': formatted_statements,
            'total': len(formatted_statements)
        }), 200

    except Exception as e:
        logger.error(f"❌ List statements error: {e}", exc_info=True)
        return jsonify({'error': f'Failed to list statements: {str(e)}'}), 500


@statements_bp.route('/<session_id>', methods=['DELETE'])
@token_required
def delete_statement(current_user, session_id):
    """
    Delete a statement and all related data

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Delete from database (transactions deleted first, then statement)
        statement_db.delete_statement(session_id)

        # Also clean up uploaded PDF if it exists
        uploads_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
        for filename in os.listdir(uploads_folder):
            if session_id in filename:
                filepath = os.path.join(uploads_folder, filename)
                if os.path.exists(filepath):
                    os.remove(filepath)
                    logger.info(f"🗑️ Deleted file: {filepath}")

        logger.info(f"✅ Statement deleted: {session_id}")

        return jsonify({
            'message': 'Statement deleted successfully',
            'session_id': session_id
        }), 200

    except Exception as e:
        logger.error(f"❌ Delete statement error: {e}", exc_info=True)
        return jsonify({'error': f'Failed to delete statement: {str(e)}'}), 500


@statements_bp.route('/<session_id>/summary', methods=['GET'])
@token_required
def get_statement_summary(current_user, session_id):
    """
    Get quick summary statistics for a statement

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Get all transactions for this session
        df = statement_db.get_transactions(session_id, limit=999999, offset=0)

        if df.empty:
            return jsonify({'error': 'Statement not found'}), 404

        # Calculate summary statistics
        summary = {
            'session_id': session_id,
            'total_transactions': len(df),
            'total_inflow': float(df['credit'].sum()),
            'total_outflow': float(df['debit'].sum()),
            'net_flow': float(df['credit'].sum() - df['debit'].sum()),
            'date_range': {
                'start': df['transaction_date'].min(),
                'end': df['transaction_date'].max()
            },
            'categories': df['label'].value_counts().to_dict(),
            'top_merchants': df.groupby('merchant_beneficiary')['debit'].sum()
            .sort_values(ascending=False).head(5).to_dict()
        }

        return jsonify(summary), 200

    except Exception as e:
        logger.error(f"❌ Summary error: {e}", exc_info=True)
        return jsonify({'error': f'Failed to get summary: {str(e)}'}), 500
