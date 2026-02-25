from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
import os
import sys

# Get the correct base directory for database location
def get_db_path():
    """Get the absolute path for the database file."""
    if getattr(sys, 'frozen', False):
        # Running as bundled EXE - use exe directory
        base = os.path.dirname(sys.executable)
    else:
        # Running from source - use project directory
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "battery_shop.db")

DB_PATH = get_db_path()
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()


def run_migrations():
    """Run database migrations for new columns"""
    with engine.connect() as conn:
        # Check and add paid_amount to khata_bills
        try:
            conn.execute(text("SELECT paid_amount FROM khata_bills LIMIT 1"))
        except:
            try:
                conn.execute(text("ALTER TABLE khata_bills ADD COLUMN paid_amount FLOAT DEFAULT 0"))
                conn.commit()
                print("Migration: Added paid_amount to khata_bills")
            except Exception as e:
                print(f"Migration warning: {e}")
        
        # Check and add invoice_id to khata_payments
        try:
            conn.execute(text("SELECT invoice_id FROM khata_payments LIMIT 1"))
        except:
            try:
                conn.execute(text("ALTER TABLE khata_payments ADD COLUMN invoice_id INTEGER"))
                conn.commit()
                print("Migration: Added invoice_id to khata_payments")
            except Exception as e:
                print(f"Migration warning: {e}")
        
        # Check and add created_date to khata_bill_items
        try:
            conn.execute(text("SELECT created_date FROM khata_bill_items LIMIT 1"))
        except:
            try:
                conn.execute(text("ALTER TABLE khata_bill_items ADD COLUMN created_date DATETIME"))
                conn.commit()
                print("Migration: Added created_date to khata_bill_items")
            except Exception as e:
                print(f"Migration warning: {e}")
        
        # Check and add user_name to bills
        try:
            conn.execute(text("SELECT user_name FROM bills LIMIT 1"))
        except:
            try:
                conn.execute(text("ALTER TABLE bills ADD COLUMN user_name TEXT DEFAULT 'Admin'"))
                conn.commit()
                print("Migration: Added user_name to bills")
            except Exception as e:
                print(f"Migration warning: {e}")

        # Create expenses table if not exists
        try:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY,
                    date DATETIME NOT NULL,
                    description VARCHAR(300) NOT NULL,
                    amount FLOAT NOT NULL DEFAULT 0,
                    created_date DATETIME
                )
            """))
            conn.commit()
        except Exception as e:
            print(f"Migration warning (expenses): {e}")

        # Create product_history table if not exists
        try:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS product_history (
                    id INTEGER PRIMARY KEY,
                    product_id INTEGER NOT NULL,
                    action VARCHAR(50) NOT NULL,
                    details VARCHAR(500),
                    timestamp DATETIME,
                    FOREIGN KEY (product_id) REFERENCES products(id)
                )
            """))
            conn.commit()
        except Exception as e:
            print(f"Migration warning (product_history): {e}")
