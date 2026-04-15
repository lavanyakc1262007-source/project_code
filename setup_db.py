import mysql.connector

try:
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='keerthi@1122'
    )
    cursor = conn.cursor()

    with open('database.sql', 'r') as f:
        sql_script = f.read()

    # Split by semicolon to execute one statement at a time
    for statement in sql_script.split(';'):
        if statement.strip():
            cursor.execute(statement)

    conn.commit()
    cursor.close()
    conn.close()
    print("Database configured successfully!")

except mysql.connector.Error as err:
    print(f"Error: {err}")
