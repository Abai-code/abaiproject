import psycopg2
from psycopg2.extras import RealDictCursor

# Конфигурация базы данных (такая же, как в app.py)
DB_CONFIG = {
    "dbname": "Abai_hotel",
    "user": "postgres",
    "password": "1234",
    "host": "localhost",
    "port": "5432",
    "options": "-c client_encoding=utf8"
}

def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"Ошибка подключения к БД комнат: {e}")
        return None

def init_rooms_db():
    conn = get_db_connection()
    if not conn: return

    cur = conn.cursor()
    
    # Создаем таблицу rooms, если её нет
    cur.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            id SERIAL PRIMARY KEY,
            room_type TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER DEFAULT 5, 
            image_url TEXT
        );
    """)
    
    # Проверяем, пустая ли таблица
    cur.execute("SELECT COUNT(*) FROM rooms")
    count = cur.fetchone()[0]
    
    # Если таблица пустая, заполняем её
    if count == 0:
        initial_data = [
            ("Standard", 120, 10, "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&q=80&w=800"),
            ("Deluxe", 180, 5, "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&q=80&w=800"),
            ("Suite", 280, 3, "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&q=80&w=800"),
            ("Presidential", 500, 1, "https://images.unsplash.com/photo-1582719508461-905c673771fd?auto=format&fit=crop&q=80&w=800"),
            ("Family", 150, 4, "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&q=80&w=800"),
            ("Studio", 90, 8, "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&q=80&w=600")
        ]
        
        for r_type, price, qty, img in initial_data:
            cur.execute("""
                INSERT INTO rooms (room_type, price, quantity, image_url)
                VALUES (%s, %s, %s, %s)
            """, (r_type, price, qty, img))
            
        print("✅ Комнаты успешно добавлены!")

    conn.commit()
    cur.close()
    conn.close()

def get_all_rooms_from_db():
    conn = get_db_connection()
    if not conn: return []
    
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM rooms ORDER BY id ASC")
    rows = cur.fetchall()
    
    cur.close()
    conn.close()
    
    for row in rows:
        row['id'] = str(row['id'])
    return rows

def get_room_quantity(room_id):
    conn = get_db_connection()
    if not conn: return 0
    cur = conn.cursor()
    cur.execute("SELECT quantity FROM rooms WHERE id = %s", (room_id,))
    res = cur.fetchone()
    cur.close()
    conn.close()
    return res[0] if res else 0

# --- ФУНКЦИЯ ДЛЯ ОБНОВЛЕНИЯ КОЛИЧЕСТВА (ЖАҢА) ---
def set_room_quantity(room_type_name, new_quantity):
    conn = get_db_connection()
    if not conn: return
    cur = conn.cursor()
    
    # Обновляем количество по названию типа (например, 'Standard')
    cur.execute("UPDATE rooms SET quantity = %s WHERE room_type = %s", (new_quantity, room_type_name))
    
    if cur.rowcount > 0:
        print(f"✅ {room_type_name}: саны {new_quantity}-ге өзгертілді!")
    else:
        print(f"⚠️ {room_type_name} табылмады!")
        
    conn.commit()
    cur.close()
    conn.close()

# --- БҰЛ ЖЕРДЕ САНДАРДЫ ӨЗГЕРТЕСІЗ ---
if __name__ == "__main__":
    init_rooms_db() # Базаны тексереді
    
    # Мына жерге қалаған сандарыңызды жазыңыз:
    # ("Standard", 5) деген сөз -> Стандарт бөлме 5 дана болсын
    
    set_room_quantity("Standard", 5)      # 5 комната
    set_room_quantity("Deluxe", 4)        # 4 комната
    set_room_quantity("Suite", 2)         # 2 комната
    set_room_quantity("Family", 3)        # 3 комната
    set_room_quantity("Presidential", 1)  # 1 комната
    set_room_quantity("Studio", 6)        # 6 комната