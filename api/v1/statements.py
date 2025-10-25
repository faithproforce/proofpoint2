from flask import Blueprint, request, jsonify, current_app
from src.auth_service import token_required
from src.pdf_extract import extract_bank_statement
from src.cluster import cluster_and_label_transactions
from src.utils import save_uploaded_file, save_processed_data, load_processed_data
from src.database import statement_db
from config import allowed_file
import os
import logging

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
    """
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Only PDF files are allowed'}), 400

        # Save uploaded file
        filepath = save_uploaded_file(file)
        logger.info(f"📁 File saved: {filepath}")

        # Extract data from PDF
        df_extracted, method_used = extract_bank_statement(filepath)

        if df_extracted is None or len(df_extracted) == 0:
            return jsonify({'error': 'No transactions found in PDF'}), 400

        logger.info(f"✅ Extracted {len(df_extracted)} transactions using {method_used}")

        # Generate session ID for this statement
        import uuid
        session_id = f"{current_user.id}_{uuid.uuid4()}"

        # Save extracted data
        extracted_filename = f"{session_id}_extracted.csv"
        extracted_path = save_processed_data(df_extracted, extracted_filename)

        # Apply clustering and labeling
        df_clustered = cluster_and_label_transactions(df_extracted)

        # Save clustered data
        clustered_filename = f"{session_id}_clustered.csv"
        clustered_path = save_processed_data(df_clustered, clustered_filename)

        # Insert into database
        statement_db.insert_transactions(df_clustered, session_id)

        logger.info(f"✅ Statement processed for user {current_user.username}")

        return jsonify({
            'message': 'Statement uploaded and processed successfully',
            'session_id': session_id,
            'filename': file.filename,
            'total_transactions': len(df_clustered),
            'extraction_method': method_used,
            'preview': df_clustered.head(10).to_dict('records')
        }), 201

    except Exception as e:
        logger.error(f"❌ Upload error: {e}")
        return jsonify({'error': f'Failed to process statement: {str(e)}'}), 500


@statements_bp.route('/<session_id>', methods=['GET'])
@token_required
def get_statement(current_user, session_id):
    """
    Get statement data by session ID

    Headers:
    Authorization: Bearer <access_token>

    Query Parameters:
    limit: Number of transactions to return (default: 100)
    offset: Offset for pagination (default: 0)
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)

        # Load clustered data
        clustered_filename = f"{session_id}_clustered.csv"
        df = load_processed_data(clustered_filename)

        # Paginate results
        total = len(df)
        transactions = df.iloc[offset:offset+limit].to_dict('records')

        return jsonify({
            'session_id': session_id,
            'total_transactions': total,
            'limit': limit,
            'offset': offset,
            'transactions': transactions
        }), 200

    except FileNotFoundError:
        return jsonify({'error': 'Statement not found'}), 404
    except Exception as e:
        logger.error(f"❌ Get statement error: {e}")
        return jsonify({'error': f'Failed to retrieve statement: {str(e)}'}), 500


@statements_bp.route('/', methods=['GET'])
@token_required
def list_statements(current_user):
    """
    List all statements for the current user

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        processed_folder = current_app.config['PROCESSED_FOLDER']
        user_prefix = f"{current_user.id}_"

        statements = []

        for filename in os.listdir(processed_folder):
            if filename.startswith(user_prefix) and filename.endswith('_clustered.csv'):
                session_id = filename.replace('_clustered.csv', '')

                # Load file to get stats
                df = load_processed_data(filename)

                statements.append({
                    'session_id': session_id,
                    'total_transactions': len(df),
                    'date_range': {
                        'start': df['Transaction_Date'].min(),
                        'end': df['Transaction_Date'].max()
                    },
                    'created_at': os.path.getctime(os.path.join(processed_folder, filename))
                })

        return jsonify({
            'statements': statements,
            'total': len(statements)
        }), 200

    except Exception as e:
        logger.error(f"❌ List statements error: {e}")
        return jsonify({'error': f'Failed to list statements: {str(e)}'}), 500


@statements_bp.route('/<session_id>', methods=['DELETE'])
@token_required
def delete_statement(current_user, session_id):
    """
    Delete a statement

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        processed_folder = current_app.config['PROCESSED_FOLDER']

        # Delete files
        for suffix in ['_extracted.csv', '_clustered.csv']:
            filename = f"{session_id}{suffix}"
            filepath = os.path.join(processed_folder, filename)
            if os.path.exists(filepath):
                os.remove(filepath)

        # Delete from database
        statement_db.clear_previous_data(session_id)

        logger.info(f"✅ Statement deleted: {session_id}")

        return jsonify({
            'message': 'Statement deleted successfully',
            'session_id': session_id
        }), 200

    except Exception as e:
        logger.error(f"❌ Delete statement error: {e}")
        return jsonify({'error': f'Failed to delete statement: {str(e)}'}), 500
