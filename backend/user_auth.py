
from database import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash


def register_user(name, email, password):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING user_id;
        """, (name, email.lower().strip(), password_hash))

        user_id = cursor.fetchone()[0]
        connection.commit()

        return {
            "success": True,
            "user_id": user_id,
            "message": "Registration successful"
        }

    except Exception as error:
        connection.rollback()

        if "unique" in str(error).lower():
            return {
                "success": False,
                "message": "Email already registered"
            }

        raise error

    finally:
        cursor.close()
        connection.close()


def login_user(email, password):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT user_id, password_hash
            FROM users
            WHERE email = %s;
        """, (email.lower().strip(),))

        user = cursor.fetchone()

        if user and user[1] and check_password_hash(user[1], password):
            return {
                "success": True,
                "user_id": user[0],
                "message": "Login successful"
            }

        return {
            "success": False,
            "message": "Invalid email or password"
        }

    finally:
        cursor.close()
        connection.close()
