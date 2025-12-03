from flask import Blueprint, request, jsonify
from src.auth_service import token_required
from src.utils import load_processed_data
from src.database import statement_db
from src.chatbot import chatbot_manager
import logging

logger = logging.getLogger(__name__)

chat_bp = Blueprint('chat', __name__, url_prefix='/api/v1/chat')


@chat_bp.route('/<session_id>/initialize', methods=['POST'])
@token_required
def initialize_chatbot(current_user, session_id):
    """
    Initialize chatbot with statement data

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Load clustered data
        clustered_filename = f"{session_id}_clustered.csv"
        df_clustered = load_processed_data(clustered_filename)

        # Insert data into database if not already there
        statement_db.insert_transactions(df_clustered, session_id)

        # Initialize chatbot for this session
        chatbot = chatbot_manager.get_chatbot(session_id)

        logger.info(f"✅ Chatbot initialized for session: {session_id}")

        return jsonify({
            'success': True,
            'message': 'Chatbot initialized with transaction data',
            'session_id': session_id,
            'transaction_count': len(df_clustered)
        }), 200

    except FileNotFoundError:
        return jsonify({'error': 'Statement not found'}), 404
    except Exception as e:
        logger.error(f"❌ Chatbot initialization error: {e}")
        return jsonify({'error': f'Failed to initialize chatbot: {str(e)}'}), 500


@chat_bp.route('/<session_id>/message', methods=['POST'])
@token_required
def send_message(current_user, session_id):
    """
    Send a message to the chatbot

    Headers:
    Authorization: Bearer <access_token>

    Request Body:
    {
        "message": "What's my total spending on food?"
    }
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        data = request.get_json()
        message = data.get('message', '').strip()

        if not message:
            return jsonify({'error': 'Message is required'}), 400

        # Get chatbot for this session
        chatbot = chatbot_manager.get_chatbot(session_id)

        # Get response
        result = chatbot.ask_question(message)

        logger.info(f"✅ Chat message processed for session: {session_id}")

        return jsonify({
            'session_id': session_id,
            'user_message': message,
            'response': result.get('response', ''),
            'success': result.get('success', True),
            'sql_query': result.get('sql_query'),
            'data': result.get('data')
        }), 200

    except FileNotFoundError:
        return jsonify({'error': 'Statement not found. Please initialize chatbot first'}), 404
    except Exception as e:
        logger.error(f"❌ Chat message error: {e}")
        return jsonify({
            'success': False,
            'response': f"Sorry, I encountered an error: {str(e)}"
        }), 500


@chat_bp.route('/<session_id>/history', methods=['GET'])
@token_required
def get_chat_history(current_user, session_id):
    """
    Get chat history for a session

    Headers:
    Authorization: Bearer <access_token>

    Query Parameters:
    limit: Number of messages to return (default: 50)
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        limit = request.args.get('limit', 50, type=int)

        # Get chat history from database
        history = statement_db.get_chat_history(session_id, limit)

        formatted_history = [
            {
                'user_message': msg[0],
                'ai_response': msg[1]
            }
            for msg in history
        ]

        return jsonify({
            'session_id': session_id,
            'history': formatted_history,
            'total': len(formatted_history)
        }), 200

    except Exception as e:
        logger.error(f"❌ Get chat history error: {e}")
        return jsonify({'error': f'Failed to get chat history: {str(e)}'}), 500


@chat_bp.route('/<session_id>/clear', methods=['DELETE'])
@token_required
def clear_chat_history(current_user, session_id):
    """
    Clear chat history for a session

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        # Verify session belongs to user
        if not session_id.startswith(str(current_user.id)):
            return jsonify({'error': 'Unauthorized access to statement'}), 403

        # Clear chat history from database
        import sqlite3
        conn = sqlite3.connect(statement_db.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM chat_history WHERE session_id = ?', (session_id,))
        conn.commit()
        conn.close()

        logger.info(f"✅ Chat history cleared for session: {session_id}")

        return jsonify({
            'message': 'Chat history cleared successfully',
            'session_id': session_id
        }), 200

    except Exception as e:
        logger.error(f"❌ Clear chat history error: {e}")
        return jsonify({'error': f'Failed to clear chat history: {str(e)}'}), 500
