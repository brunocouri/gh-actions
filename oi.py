import threading
import random
import string
import time
import mysql.connector

# Configurações de conexão com o MySQL
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "db_stress_test"
}

# Parâmetros do stress test
NUM_THREADS = 6           # usar 6 threads para não saturar o PC
TEST_DURATION = 5 * 60    # 5 minutos em segundos


def random_string(size=8):
    return ''.join(random.choice(string.ascii_letters) for _ in range(size))


def worker(thread_id, end_time):
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    ops_count = 0

    while time.time() < end_time:
        action = random.choice(["insert", "select", "update", "delete"])

        try:
            if action == "insert":
                cursor.execute(
                    "INSERT INTO stress_test (nome, valor) VALUES (%s, %s)",
                    (f"thread{thread_id}_{random_string()}", random.randint(1, 100000))
                )
                conn.commit()

            elif action == "select":
                cursor.execute("SELECT * FROM stress_test ORDER BY RAND() LIMIT 10")
                cursor.fetchall()

            elif action == "update":
                cursor.execute("SELECT id FROM stress_test ORDER BY RAND() LIMIT 1")
                row = cursor.fetchone()
                if row:
                    v_id = row[0]
                    cursor.execute(
                        "UPDATE stress_test SET valor = valor + 1 WHERE id = %s",
                        (v_id,)
                    )
                    conn.commit()

            elif action == "delete":
                cursor.execute("SELECT id FROM stress_test ORDER BY RAND() LIMIT 1")
                row = cursor.fetchone()
                if row:
                    v_id = row[0]
                    cursor.execute(
                        "DELETE FROM stress_test WHERE id = %s",
                        (v_id,)
                    )
                    conn.commit()

            ops_count += 1
            if ops_count % 500 == 0:
                print(f"[Thread {thread_id}] {ops_count} operações executadas...")

        except Exception as e:
            print(f"[Thread {thread_id}] Erro: {e}")
            conn.rollback()

    cursor.close()
    conn.close()
    print(f"[Thread {thread_id}] terminou com {ops_count} operações.")


def setup_database():
    conn = mysql.connector.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"]
    )
    cursor = conn.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS db_stress_test")
    cursor.close()
    conn.close()

    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stress_test (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nome VARCHAR(100),
            valor INT,
            created_at DATETIME DEFAULT NOW(),
            updated_at DATETIME DEFAULT NOW() ON UPDATE CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()


def main():
    setup_database()
    print("🚀 Iniciando teste de carga pesado por 5 minutos com 6 threads...")

    end_time = time.time() + TEST_DURATION
    threads = []

    for i in range(NUM_THREADS):
        t = threading.Thread(target=worker, args=(i, end_time))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    print("✅ Teste de carga finalizado.")


if __name__ == "__main__":
    main()
