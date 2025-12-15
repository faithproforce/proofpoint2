"""
Refactored database.py with flexible schema for multiple banks
"""
import sqlite3
import pandas as pd
from datetime import datetime
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)


class StatementDatabase:
    def __init__(self, db_path='bank_statements.db'):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """Initialize database tables - only creates if not exists"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Statements table (unchanged)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS statements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                organization_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                bank_type TEXT,
                total_transactions INTEGER DEFAULT 0,
                start_date TEXT,
                end_date TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (organization_id) REFERENCES organizations(id)
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_statements_user_id
            ON statements(user_id)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_statements_session_id
            ON statements(session_id)
        ''')

        # FLEXIBLE transactions table with optional columns
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                transaction_date DATETIME NOT NULL,
                value_date TEXT,
                channel TEXT,
                reference TEXT,
                details TEXT,
                credit REAL DEFAULT 0,
                debit REAL DEFAULT 0,
                balance REAL,
                label TEXT,
                merchant_beneficiary TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES statements(session_id) ON DELETE CASCADE
            )
        ''')

        # Create indexes
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_transactions_session_id
            ON transactions(session_id)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_transactions_date
            ON transactions(transaction_date)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_transactions_label
            ON transactions(label)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_transactions_merchant
            ON transactions(merchant_beneficiary)
        ''')

        # Chat history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                user_message TEXT,
                ai_response TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES statements(session_id) ON DELETE CASCADE
            )
        ''')

        conn.commit()
        conn.close()

    def save_statement(self, session_id: str, user_id: int, organization_id: int,
                       filename: str, bank_type: str = None, total: int = 0) -> bool:
        """Save statement metadata"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO statements
                (session_id, user_id, organization_id, filename, bank_type, total_transactions, status)
                VALUES (?, ?, ?, ?, ?, ?, 'processing')
            ''', (session_id, user_id, organization_id, filename, bank_type, total))
            conn.commit()
            conn.close()
            logger.info(f"✅ Saved statement: {session_id} (Bank: {bank_type})")
            return True
        except sqlite3.IntegrityError:
            logger.warning(f"⚠️ Statement already exists: {session_id}")
            if conn:
                conn.close()
            return False
        except Exception as e:
            logger.error(f"❌ Error saving statement: {e}")
            if conn:
                conn.close()
            raise

    def update_statement(self, session_id: str, total: int = None,
                         status: str = None, start_date: str = None,
                         end_date: str = None) -> bool:
        """Update statement metadata"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            updates = []
            params = []

            if total is not None:
                updates.append("total_transactions = ?")
                params.append(total)
            if status is not None:
                updates.append("status = ?")
                params.append(status)
            if start_date is not None:
                updates.append("start_date = ?")
                params.append(start_date)
            if end_date is not None:
                updates.append("end_date = ?")
                params.append(end_date)

            if not updates:
                conn.close()
                return True

            params.append(session_id)

            query = f"UPDATE statements SET {', '.join(updates)} WHERE session_id = ?"
            cursor.execute(query, params)
            conn.commit()
            conn.close()
            logger.info(f"✅ Updated statement: {session_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Error updating statement: {e}")
            if conn:
                conn.close()
            raise

    def insert_transactions(self, df: pd.DataFrame, session_id: str) -> str:
        """
        Insert transactions DataFrame into database with flexible column mapping
        Handles missing columns gracefully
        """
        try:
            conn = sqlite3.connect(self.db_path)

            # Prepare data for insertion
            df_to_insert = df.copy()
            df_to_insert['session_id'] = session_id

            # Define column mapping from DataFrame to database
            column_mapping = {
                'Transaction_Date': 'transaction_date',
                'Value_Date': 'value_date',
                'Channel': 'channel',
                'Reference': 'reference',
                'Details': 'details',
                'Credit': 'credit',
                'Debit': 'debit',
                'Balance': 'balance',
                'Label': 'label',
                'Merchant/Beneficiary': 'merchant_beneficiary'
            }

            # Rename columns that exist
            rename_dict = {k: v for k, v in column_mapping.items() if k in df_to_insert.columns}
            df_to_insert = df_to_insert.rename(columns=rename_dict)

            # ========================================================================
            # CONVERT TRANSACTION_DATE TO SQL DATETIME FORMAT
            # ========================================================================
            if 'transaction_date' in df_to_insert.columns:
                df_to_insert['transaction_date'] = self._convert_to_sql_datetime(
                    df_to_insert['transaction_date']
                )
                logger.info("✅ Converted transaction_date to SQL datetime format")

            # Define required and optional database columns
            required_columns = ['session_id', 'transaction_date', 'details', 'credit', 'debit']
            optional_columns = ['value_date', 'channel', 'reference', 'balance', 'label', 'merchant_beneficiary']

            # Check required columns exist
            missing_required = [col for col in required_columns if col not in df_to_insert.columns]
            if missing_required:
                raise ValueError(f"Missing required columns: {missing_required}")

            # Add missing optional columns with NULL/default values
            for col in optional_columns:
                if col not in df_to_insert.columns:
                    if col in ['credit', 'debit', 'balance']:
                        df_to_insert[col] = 0.0
                    else:
                        df_to_insert[col] = None
                    logger.info(f"ℹ️ Added missing column '{col}' with default values")

            # Select columns in correct order
            db_columns = required_columns + optional_columns
            df_to_insert = df_to_insert[db_columns]

            # Log column info for debugging
            logger.info(f"📊 DataFrame columns: {list(df.columns)}")
            logger.info(f"💾 Inserting columns: {db_columns}")

            # Insert data
            df_to_insert.to_sql('transactions', conn, if_exists='append', index=False)
            conn.close()

            logger.info(f"✅ Inserted {len(df)} transactions for {session_id}")
            return f"Inserted {len(df)} transactions for session {session_id}"
        except Exception as e:
            logger.error(f"❌ Error inserting transactions: {e}")
            if conn:
                conn.close()
            raise

    def _convert_to_sql_datetime(self, date_series: pd.Series) -> pd.Series:
        """
        Convert various date formats to SQL datetime format (YYYY-MM-DD HH:MM:SS)
        Handles multiple bank-specific date formats
        """
        def parse_date(date_str):
            if pd.isna(date_str) or date_str == '':
                return None

            date_str = str(date_str).strip()

            # Common date formats from different banks
            date_formats = [
                '%d-%b-%y',              # 25-Nov-24 (Fidelity, GTB, Access, etc.)
                '%d/%m/%Y',              # 25/11/2024 (Zenith, UBA)
                '%d/%m/%y',              # 25/11/24 (Kuda)
                '%d %b %Y',              # 25 Nov 2024 (Stanbic)
                '%Y-%m-%dT%H:%M:%S',     # 2024-11-25T10:30:00 (Moniepoint ISO format)
                '%Y-%m-%d %H:%M:%S',     # 2024-11-25 10:30:00
                '%d-%m-%Y',              # 25-11-2024
                '%d/%m/%Y %H:%M:%S',     # 25/11/2024 10:30:00 (with time)
                '%d/%m/%y %H:%M:%S',     # 25/11/24 10:30:00 (Kuda with time)
            ]

            # Try each format
            for fmt in date_formats:
                try:
                    parsed_date = datetime.strptime(date_str, fmt)
                    # Return in SQL datetime format
                    return parsed_date.strftime('%Y-%m-%d %H:%M:%S')
                except ValueError:
                    continue

            # If no format worked, try pandas general parser
            try:
                parsed_date = pd.to_datetime(date_str, dayfirst=True)
                return parsed_date.strftime('%Y-%m-%d %H:%M:%S')
            except:
                logger.warning(f"⚠️ Could not parse date: {date_str}, storing as-is")
                return date_str

        return date_series.apply(parse_date)


    def get_transactions(self, session_id: str, limit: int = 100,
                         offset: int = 0, filters: Dict = None) -> pd.DataFrame:
        """Get transactions from database with optional filters"""
        try:
            conn = sqlite3.connect(self.db_path)

            query = "SELECT * FROM transactions WHERE session_id = ?"
            params = [session_id]

            # Build SQL query for non-date filters
            if filters:
                if filters.get('category'):
                    query += " AND LOWER(label) = LOWER(?)"
                    params.append(filters['category'])
                if filters.get('merchant'):
                    query += " AND LOWER(merchant_beneficiary) LIKE LOWER(?)"
                    params.append(f"%{filters['merchant']}%")
                if filters.get('transaction_type') == 'inflow':
                    query += " AND credit > 0"
                elif filters.get('transaction_type') == 'outflow':
                    query += " AND debit > 0"

            query += f" ORDER BY id DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            df = pd.read_sql_query(query, conn, params=params)
            conn.close()

            # Handle date filtering in pandas
            if not df.empty and filters:
                if filters.get('start_date') or filters.get('end_date'):
                    try:
                        df['parsed_date'] = pd.to_datetime(df['transaction_date'],
                                                           format='%d-%b-%y',
                                                           errors='coerce')

                        if filters.get('start_date'):
                            start_dt = pd.to_datetime(filters['start_date'])
                            df = df[df['parsed_date'] >= start_dt]

                        if filters.get('end_date'):
                            end_dt = pd.to_datetime(filters['end_date'])
                            df = df[df['parsed_date'] <= end_dt]

                        df = df.drop('parsed_date', axis=1)
                    except Exception as e:
                        logger.error(f"❌ Date filtering error: {e}")

            return df
        except Exception as e:
            logger.error(f"❌ Error getting transactions: {e}")
            if conn:
                conn.close()
            return pd.DataFrame()

    def get_all_user_statements(self, user_id: int) -> List[Dict]:
        """Get all statements for a user"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT s.*,
                       MIN(t.transaction_date) as earliest_date,
                       MAX(t.transaction_date) as latest_date
                FROM statements s
                LEFT JOIN transactions t ON s.session_id = t.session_id
                WHERE s.user_id = ?
                GROUP BY s.session_id
                ORDER BY s.created_at DESC
            ''', (user_id,))

            columns = [desc[0] for desc in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            conn.close()
            return results
        except Exception as e:
            logger.error(f"❌ Error getting user statements: {e}")
            if conn:
                conn.close()
            return []

    def delete_statement(self, session_id: str) -> bool:
        """Delete statement and all related data"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('DELETE FROM transactions WHERE session_id = ?', (session_id,))
            cursor.execute('DELETE FROM chat_history WHERE session_id = ?', (session_id,))
            cursor.execute('DELETE FROM statements WHERE session_id = ?', (session_id,))

            conn.commit()
            conn.close()
            logger.info(f"✅ Deleted statement: {session_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Error deleting statement: {e}")
            if conn:
                conn.close()
            raise

    def save_chat_message(self, session_id: str, user_message: str, ai_response: str):
        """Save chat conversation for memory"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO chat_history (session_id, user_message, ai_response)
                VALUES (?, ?, ?)
            ''', (session_id, user_message, ai_response))

            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"❌ Error saving chat message: {e}")
            if conn:
                conn.close()

    def get_chat_history(self, session_id: str, limit: int = 10) -> List[tuple]:
        """Get recent chat history for context"""
        try:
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

            history.reverse()
            return history
        except Exception as e:
            logger.error(f"❌ Error getting chat history: {e}")
            if conn:
                conn.close()
            return []

    def get_table_schema(self) -> str:
        """Get database schema for LLM context"""
        try:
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
        except Exception as e:
            logger.error(f"❌ Error getting schema: {e}")
            return ""


# Global database instance
statement_db = StatementDatabase()
