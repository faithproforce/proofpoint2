import sqlite3
import pandas as pd
import os
from datetime import datetime

class StatementDatabase:
    def __init__(self, db_path='bank_statements.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_date TEXT,
                value_date TEXT,
                channel TEXT,
                details TEXT,
                credit REAL,
                debit REAL,
                balance REAL,
                label TEXT,
                merchant_beneficiary TEXT,
                session_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create chat history table for memory
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                user_message TEXT,
                ai_response TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def clear_previous_data(self, session_id):
        """Clear previous statement data for this session"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM transactions WHERE session_id = ?', (session_id,))
        cursor.execute('DELETE FROM chat_history WHERE session_id = ?', (session_id,))
        
        conn.commit()
        conn.close()
    
    def insert_transactions(self, df, session_id):
        """Insert transactions DataFrame into database"""
        self.clear_previous_data(session_id)
        
        conn = sqlite3.connect(self.db_path)
        
        # Prepare data for insertion
        df['session_id'] = session_id
        df_to_insert = df[[
            'Transaction_Date', 'Value_Date', 'Channel', 'Details', 
            'Credit', 'Debit', 'Balance', 'Label', 'Merchant/Beneficiary', 'session_id'
        ]].copy()
        
        # Rename columns to match database
        df_to_insert.columns = [
            'transaction_date', 'value_date', 'channel', 'details',
            'credit', 'debit', 'balance', 'label', 'merchant_beneficiary', 'session_id'
        ]
        
        # Insert data
        df_to_insert.to_sql('transactions', conn, if_exists='append', index=False)
        
        conn.close()
        
        return f"Inserted {len(df)} transactions for session {session_id}"
    
    def get_table_schema(self):
        """Get database schema for LLM context"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        schema_info = []
        for table in tables:
            table_name = table[0]
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            schema_info.append(f"Table: {table_name}")
            for col in columns:
                schema_info.append(f"  - {col[1]} ({col[2]})")
        
        conn.close()
        return "\n".join(schema_info)
    
    def save_chat_message(self, session_id, user_message, ai_response):
        """Save chat conversation for memory"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO chat_history (session_id, user_message, ai_response)
            VALUES (?, ?, ?)
        ''', (session_id, user_message, ai_response))
        
        conn.commit()
        conn.close()
    
    def get_chat_history(self, session_id, limit=10):
        """Get recent chat history for context"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT user_message, ai_response 
            FROM chat_history 
            WHERE session_id = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (session_id, limit))
        
        history = cursor.fetchall()
        conn.close()
        
        # Return in chronological order
        history.reverse()
        return history

# Global database instance
statement_db = StatementDatabase()