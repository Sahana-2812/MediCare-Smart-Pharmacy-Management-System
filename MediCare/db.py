
import pymysql

def get_db_connection():
    connection = pymysql.connect(
        host="localhost",
        user="root",
        password="Sahana@2812",
        database="medicare_db",
        port=3306,
        cursorclass=pymysql.cursors.DictCursor
    )

    return connection
