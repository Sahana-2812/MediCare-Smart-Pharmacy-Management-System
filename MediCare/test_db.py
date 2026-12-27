
from db import get_db_connection

try:
    connection = get_db_connection()

    print("MySQL Connected Successfully!")

    connection.close()

except Exception as error:
    print("Database Connection Failed:", error)
