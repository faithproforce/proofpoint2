"""
Script to create a super admin account
Run: python create_super_admin.py

File: create_super_admin.py
"""
import sqlite3
import bcrypt
import getpass
from datetime import datetime

def create_super_admin():
    """Interactive script to create super admin"""

    print("\n" + "="*60)
    print("🔐 CREATE SUPER ADMIN ACCOUNT")
    print("="*60 + "\n")

    # Get input
    print("Enter super admin details:\n")

    email = input("Email: ").strip()
    if not email:
        print("❌ Email is required")
        return False

    username = input("Username: ").strip()
    if not username:
        print("❌ Username is required")
        return False

    password = getpass.getpass("Password (min 8 chars): ")
    if len(password) < 8:
        print("❌ Password must be at least 8 characters")
        return False

    password_confirm = getpass.getpass("Confirm Password: ")
    if password != password_confirm:
        print("❌ Passwords don't match")
        return False

    first_name = input("First Name (optional): ").strip()
    last_name = input("Last Name (optional): ").strip()

    # Hash password
    print("\n🔄 Creating super admin account...")

    try:
        salt = bcrypt.gensalt(rounds=12)
        password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # Check if super admin with email already exists
        cursor.execute('SELECT id FROM super_admins WHERE email = ?', (email,))
        if cursor.fetchone():
            print(f"❌ Super admin with email {email} already exists")
            conn.close()
            return False

        # Insert super admin
        cursor.execute('''
            INSERT INTO super_admins (email, username, password_hash, first_name, last_name)
            VALUES (?, ?, ?, ?, ?)
        ''', (email, username, password_hash, first_name or '', last_name or ''))

        super_admin_id = cursor.lastrowid
        conn.commit()
        conn.close()

        print("\n" + "="*60)
        print("✅ SUPER ADMIN CREATED SUCCESSFULLY")
        print("="*60)
        print(f"\nID: {super_admin_id}")
        print(f"Email: {email}")
        print(f"Username: {username}")
        print(f"Name: {first_name} {last_name}")
        print("\n⚠️  Keep these credentials secure!")
        print("\nYou can now login at: POST /api/v1/admin/login")
        print("="*60 + "\n")

        return True

    except Exception as e:
        print(f"❌ Error creating super admin: {e}")
        return False


def list_super_admins():
    """List all super admins"""
    try:
        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, email, username, first_name, last_name, is_active, created_at
            FROM super_admins
            ORDER BY created_at DESC
        ''')

        rows = cursor.fetchall()
        conn.close()

        if not rows:
            print("\n⚠️  No super admins found\n")
            return

        print("\n" + "="*60)
        print("EXISTING SUPER ADMINS")
        print("="*60 + "\n")

        for row in rows:
            status = "✅ Active" if row[5] else "❌ Inactive"
            print(f"ID: {row[0]}")
            print(f"Email: {row[1]}")
            print(f"Username: {row[2]}")
            print(f"Name: {row[3]} {row[4]}")
            print(f"Status: {status}")
            print(f"Created: {row[6]}")
            print("-" * 60)

        print()

    except Exception as e:
        print(f"❌ Error listing super admins: {e}")


def toggle_super_admin_status():
    """Toggle super admin active status"""
    try:
        list_super_admins()

        admin_id = input("\nEnter super admin ID to toggle status (or 'q' to cancel): ").strip()

        if admin_id.lower() == 'q':
            return

        try:
            admin_id = int(admin_id)
        except ValueError:
            print("❌ Invalid ID")
            return

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # Get current status
        cursor.execute('SELECT is_active FROM super_admins WHERE id = ?', (admin_id,))
        row = cursor.fetchone()

        if not row:
            print("❌ Super admin not found")
            conn.close()
            return

        # Toggle status
        new_status = 0 if row[0] else 1
        cursor.execute('UPDATE super_admins SET is_active = ? WHERE id = ?', (new_status, admin_id))
        conn.commit()
        conn.close()

        status_text = "activated" if new_status else "deactivated"
        print(f"\n✅ Super admin {status_text} successfully\n")

    except Exception as e:
        print(f"❌ Error toggling status: {e}")


def main():
    """Main menu"""
    while True:
        print("\n" + "="*60)
        print("SUPER ADMIN MANAGEMENT")
        print("="*60)
        print("\n1. Create new super admin")
        print("2. List all super admins")
        print("3. Toggle super admin status")
        print("4. Exit")

        choice = input("\nEnter your choice (1-4): ").strip()

        if choice == '1':
            create_super_admin()
        elif choice == '2':
            list_super_admins()
        elif choice == '3':
            toggle_super_admin_status()
        elif choice == '4':
            print("\n👋 Goodbye!\n")
            break
        else:
            print("❌ Invalid choice. Please select 1-4")


if __name__ == "__main__":
    main()
