import os
import sqlite3
import pandas as pd
from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate

class BankStatementChatbot:
    def __init__(self, model_name, session_id):
        self.session_id = session_id
        self.model_name = model_name
        self.llm = Ollama(
            model=model_name,
            temperature=0.1,
            num_predict=2000,
            top_p=1,
            verbose=False
        )
        self.db_path = 'bank_statements.db'

    def execute_sql_query(self, query):
        """Execute SQL query and return results"""
        try:
            # Ensure session_id is included in the query for security
            if "WHERE" in query.upper() and f"session_id = '{self.session_id}'" not in query:
                if "WHERE" in query.upper():
                    query = query.replace("WHERE", f"WHERE session_id = '{self.session_id}' AND")
                else:
                    query += f" WHERE session_id = '{self.session_id}'"

            conn = sqlite3.connect(self.db_path)
            df = pd.read_sql_query(query, conn)
            conn.close()
            return df
        except Exception as e:
            print(f"SQL Error: {e}")
            return pd.DataFrame()

    def get_table_schema(self):
        """Get database schema for context"""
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
            return f"Error getting schema: {e}"

    def get_chat_history(self, limit=5):
        """Get recent chat history"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT user_message, ai_response
                FROM chat_history
                WHERE session_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (self.session_id, limit))

            history = cursor.fetchall()
            conn.close()

            history.reverse()
            return history
        except:
            return []

    def save_chat_message(self, user_message, ai_response):
        """Save chat conversation for memory"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO chat_history (session_id, user_message, ai_response)
                VALUES (?, ?, ?)
            ''', (self.session_id, user_message, ai_response))

            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error saving chat message: {e}")

    def validate_sql_query(self, sql_query):
        """Validate if SQL query is safe and appropriate"""
        # List of dangerous SQL operations to block
        dangerous_operations = [
            'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE',
            'TRUNCATE', 'EXEC', 'EXECUTE', 'GRANT', 'REVOKE'
        ]

        sql_upper = sql_query.upper()

        # Check for dangerous operations
        for op in dangerous_operations:
            if op in sql_upper:
                return False, f"Query contains dangerous operation: {op}"

        return True, "Valid"

    def fix_sql_query(self, sql_query):
        """Automatically fix SQL query to include session_id filter"""
        sql_upper = sql_query.upper()

        # If query already has WHERE clause, add session_id to it
        if "WHERE" in sql_upper:
            where_position = sql_upper.find("WHERE")
            # Insert session_id filter after WHERE
            fixed_query = (sql_query[:where_position + 5] +
                         f" session_id = '{self.session_id}' AND " +
                         sql_query[where_position + 5:])
        else:
            # Add WHERE clause with session_id
            if "GROUP BY" in sql_upper:
                group_position = sql_upper.find("GROUP BY")
                fixed_query = sql_query[:group_position] + f" WHERE session_id = '{self.session_id}' " + sql_query[group_position:]
            elif "ORDER BY" in sql_upper:
                order_position = sql_upper.find("ORDER BY")
                fixed_query = sql_query[:order_position] + f" WHERE session_id = '{self.session_id}' " + sql_query[order_position:]
            else:
                fixed_query = sql_query + f" WHERE session_id = '{self.session_id}'"

        return fixed_query

    def analyze_transactions_for_suspicious_patterns(self, transactions_df):
        """Analyze transactions for potential suspicious patterns"""
        if transactions_df.empty:
            return "No transactions found to analyze."

        suspicious_patterns = []

        # Check for large withdrawals
        large_debits = transactions_df[transactions_df['debit'] > 100000]
        if not large_debits.empty:
            suspicious_patterns.append(f"Large withdrawals: {len(large_debits)} transactions over N100,000")

        # Check for unusual frequency
        merchant_freq = transactions_df.groupby('merchant_beneficiary').size()
        frequent_merchants = merchant_freq[merchant_freq > 10]
        if not frequent_merchants.empty:
            suspicious_patterns.append(f"Frequent transactions to: {', '.join(frequent_merchants.index)}")

        # Check for round amounts
        round_amounts = transactions_df[
            (transactions_df['debit'] % 1000 == 0) & (transactions_df['debit'] > 0)
        ]
        if not round_amounts.empty:
            suspicious_patterns.append(f"Round amount transactions: {len(round_amounts)}")

        if not suspicious_patterns:
            return "No obvious suspicious patterns detected based on transaction amounts and frequencies."

        return "Potential patterns to review:\n- " + "\n- ".join(suspicious_patterns)

    def ask_question(self, question):
        """Process user question using LLM to generate SQL"""
        try:
            schema = self.get_table_schema()
            chat_history = self.get_chat_history()

            # Format chat history
            history_text = ""
            if chat_history:
                history_text = "Previous conversation:\n"
                for user_msg, ai_resp in chat_history:
                    history_text += f"User: {user_msg}\nAssistant: {ai_resp}\n"

            # Improved prompt with better SQL generation guidance
            prompt_template = """
            You are a financial analysis assistant. Generate a SQL query to answer the question using ONLY the transactions table.

            DATABASE SCHEMA:
            {schema}

            {chat_history}

            CRITICAL REQUIREMENTS:
            - You MUST query only the 'transactions' table
            - You MUST include "WHERE session_id = '{session_id}'" in your query
            - Only use columns that exist in the schema
            - Return ONLY the SQL query, no explanations

            QUESTION: {question}

            SQL QUERY:
            """

            prompt = PromptTemplate(
                input_variables=["schema", "chat_history", "session_id", "question"],
                template=prompt_template
            )

            # Generate SQL query using LLM
            sql_query = self.llm.invoke(prompt.format(
                schema=schema,
                chat_history=history_text,
                session_id=self.session_id,
                question=question
            )).strip()

            # Clean up the SQL query
            if "```sql" in sql_query:
                sql_query = sql_query.split("```sql")[1].split("```")[0].strip()
            elif "```" in sql_query:
                sql_query = sql_query.split("```")[1].strip()

            print(f"Generated SQL: {sql_query}")

            # Validate SQL query
            is_valid, validation_msg = self.validate_sql_query(sql_query)
            if not is_valid:
                response = f"I cannot process that request. {validation_msg}"
                self.save_chat_message(question, response)
                return {
                    "success": True,
                    "response": response,
                    "sql_query": None
                }

            # Auto-fix the SQL query to include session_id if missing
            if f"session_id = '{self.session_id}'" not in sql_query and "SESSION_ID" not in sql_query.upper():
                print("Fixing SQL query to include session_id filter")
                sql_query = self.fix_sql_query(sql_query)
                print(f"Fixed SQL: {sql_query}")

            # Execute the query
            result_df = self.execute_sql_query(sql_query)

            # Handle specific question types
            question_lower = question.lower()

            if any(word in question_lower for word in ['suspicious', 'fraud', 'unusual', 'anomal', 'fishy', 'scam']):
                if result_df.empty:
                    response = "I've analyzed your transactions and don't see any obvious suspicious patterns in the available data. For comprehensive fraud detection, please review transactions manually and contact your bank if needed."
                else:
                    analysis = self.analyze_transactions_for_suspicious_patterns(result_df)
                    response = f"Transaction analysis:\n\n{analysis}\n\nNote: Always verify with your bank for security concerns."

            elif "total outflow" in question_lower or "total spending" in question_lower:
                if result_df.empty:
                    response = "I couldn't calculate your total outflow from the available data."
                else:
                    # If the query already returned a sum, use it
                    if len(result_df) == 1 and len(result_df.columns) == 1:
                        total = result_df.iloc[0, 0]
                        response = f"Your total outflow is: N{total:,.2f}"
                    else:
                        # Otherwise calculate from all debit transactions
                        total_debit_query = f"SELECT SUM(debit) as total_outflow FROM transactions WHERE session_id = '{self.session_id}'"
                        total_df = self.execute_sql_query(total_debit_query)
                        if not total_df.empty and not pd.isna(total_df.iloc[0, 0]):
                            total = total_df.iloc[0, 0]
                            response = f"Your total outflow is: N{total:,.2f}"
                        else:
                            response = "I couldn't calculate your total outflow from the available data."

            elif "total inflow" in question_lower or "total income" in question_lower:
                total_credit_query = f"SELECT SUM(credit) as total_inflow FROM transactions WHERE session_id = '{self.session_id}'"
                total_df = self.execute_sql_query(total_credit_query)
                if not total_df.empty and not pd.isna(total_df.iloc[0, 0]):
                    total = total_df.iloc[0, 0]
                    response = f"Your total inflow is: N{total:,.2f}"
                else:
                    response = "I couldn't calculate your total inflow from the available data."

            elif result_df.empty:
                response = "I couldn't find any data matching your query. "

            else:
                # Format the results
                if len(result_df) == 1 and len(result_df.columns) == 1:
                    value = result_df.iloc[0, 0]
                    if pd.isna(value):
                        response = "No data available for your query."
                    else:
                        response = f"Result: {value}"
                elif len(result_df) > 10:
                    response = f"Found {len(result_df)} records. Showing first 5:\n\n"
                    for i, (_, row) in enumerate(result_df.head().iterrows()):
                        response += " | ".join([f"{col}: {row[col]}" for col in result_df.columns]) + "\n"
                    response += f"\n... and {len(result_df) - 5} more records."
                else:
                    response = f"Found {len(result_df)} records:\n\n"
                    for _, row in result_df.iterrows():
                        response += " | ".join([f"{col}: {row[col]}" for col in result_df.columns]) + "\n"

            # Save to chat history
            self.save_chat_message(question, response)

            return {
                "success": True,
                "response": response,
                "sql_query": sql_query
            }

        except Exception as e:
            error_msg = f"I encountered an error. Please try rephrasing your question."
            print(f"Error in ask_question: {e}")
            return {
                "success": False,
                "response": error_msg,
                "sql_query": None
            }

# Chatbot manager
class ChatbotManager:
    def __init__(self, model_name="gpt-oss:20b"):
        self.model_name = model_name
        self.active_chatbots = {}

    def get_chatbot(self, session_id):
        """Get or create chatbot for session"""
        if session_id not in self.active_chatbots:
            self.active_chatbots[session_id] = BankStatementChatbot(
                model_name=self.model_name,
                session_id=session_id
            )
        return self.active_chatbots[session_id]

# Global chatbot manager
chatbot_manager = ChatbotManager(model_name="gpt-oss:20b")
