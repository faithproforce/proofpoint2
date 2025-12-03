"""
Migration script to move existing CSV data to the database
Run this once to migrate all existing statements
"""

import os
import pandas as pd
from src.database import statement_db
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def migrate_csv_to_database(processed_folder='processed'):
    """
    Migrate all CSV files in the processed folder to the database
    """
    if not os.path.exists(processed_folder):
        logger.error(f"❌ Processed folder not found: {processed_folder}")
        return

    migrated_count = 0
    error_count = 0

    # Get all clustered CSV files
    csv_files = [f for f in os.listdir(processed_folder) if f.endswith('_clustered.csv')]

    logger.info(f"📁 Found {len(csv_files)} CSV files to migrate")

    for filename in csv_files:
        try:
            # Extract session_id from filename
            session_id = filename.replace('_clustered.csv', '')

            # Extract user_id from session_id (format: user_id_uuid)
            try:
                user_id = int(session_id.split('_')[0])
            except (ValueError, IndexError):
                logger.warning(f"⚠️ Could not extract user_id from {session_id}, skipping")
                continue

            # Load CSV data
            filepath = os.path.join(processed_folder, filename)
            df = pd.read_csv(filepath)

            logger.info(f"📄 Migrating {filename} ({len(df)} transactions)")

            # Create statement record if it doesn't exist
            existing_statements = statement_db.get_all_user_statements(user_id)
            existing_session_ids = [s['session_id'] for s in existing_statements]

            if session_id not in existing_session_ids:
                # Create new statement record
                statement_db.save_statement(
                    session_id=session_id,
                    user_id=user_id,
                    filename=f"migrated_{filename}",
                    total=len(df),
                    extraction_method='migration'
                )
                logger.info(f"✅ Created statement record for {session_id}")

            # Insert transactions
            statement_db.insert_transactions(df, session_id)

            migrated_count += 1
            logger.info(f"✅ Migrated {filename} successfully")

        except Exception as e:
            error_count += 1
            logger.error(f"❌ Error migrating {filename}: {e}")
            continue

    logger.info(f"\n{'='*50}")
    logger.info(f"✅ Migration complete!")
    logger.info(f"Successfully migrated: {migrated_count}")
    logger.info(f"Errors: {error_count}")
    logger.info(f"{'='*50}\n")


def verify_migration(processed_folder='processed'):
    """
    Verify that all CSV data has been migrated to the database
    """
    csv_files = [f for f in os.listdir(processed_folder) if f.endswith('_clustered.csv')]

    logger.info(f"\n{'='*50}")
    logger.info(f"🔍 Verifying migration...")
    logger.info(f"{'='*50}\n")

    for filename in csv_files:
        try:
            session_id = filename.replace('_clustered.csv', '')

            # Load CSV
            csv_path = os.path.join(processed_folder, filename)
            df_csv = pd.read_csv(csv_path)
            csv_count = len(df_csv)

            # Load from database
            df_db = statement_db.get_transactions(session_id, limit=999999, offset=0)
            db_count = len(df_db)

            if csv_count == db_count:
                logger.info(f"✅ {session_id}: CSV={csv_count}, DB={db_count} - MATCH")
            else:
                logger.warning(f"⚠️ {session_id}: CSV={csv_count}, DB={db_count} - MISMATCH")

        except Exception as e:
            logger.error(f"❌ Error verifying {filename}: {e}")

    logger.info(f"\n{'='*50}")
    logger.info(f"✅ Verification complete!")
    logger.info(f"{'='*50}\n")


def cleanup_csv_files(processed_folder='processed', backup_folder='csv_backup'):
    """
    Backup and optionally remove CSV files after successful migration
    WARNING: Only run this after verifying migration is successful
    """
    if not os.path.exists(backup_folder):
        os.makedirs(backup_folder)

    csv_files = [f for f in os.listdir(processed_folder) if f.endswith('.csv')]

    logger.info(f"\n{'='*50}")
    logger.info(f"📦 Backing up {len(csv_files)} CSV files to {backup_folder}")
    logger.info(f"{'='*50}\n")

    for filename in csv_files:
        try:
            src = os.path.join(processed_folder, filename)
            dst = os.path.join(backup_folder, filename)

            # Copy to backup
            import shutil
            shutil.copy2(src, dst)
            logger.info(f"✅ Backed up: {filename}")

        except Exception as e:
            logger.error(f"❌ Error backing up {filename}: {e}")

    logger.info(f"\n{'='*50}")
    logger.info(f"✅ Backup complete!")
    logger.info(f"CSV files are now in: {backup_folder}")
    logger.info(f"{'='*50}\n")

    # Uncomment the following lines to DELETE CSV files after backup
    # WARNING: Only do this after verifying migration!
    # for filename in csv_files:
    #     os.remove(os.path.join(processed_folder, filename))
    # logger.info("🗑️ Original CSV files removed")


if __name__ == '__main__':
    # Step 1: Migrate CSV data to database
    logger.info("🚀 Starting migration...")
    migrate_csv_to_database()

    # Step 2: Verify migration
    logger.info("\n🔍 Verifying migration...")
    verify_migration()

    # Step 3: Backup CSV files (optional)
    response = input("\n📦 Do you want to backup CSV files? (yes/no): ")
    if response.lower() == 'yes':
        cleanup_csv_files()
        logger.info("✅ Done! CSV files backed up.")
    else:
        logger.info("⏭️ Skipped backup. CSV files remain in 'processed' folder.")

    logger.info("\n✨ Migration process complete!")
