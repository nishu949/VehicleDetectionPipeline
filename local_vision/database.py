
import os
import psycopg2
from dotenv import load_dotenv
load_dotenv()

def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=os.getenv("DB_PORT", "5433"),
        database=os.getenv("DB_NAME", "vehicle_analytics"),
        user=os.getenv("DB_USER", "vehicle_user"),
        password=os.getenv("DB_PASSWORD")
    )


def insert_vehicle_event(vehicle_id, vehicle_type, color, direction, session_id):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO vehicle_events
            (vehicle_id, vehicle_type, color, direction, session_id)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (vehicle_id, vehicle_type, color, direction, session_id)
        )

        connection.commit()
        print("Vehicle event saved:", vehicle_id, vehicle_type)

    except Exception as error:
        if connection:
            connection.rollback()

        print("Database insertion failed:", error)

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

if __name__ == "__main__":
    try:
        connection = get_connection()
        print("Connected to PostgreSQL successfully!")
        connection.close()

    except Exception as error:
        print("Database connection failed:", error)
