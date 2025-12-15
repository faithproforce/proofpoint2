import sqlite3
import re
import pandas as pd
from langchain_google_genai import GoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv

load_dotenv()

class BankStatementChatbot:
    def __init__(self, model_name, session_id, db_path='bank_statements.db'):
        self.session_id = session_id
        self.model_name = model_name

        self.llm = GoogleGenerativeAI(model=model_name, temperature=0.2)
        self.db_path = db_path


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
            return e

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

    def debug_sql_query(self, sql_query, sql_error, user_query):
        try:
            schema = self.get_table_schema()
            # chat_history = self.get_chat_history()
            debug_prompt = """
                The SQL query below produced an error when executed on a SQLite database.
                Database schema:
                {schema}

                User question:
                {user_query}

                SQL query:
                {sql_query}

                Error message:
                {sql_error}

                Fix the SQL by:
                - removing unsupported SQL features
                - correcting column/table names
                - returning a valid SQLite-compatible SQL query ONLY.
                - You MUST include "WHERE session_id = '{session_id}'" in your query

                Return just the corrected SQL.
                """

            prompt = PromptTemplate(
                        input_variables=["schema", "user_query", "sql_query", "sql_error","session_id"],
                        template=debug_prompt
                    )

            response = self.llm.invoke(prompt.format(
                schema=schema,
                user_query=user_query,
                sql_query=sql_query,
                sql_error=sql_error,
                session_id=self.session_id
            ))
            output = self.execute_sql_query(response)
        except:
            output = pd.DataFrame()
        return output

    def analyze_transactions_for_suspicious_patterns(self, transactions_df):
        """Analyze transactions for potential suspicious patterns"""
        if transactions_df.empty:
            return "No transactions found to analyze."
        suspicious_patterns = []

        # Check for large withdrawals
        avg_withdrawal = transactions_df['debit'].mean()
        large_debits = transactions_df[transactions_df['debit'] > avg_withdrawal]
        if not large_debits.empty:
            suspicious_patterns.append(f"Large withdrawals: {len(large_debits)} transactions over the average amount which is {avg_withdrawal}")

        # Check for unusual frequency
        merchant_freq = transactions_df.groupby('merchant_beneficiary').size()
        frequent_merchants = merchant_freq[merchant_freq > 10]
        if not frequent_merchants.empty:
            suspicious_patterns.append(f"Frequent transactions to: {', '.join(frequent_merchants.index)}")

        if not suspicious_patterns:
            return "No obvious suspicious patterns detected based on transaction amounts and frequencies."

        return "Potential patterns to review:\n- " + "\n- ".join(suspicious_patterns)

    def refine_sql_answer(self, question, sql_result):
        """
        Turn a raw SQL result into a clear natural-language answer to the user's question.

        Parameters
        ----------
        question : str
            The original user question.
        sql_result : pandas.DataFrame or any
            The result returned from executing the SQL query. If it's not a DataFrame,
            it will be converted to string.
        """
        # Prepare a compact text version of the result
        if isinstance(sql_result, pd.DataFrame):
            if sql_result.empty:
                result_text = "No data is available for this query."
            else:
                # Show only a few rows/columns to keep the prompt small
                preview = sql_result.head(5)
                result_text = preview.to_string(index=False)
        else:
            result_text = str(sql_result)

        prompt = f"""
            You are a helpful financial analysis assistant.
            The user asked the following question about a bank statement:

            QUESTION:
            {question}

            You have already executed a SQL query on the 'transactions' table and obtained the following RESULT (as tabular data):

            SQL RESULT (preview):
            {result_text}

            Using ONLY the information in the SQL RESULT, write a clear, concise natural-language answer to the QUESTION.
            - Explain the numbers in plain English.
            - Use Nigerian Naira formatting where appropriate (e.g. ₦120,000.00).
            - If the result is empty or inconclusive, say that you couldn't find matching data.
            - Do NOT show SQL or table dumps back to the user.
            - Do NOT mention that you used SQL.

            Return only the final answer text.
            """

        answer = self.llm.invoke(prompt)

        return str(answer).strip()

    def process_user_query(self, question):
        """Process user question using LLM to generate SQL"""

        schema = self.get_table_schema()
        chat_history = self.get_chat_history()

        # Format chat history
        history_text = ""
        if chat_history:
            history_text = "Previous conversation:\n"
            for user_msg, ai_resp in chat_history:
                history_text += f"User: {user_msg}\nAssistant: {ai_resp}\n"

        # Prompt: decide when to chat vs when to generate SQL
        prompt_template = """
        You are a helpful financial analysis assistant who analyses user bank statements.

        First, decide what type of response is appropriate for the QUESTION.

        1. If the QUESTION is a greeting, small talk, thanks, or a general question
            NOT requiring database analysis (for example: "hi", "hello", "how are you",
            "what can you do?", "thank you"), then:
            - Respond in natural language as a friendly assistant.
            - Do NOT generate or mention any SQL.
            - Do NOT add your thought process to your response.

        2. If the QUESTION requires analyzing or aggregating transaction data
            from the bank statement (amounts, dates, merchants, categories, balances, etc.),
            then:
            - Generate a SQL query that answers the QUESTION using ONLY the 'transactions' table.
            - You MUST include "WHERE session_id = '{session_id}'" in your query.
            - Only use columns that exist in the DATABASE SCHEMA.
            - Return ONLY the SQL query text, with no explanation or commentary.

        DATABASE SCHEMA:
        {schema}

        {chat_history}

        QUESTION: {question}
        """
        prompt = PromptTemplate(
            input_variables=["schema", "chat_history", "session_id", "question"],
            template=prompt_template
        )

        # Ask LLM what to do (chat response OR SQL query)
        llm_output = self.llm.invoke(prompt.format(
            schema=schema,
            chat_history=history_text,
            session_id=self.session_id,
            question=question
        )).strip()

        return llm_output

    def ask_question(self, question):
        try:
            llm_output = self.process_user_query(question)

            # If the model did NOT produce something that looks like SQL,
            # treat it as a normal conversational response.
            if not re.search(r"\bselect\b", llm_output, re.IGNORECASE):
                self.save_chat_message(question, llm_output)
                return {
                    "success": True,
                    "response": llm_output,
                    "sql_query": None
                }
            sql_query = llm_output

            # Clean up the SQL query
            if "```sql" in sql_query:
                sql_query = sql_query.split("```sql")[1].split("```")[0].strip()
            elif "```" in sql_query:
                sql_query = sql_query.split("```")[1].strip()

            # print(f"Generated SQL: {sql_query}")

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

            if not isinstance(result_df, pd.DataFrame):
                result_df = self.debug_sql_query(sql_query, result_df, question)

            # Handle specific question types
            if any(word in question.lower() for word in ['suspicious', 'fraud', 'unusual', 'anomal', 'fishy', 'scam']):
                if result_df.empty:
                    response = "I've analyzed your transactions and don't see any obvious suspicious patterns in the available data. For comprehensive fraud detection, please ensure you review the transactions."
                else:
                    analysis = self.analyze_transactions_for_suspicious_patterns(result_df)
                    response = f"Transaction analysis:\n\n{analysis}\n\nNote: Always verify these results."
            else:
                response = self.refine_sql_answer(question, result_df)

            # Save to chat history
            self.save_chat_message(question, response)
            # print(response)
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
    def __init__(self, model_name):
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
chatbot_manager = ChatbotManager(model_name='gemini-2.5-flash')

