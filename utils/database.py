import mysql.connector


def get_db_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Srinidhi@17",
        database="ai_resume_analyzer"
    )

    return connection