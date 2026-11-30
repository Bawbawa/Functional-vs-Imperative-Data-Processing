import sqlite3


def get_sqlite_tables(database_path):

    connection = sqlite3.connect(database_path)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name;
        """)

        tables = cursor.fetchall()

        return [table[0] for table in tables]

    finally:
        connection.close()