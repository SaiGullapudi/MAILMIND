from database import get_db_connection

try:
    connection = get_db_connection()
    print("MAILMIND PostgreSQL connected successfully!")

    cursor = connection.cursor()
    cursor.execute("SELECT current_database();")

    print("Database:", cursor.fetchone()[0])

    cursor.close()
    connection.close()

except Exception as error:
    print("Database connection failed:", error)
