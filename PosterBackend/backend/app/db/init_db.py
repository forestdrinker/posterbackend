"""
Database initialization script - creates all tables.
"""
from app.db.session import engine
from app.models import Base, Customer, User, Material, Template, Task, Product, SystemConfig

def init_db():
    """Create all tables in the database."""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ All tables created successfully!")
    
    # Print table names for verification
    print("\nCreated tables:")
    for table in Base.metadata.sorted_tables:
        print(f"  - {table.name}")

if __name__ == "__main__":
    init_db()
