import mysql.connector

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'keerthi@1122',
    'database': 'climacare'
}

def column_exists(cursor, table, column):
    cursor.execute(f"SHOW COLUMNS FROM {table} LIKE '{column}'")
    return cursor.fetchone() is not None

def migrate():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # Update users table
        print("Migrating users table...")
        cursor.execute("ALTER TABLE users MODIFY password VARCHAR(255) NULL")
        cursor.execute("ALTER TABLE users MODIFY dob DATE NULL")
        cursor.execute("ALTER TABLE users MODIFY age INT NULL")
        cursor.execute("ALTER TABLE users MODIFY location VARCHAR(255) NULL")
        
        if not column_exists(cursor, 'users', 'google_id'):
            cursor.execute("ALTER TABLE users ADD COLUMN google_id VARCHAR(255) UNIQUE DEFAULT NULL")
        if not column_exists(cursor, 'users', 'profile_pic'):
            cursor.execute("ALTER TABLE users ADD COLUMN profile_pic TEXT DEFAULT NULL")

        # Update health_profile table
        print("Migrating health_profile table...")
        cols_to_add = [
            ('hypertension', 'BOOLEAN DEFAULT FALSE'),
            ('bronchitis', 'BOOLEAN DEFAULT FALSE'),
            ('migraine', 'BOOLEAN DEFAULT FALSE'),
            ('skin_sensitivity', 'BOOLEAN DEFAULT FALSE')
        ]
        
        for col, dtype in cols_to_add:
            if not column_exists(cursor, 'health_profile', col):
                cursor.execute(f"ALTER TABLE health_profile ADD COLUMN {col} {dtype}")

        conn.commit()
        cursor.close()
        conn.close()
        print("Migration completed successfully!")

    except mysql.connector.Error as err:
        print(f"Error: {err}")

if __name__ == "__main__":
    migrate()
