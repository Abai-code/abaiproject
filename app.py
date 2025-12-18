import streamlit as st
import datetime
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
import subprocess
import os 

print("Іздеу жүріп жатыр... Күте тұрыңыз...")
search_paths = [
    r"C:\Program Files\PostgreSQL",
    r"C:\Program Files (x86)\PostgreSQL",
    r"C:\Program Files\pgAdmin 4",
    r"C:\Users", 
]

found = False
for path in search_paths:
    if os.path.exists(path):
        for root, dirs, files in os.walk(path):
            if "pg_dump.exe" in files:
                full_path = os.path.join(root, "pg_dump.exe")
                print(f"\n✅ ТАБЫЛДЫ! Мына жолды көшіріп алыңыз:\n")
                print(f'pg_dump_path = r"{full_path}"')
                print("\n------------------------------------------------")
                found = True
                break
    if found: break

if not found:
    print("\n❌ Өкінішке орай, pg_dump.exe табылмады. PostgreSQL қайта орнату керек болуы мүмкін.")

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
        return None

def init_db():
    conn = get_db_connection()
    if not conn: return

    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'guest' 
        );
    """)
    try:
        cur.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'guest';")
    except psycopg2.ProgrammingError:
        conn.rollback()
    else:
        conn.commit()

    cur.execute("""
        INSERT INTO users (username, password, role) 
        VALUES (%s, %s, 'admin') 
        ON CONFLICT (username) DO NOTHING;
    """, ('admin', '1234'))
    cur.execute("UPDATE users SET role = 'admin' WHERE username = 'admin';")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id TEXT PRIMARY KEY,
            room_id TEXT NOT NULL,
            room_name TEXT NOT NULL,
            guest_name TEXT NOT NULL,
            guest_email TEXT,
            guest_phone TEXT,
            check_in DATE NOT NULL,
            check_out DATE NOT NULL,
            guests INTEGER NOT NULL,
            total_price REAL NOT NULL,
            status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            booked_by_username TEXT REFERENCES users(username) 
        );
    """)
    try:
        cur.execute("""
            ALTER TABLE bookings 
            ADD CONSTRAINT fk_bookings_users 
            FOREIGN KEY (booked_by_username) 
            REFERENCES users(username);
        """)
        conn.commit()
    except Exception:
        conn.rollback()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id SERIAL PRIMARY KEY,
            username TEXT NOT NULL REFERENCES users(username),
            rating INTEGER NOT NULL,
            comment TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id SERIAL PRIMARY KEY,
            full_name TEXT NOT NULL,
            position TEXT NOT NULL,
            phone TEXT,
            salary REAL,
            schedule TEXT,
            hire_date DATE DEFAULT CURRENT_DATE
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            role TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'active',
            created_by TEXT REFERENCES users(username),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    try:
        cur.execute("""
            ALTER TABLE tasks 
            ADD CONSTRAINT fk_tasks_users 
            FOREIGN KEY (created_by) 
            REFERENCES users(username);
        """)
        conn.commit()
    except Exception:
        conn.rollback()

    conn.commit()
    cur.close()
    conn.close()

# ҚОЛДАНУШЫЛАРМЕН ЖҰМЫС
def add_user_to_db(username, password, role='guest'):
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)", (username, password, role))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except psycopg2.IntegrityError:
        conn.rollback() 
        return False
    except Exception:
        return False

def get_user_data(username):
    conn = get_db_connection()
    if not conn: return None
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT password, role FROM users WHERE username = %s", (username,))
    user = cur.fetchone()
    cur.close()
    conn.close()
    return user

def delete_user_by_name(username):
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE username = %s AND username != 'admin'", (username,))
        deleted = cur.rowcount > 0
        conn.commit()
        cur.close()
        conn.close()
        return deleted
    except Exception:
        return False

# ТАПСЫРМАЛАРМЕН ЖҰМЫС
def add_task_to_db(role, description, created_by):
    conn = get_db_connection()
    if not conn: return False
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO tasks (role, description, created_by) VALUES (%s, %s, %s)", (role, description, created_by))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception:
        return False

def get_tasks_for_role(role):
    conn = get_db_connection()
    if not conn: return []
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM tasks WHERE role = %s AND status = 'active' ORDER BY created_at DESC", (role,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def complete_task_in_db(task_id):
    conn = get_db_connection()
    if not conn: return
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status = 'done' WHERE id = %s", (task_id,))
    conn.commit()
    cur.close()
    conn.close()

# БРОНДАУ ЖҮЙЕСІ 
def save_booking_to_db(data):
    conn = get_db_connection()
    if not conn: return
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO bookings (
            id, room_id, room_name, guest_name, guest_email, guest_phone, 
            check_in, check_out, guests, total_price, status, created_at, booked_by_username
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        data['id'], data['roomId'], data['roomName'], 
        data['guestName'], data['guestEmail'], data['guestPhone'],
        data['checkIn'], data['checkOut'], data['guests'], 
        data['totalPrice'], data['status'], data['createdAt'],
        data['bookedByUsername'] 
    ))
    conn.commit()
    cur.close()
    conn.close()

def load_bookings_from_db(username):
    conn = get_db_connection()
    if not conn: return []
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM bookings WHERE booked_by_username = %s ORDER BY created_at DESC", (username,))
    rows = cur.fetchall()
    bookings = [format_booking_row(row) for row in rows]
    cur.close()
    conn.close()
    return bookings

def load_all_bookings_from_db():
    conn = get_db_connection()
    if not conn: return []
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM bookings ORDER BY created_at DESC") 
    rows = cur.fetchall()
    bookings = [format_booking_row(row) for row in rows]
    cur.close()
    conn.close()
    return bookings

def format_booking_row(row):
    return {
        'id': row['id'], 'roomId': row['room_id'], 'roomName': row['room_name'],
        'guestName': row['guest_name'], 'guestEmail': row['guest_email'], 'guestPhone': row['guest_phone'],
        'checkIn': str(row['check_in']), 'checkOut': str(row['check_out']),
        'guests': row['guests'], 'totalPrice': row['total_price'], 'status': row['status'],
        'createdAt': row['created_at'], 'booked_by_username': row.get('booked_by_username') 
    }

def update_booking_status_in_db(booking_id, new_status):
    conn = get_db_connection()
    if not conn: return
    cur = conn.cursor()
    cur.execute("UPDATE bookings SET status = %s WHERE id = %s", (new_status, booking_id))
    conn.commit()
    cur.close()
    conn.close()

def check_availability(room_id, check_in_date, check_out_date):
    conn = get_db_connection()
    if not conn: return False 
    cur = conn.cursor()
    query = """
        SELECT COUNT(*) FROM bookings 
        WHERE room_id = %s AND status = 'confirmed'
        AND check_in < %s AND check_out > %s
    """
    cur.execute(query, (str(room_id), check_out_date, check_in_date))
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count == 0

# статистика функция
def load_rooms_to_clean():
    conn = get_db_connection()
    if not conn: return []
    cur = conn.cursor(cursor_factory=RealDictCursor)
    today = datetime.date.today()
    cur.execute("""
        SELECT * FROM bookings 
        WHERE status = 'confirmed' AND check_in <= %s AND check_out >= %s
        ORDER BY check_out ASC
    """, (today, today))
    rows = cur.fetchall()
    bookings = [format_booking_row(row) for row in rows]
    cur.close()
    conn.close()
    return bookings

def load_active_guests_today():
    conn = get_db_connection()
    if not conn: return []
    cur = conn.cursor(cursor_factory=RealDictCursor)
    today = datetime.date.today()
    cur.execute("""
        SELECT * FROM bookings 
        WHERE status = 'confirmed' AND check_in <= %s AND check_out >= %s
        ORDER BY room_id ASC
    """, (today, today))
    rows = cur.fetchall()
    bookings = [format_booking_row(row) for row in rows]
    cur.close()
    conn.close()
    return bookings

# Чек
def generate_receipt_text(booking):
    created_at_str = str(booking['createdAt'])
    receipt = f"""
========================================
           GRAND HOTEL ASTANA
          Чек / Receipt / Түбіртек
========================================
Бронь № / Booking ID: {booking['id']}
Уақыты / Date: {created_at_str[:16]}
----------------------------------------
Қонақ / Guest:     {booking['guestName']}
Телефон / Phone:   {booking['guestPhone']}
Бөлме / Room:      {booking['roomName']}
----------------------------------------
Кіру / Check-in:   {booking['checkIn']}
Шығу / Check-out:  {booking['checkOut']}
Қонақтар / Guests: {booking['guests']}
----------------------------------------
ТӨЛЕМ / TOTAL:     ${booking['totalPrice']}
STATUS:            {booking['status'].upper()}
========================================
       Бізді таңдағаныңызға рахмет!
          Thank you for choosing us!
========================================
"""
    return receipt

#  ФУНКЦИЯЛАР ПІКІРЛЕР
def add_review_to_db(username, rating, comment):
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO reviews (username, rating, comment) VALUES (%s, %s, %s)", (username, rating, comment))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception:
        return False

def get_all_reviews_from_db():
    conn = get_db_connection()
    if not conn: return []
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM reviews ORDER BY created_at DESC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def delete_review_from_db(review_id, username, role):
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        if role == 'admin':
            cur.execute("DELETE FROM reviews WHERE id = %s", (review_id,))
        else:
            cur.execute("DELETE FROM reviews WHERE id = %s AND username = %s", (review_id, username))
        conn.commit()
        return cur.rowcount > 0
    except Exception:
        return False

# ФУНКЦИЯЛАР ҚЫЗМЕТКЕРЛЕР 
def add_employee_to_db(full_name, position, phone, salary, schedule):
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO employees (full_name, position, phone, salary, schedule) 
            VALUES (%s, %s, %s, %s, %s)
        """, (full_name, position, phone, salary, schedule))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(e)
        return False

def get_all_employees():
    conn = get_db_connection()
    if not conn: return []
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM employees ORDER BY id DESC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def delete_employee_from_db(emp_id):
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM employees WHERE id = %s", (emp_id,))
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception:
        return False

init_db()

LANGUAGES = {
    'page_title': {'kz': 'Grand Қонақ үй', 'ru': 'Отель Grand', 'en': 'Grand Hotel'},
    'menu_title': {'kz': 'Мәзір', 'ru': 'Меню', 'en': 'Menu'},
    'tab_browse': {'kz': '🏠 Бөлмелер', 'ru': '🏠 Номера', 'en': '🏠 Rooms'},
    'tab_bookings': {'kz': '📅 Менің брондауларым', 'ru': '📅 Мои бронирования', 'en': '📅 My Bookings'},
    'tab_admin_bookings': {'kz': '📅 Барлық брондаулар', 'ru': '📅 Бронированные комнаты', 'en': '📅 All Bookings'}, 
    
    'tab_maid': {'kz': '🧹 Тазалау (Горничная)', 'ru': '🧹 Уборка (Горничная)', 'en': '🧹 Cleaning (Maid)'},
    'tab_security': {'kz': '🛡️ Күзет (Охрана)', 'ru': '🛡️ Охрана (Security)', 'en': '🛡️ Security'},
    'tab_chef': {'kz': '👨‍🍳 Асхана (Повар)', 'ru': '👨‍🍳 Кухня (Chef)', 'en': '👨‍🍳 Kitchen'},
    
    'tab_reviews': {'kz': '⭐ Пікірлер', 'ru': '⭐ Отзывы', 'en': '⭐ Reviews'},
    'reviews_header': {'kz': 'Қонақтардың пікірлері', 'ru': 'Отзывы гостей', 'en': 'Guest Reviews'},
    'leave_review': {'kz': 'Пікір қалдыру', 'ru': 'Оставить отзыв', 'en': 'Leave a review'},
    'rating_label': {'kz': 'Бағалау (1-5)', 'ru': 'Оценка (1-5)', 'en': 'Rating (1-5)'},
    'comment_label': {'kz': 'Сіздің пікіріңіз', 'ru': 'Ваш комментарий', 'en': 'Your comment'},
    'submit_review': {'kz': 'Жіберу', 'ru': 'Отправить', 'en': 'Submit'},
    'login_to_review': {'kz': 'Пікір қалдыру үшін жүйеге кіріңіз.', 'ru': 'Войдите, чтобы оставить отзыв.', 'en': 'Please log in to leave a review.'},
    'review_success': {'kz': 'Пікіріңізге рахмет!', 'ru': 'Спасибо за ваш отзыв!', 'en': 'Thank you for your review!'},
    'no_reviews': {'kz': 'Әзірге пікірлер жоқ. Бірінші болыңыз!', 'ru': 'Отзывов пока нет. Будьте первым!', 'en': 'No reviews yet. Be the first!'},
    'delete_review': {'kz': 'Жою', 'ru': 'Удалить', 'en': 'Delete'},

    'tab_about': {'kz': 'ℹ️ Біз туралы', 'ru': 'ℹ️ О нас', 'en': 'ℹ️ About Us'},
    'about_header': {'kz': 'Біз жайлы', 'ru': 'О нашем отеле', 'en': 'About Our Hotel'},
    
    # описание
    'about_text': {
        'kz': """
        Grand Hotel Astana – қаланың көрікті жерінде, Гейдар Әлиев көшесі, 14 мекенжайында орналасқан заманауи қонақ үй.
        
        Біздің артықшылықтарымыз:
        • 🌟 Жоғары сапалы қызмет көрсету;
        • 🛏️ Барлық жағдайы жасалған кең бөлмелер;
        • 🍽️ Дәмді тағамдары бар мейрамхана;
        • 🛡️ Тәулік бойы қауіпсіздік және күзет.
        
        Сіз іскерлік сапармен келсеңіз де, отбасыңызбен демалсаңыз да, біз сізге ұмытылмас әсер сыйлауға дайынбыз!
        """,
        'ru': """
        Grand Hotel Astana — это современный отель, расположенный в живописном районе города по адресу ул. Гейдара Алиева, 14.
        
        Наши преимущества:
        • 🌟 Высокий уровень обслуживания;
        • 🛏️ Просторные номера со всеми удобствами;
        • 🍽️ Ресторан с изысканной кухней;
        • 🛡️ Круглосуточная охрана и безопасность.
        
        Будь то деловая поездка или семейный отдых, мы готовы подарить вам незабываемые впечатления!
        """,
        'en': """
        Grand Hotel Astana is a modern hotel located in a scenic area at 14 Heydar Aliyev Street.
        
        Our advantages:
        • 🌟 High level of service;
        • 🛏️ Spacious rooms with all amenities;
        • 🍽️ Restaurant with delicious cuisine;
        • 🛡️ 24/7 security and safety.
        
        Whether you are on a business trip or a family vacation, we are ready to give you an unforgettable experience!
        """
    },
    
    'contact_title': {'kz': 'Байланыс', 'ru': 'Контакты', 'en': 'Contacts'},
    
    # МЕКЕНЖАЙ
    'address': {
        'kz': 'Мекен-жайы: Гейдар Әлиев көшесі, 14, Астана', 
        'ru': 'Адрес: ул. Гейдара Алиева, 14, Астана', 
        'en': 'Address: 14 Heydar Aliyev Street, Astana'
    },
    
    'phone': {'kz': 'Телефон: +7 (777) 123-45-67', 'ru': 'Телефон: +7 (777) 123-45-67', 'en': 'Phone: +7 (777) 123-45-67'},
    'tab_staff': {'kz': '👥 Қызметкерлер', 'ru': '👥 Персонал', 'en': '👥 Staff'},
    'staff_header': {'kz': 'Қызметкерлерді басқару', 'ru': 'Управление персоналом', 'en': 'Staff Management'},
    'add_staff': {'kz': 'Қызметкер қосу', 'ru': 'Добавить сотрудника', 'en': 'Add Employee'},
    'emp_name': {'kz': 'Аты-жөні', 'ru': 'ФИО', 'en': 'Full Name'},
    'emp_position': {'kz': 'Лауазымы', 'ru': 'Должность', 'en': 'Position'},
    'emp_phone': {'kz': 'Телефон', 'ru': 'Телефон', 'en': 'Phone'},
    'emp_salary': {'kz': 'Жалақы ($)', 'ru': 'Зарплата ($)', 'en': 'Salary ($)'},
    'emp_schedule': {'kz': 'Кесте', 'ru': 'График', 'en': 'Schedule'},
    'emp_add_btn': {'kz': 'Қосу', 'ru': 'Добавить', 'en': 'Add'},
    'emp_list': {'kz': 'Қызметкерлер тізімі', 'ru': 'Список сотрудников', 'en': 'Employee List'},
    'access_denied': {'kz': 'Бұл бөлім тек әкімшіге қолжетімді!', 'ru': 'Этот раздел доступен только администратору!', 'en': 'This section is for admins only!'},
    
    'tab_tasks': {'kz': '📋 Тапсырма беру', 'ru': '📋 Дать задание', 'en': '📋 Assign Task'},
    'task_new': {'kz': 'Жаңа тапсырма', 'ru': 'Новая задача', 'en': 'New Task'},
    'task_for': {'kz': 'Кімге?', 'ru': 'Кому?', 'en': 'For whom?'},
    'task_text': {'kz': 'Тапсырма мәтіні', 'ru': 'Текст задачи', 'en': 'Task description'},
    'task_send': {'kz': 'Жіберу', 'ru': 'Отправить', 'en': 'Send'},
    'task_done': {'kz': 'Орындалды ✅', 'ru': 'Выполнено ✅', 'en': 'Done ✅'},
    'task_list': {'kz': 'Менің тапсырмаларым', 'ru': 'Мои задачи', 'en': 'My Tasks'},
    'no_tasks': {'kz': 'Тапсырмалар жоқ', 'ru': 'Нет задач', 'en': 'No tasks'},
    'task_prefix': {'kz': 'ТАПСЫРМА', 'ru': 'ЗАДАНИЕ', 'en': 'TASK'}, 
    
    'create_login_header': {'kz': 'Жүйеге кіру деректерін жасау', 'ru': 'Создать логин для входа', 'en': 'Create Login Credentials'},
    'username_staff': {'kz': 'Қызметкер логині', 'ru': 'Логин сотрудника', 'en': 'Staff Username'},
    'password_staff': {'kz': 'Қызметкер құпия сөзі', 'ru': 'Пароль сотрудника', 'en': 'Staff Password'},

    'logout': {'kz': 'Шығу', 'ru': 'Выход', 'en': 'Logout'},
    'auth_header': {'kz': 'Авторизация', 'ru': 'Авторизация', 'en': 'Authorization'},
    'login': {'kz': 'Кіру', 'ru': 'Вход', 'en': 'Login'},
    'register': {'kz': 'Тіркелу', 'ru': 'Регистрация', 'en': 'Register'},
    'login_input': {'kz': 'Логин', 'ru': 'Логин', 'en': 'Login'},
    'password_input': {'kz': 'Құпия сөз', 'ru': 'Пароль', 'en': 'Password'},
    'new_user': {'kz': 'Жаңа Логин', 'ru': 'Новый Логин', 'en': 'New Login'},
    'new_pass': {'kz': 'Жаңа Құпия сөз', 'ru': 'Новый Пароль', 'en': 'New Password'},
    'welcome': {'kz': 'Қош келдіңіз', 'ru': 'Добро пожаловать', 'en': 'Welcome'},
    'role_label': {'kz': 'Сіздің рөліңіз', 'ru': 'Ваша роль', 'en': 'Your Role'},
    'login_error': {'kz': 'Логин немесе құпия сөз қате!', 'ru': 'Неверный логин или пароль!', 'en': 'Invalid login or password!'},
    'user_exists': {'kz': 'Бұл логин бос емес!', 'ru': 'Этот логин занят!', 'en': 'This username is taken!'},
    'reg_success': {'kz': 'Тіркелу сәтті! Енді кіріңіз.', 'ru': 'Регистрация успешна! Теперь войдите.', 'en': 'Registration successful! Now log in.'},
    'fill_all': {'kz': 'Барлық өрістерді толтырыңыз.', 'ru': 'Заполните все поля.', 'en': 'Please fill in all fields.'},
    'new_pass_repeat': {'kz': 'Құпия сөзді қайталаңыз', 'ru': 'Повторите пароль', 'en': 'Repeat Password'},
    'pass_not_match': {'kz': 'Құпия сөздер сәйкес келмеді!', 'ru': 'Пароли не совпадают!', 'en': 'Passwords do not match!'},
    
    'search_label': {'kz': 'Іздеу', 'ru': 'Поиск', 'en': 'Search'},
    'search_placeholder': {'kz': 'Бөлме атауы немесе сипаттамасы...', 'ru': 'Название номера или описание...', 'en': 'Room name or description...'},
    'room_type_label': {'kz': 'Бөлме түрі', 'ru': 'Тип номера', 'en': 'Room Type'},
    'all': {'kz': 'Барлығы', 'ru': 'Все', 'en': 'All'},
    'max_price': {'kz': 'Максималды баға', 'ru': 'Максимальная цена', 'en': 'Maximum Price'},
    'rooms_shown_prefix': {'kz': 'бөлме көрсетілуде', 'ru': 'номеров отображается', 'en': 'rooms shown'},
    'not_found': {'kz': 'Сіздің критерийлеріңізге сәйкес бөлмелер табылмады.', 'ru': 'Номера, соответствующие вашим критериям, не найдены.', 'en': 'No rooms found matching your criteria.'},
    'book_btn': {'kz': 'Брондау', 'ru': 'Забронировать', 'en': 'Book'},
    'form_header': {'kz': '📝 Брондауды рәсімдеу', 'ru': '📝 Оформление бронирования', 'en': '📝 Complete Booking'},
    'selected_room': {'kz': 'Сіз таңдадыңыз', 'ru': 'Вы выбрали', 'en': 'You selected'},
    'per_night': {'kz': '/ түн', 'ru': '/ ночь', 'en': '/ night'},
    'guest_name': {'kz': 'Аты-жөні', 'ru': 'Имя', 'en': 'Name'},
    'guest_email': {'kz': 'Email', 'ru': 'Email', 'en': 'Email'},
    'guest_phone': {'kz': 'Телефон', 'ru': 'Телефон', 'en': 'Phone'},
    'guest_count': {'kz': 'Қонақ саны', 'ru': 'Количество гостей', 'en': 'Number of Guests'},
    'check_in': {'kz': 'Кіру күні', 'ru': 'Дата заезда', 'en': 'Check-in Date'},
    'check_out': {'kz': 'Шығу күні', 'ru': 'Дата выезда', 'en': 'Check-out Date'},
    'confirm_booking': {'kz': 'Брондауды растау', 'ru': 'Подтвердить бронирование', 'en': 'Confirm Booking'},
    'cancel': {'kz': 'Бас тарту', 'ru': 'Отмена', 'en': 'Cancel'},
    'checkout_error': {'kz': 'Шығу күні кіру күнінен кейін болуы керек!', 'ru': 'Дата выезда должна быть после даты заезда!', 'en': 'Check-out date must be after check-in date!'},
    'name_required': {'kz': 'Аты-жөніңізді енгізіңіз!', 'ru': 'Введите ваше имя!', 'en': 'Please enter your name!'},
    'email_required': {'kz': 'Email мекенжайын енгізіңіз!', 'ru': 'Введите ваш Email!', 'en': 'Please enter your Email!'},
    'phone_required': {'kz': 'Телефон нөмірін енгізіңіз!', 'ru': 'Введите номер телефона!', 'en': 'Please enter your phone number!'},
    'booking_success': {'kz': 'Брондау сәтті расталды!', 'ru': 'Бронирование успешно подтверждено!', 'en': 'Booking successfully confirmed!'},
    'bookings_subheader': {'kz': 'Менің брондауларым', 'ru': 'Мои бронирования', 'en': 'My Bookings'},
    'bookings_caption': {'kz': 'Қонақ үй брондауларыңызды қарау және басқару', 'ru': 'Просмотр и управление бронированиями отеля', 'en': 'View and manage your hotel bookings'},
    'no_bookings': {'kz': 'Әзірге брондаулар жоқ.', 'ru': 'Пока бронирований нет.', 'en': 'No bookings yet.'},
    'guest_label': {'kz': 'Қонақ', 'ru': 'Гость', 'en': 'Guest'},
    'booked_at': {'kz': 'Брондалған уақыты', 'ru': 'Время бронирования', 'en': 'Booked At'},
    'total_price': {'kz': 'Жалпы құны', 'ru': 'Общая стоимость', 'en': 'Total Price'},
    'status_label': {'kz': 'Статус', 'ru': 'Статус', 'en': 'Status'},
    'status_confirmed': {'kz': 'Расталды', 'ru': 'Подтверждено', 'en': 'Confirmed'},
    'status_cancelled': {'kz': 'Жойылды', 'ru': 'Отменено', 'en': 'Cancelled'},
    'cancel_booking_btn': {'kz': 'Жою', 'ru': 'Отменить', 'en': 'Cancel'},
    'cancel_error_late': {'kz': 'Кіруге 1 күн қалғанда бас тарту мүмкін емес!', 'ru': 'Отмена невозможна менее чем за 1 день до заезда!', 'en': 'Cancellation is not available less than 1 day before check-in!'},
    'not_logged_in_info': {'kz': '👈 Жалғастыру үшін сол жақтағы панель арқылы жүйеге кіріңіз немесе тіркеліңіз.', 'ru': '👈 Пожалуйста, войдите или зарегистрируйтесь через панель слева, чтобы продолжить.', 'en': '👈 Please log in or register via the panel on the left to continue.'},
    'admin_warning': {'kz': "⚠️ **Әкімші режимі:** Сіз жүйедегі **БАРЛЫҚ** брондауларды көресіз.", 'ru': "⚠️ **Режим Администратора:** Вы видите **ВСЕ** бронирования в системе.", 'en': "⚠️ **Administrator Mode:** You are viewing **ALL** bookings in the system."},
    
    'empty_list': {'kz': 'Тізім бос', 'ru': 'Пусто', 'en': 'Empty'},
    'all_clean': {'kz': 'Барлығы таза!', 'ru': 'Все чисто!', 'en': 'All clean!'},
    'no_employees': {'kz': 'Қызметкерлер табылмады', 'ru': 'Сотрудники не найдены', 'en': 'No employees found'},
    'time_up': {'kz': '⚠️ Уақыт бітті!', 'ru': '⚠️ Время вышло!', 'en': '⚠️ Time is up!'},
    'checkout_done': {'kz': 'Қонақ шығарылды! Тазалауға тапсырма берілді.', 'ru': 'Гость выселен! Задание на уборку создано.', 'en': 'Guest checked out! Cleaning task created.'},
}

ROLES_TRANSLATION = {
    "Manager": {'kz': 'Менеджер', 'ru': 'Менеджер', 'en': 'Manager'},
    "Receptionist": {'kz': 'Қабылдаушы (Ресепшн)', 'ru': 'Администратор (Ресепшн)', 'en': 'Receptionist'},
    "Maid": {'kz': 'Бөлме тазалаушы', 'ru': 'Горничная', 'en': 'Maid'},
    "Security": {'kz': 'Күзетші', 'ru': 'Охрана', 'en': 'Security'},
    "Chef": {'kz': 'Аспаз', 'ru': 'Повар', 'en': 'Chef'},
    "Other": {'kz': 'Басқа', 'ru': 'Другое', 'en': 'Other'}
}

ROOM_TRANSLATIONS = {
    "1": { 
       'kz': {'name': "Делюкс Twin (Көрмеге көрініс)", 'description': "Көрме кешеніне әдемі көрінісі ашылатын, екі бөлек кереуетті жайлы Делюкс бөлмесі."},
        'ru': {'name': "Делюкс Twin (Вид на выставку)", 'description': "Двухместный номер Делюкс с 2 отдельными кроватями и панорамным видом на выставочный комплекс."},
        'en': {'name': "Deluxe Twin - Exhibition View", 'description': "A Deluxe Twin room with two separate beds and a scenic view of the Exhibition Center."}
    },
    "2": { 
        'kz': {'name': "Люкс бөлме", 'description': "Сәнді жиһазбен және керемет көріністермен кең бөлме."},
        'ru': {'name': "Номер Люкс", 'description': "Просторный номер с роскошной мебелью и прекрасным видом."},
        'en': {'name': "Deluxe Room", 'description': "A spacious room with luxurious furniture and excellent views."}
    },
    "3": { 
        'kz': {'name': "Делюкс King (Терезесі бар)", 'description': "Табиғи жарық түсетін терезесі және King-size өлшемді үлкен кереуеті бар жайлы бөлме."},
        'ru': {'name': "Делюкс King с окном", 'description': "Уютный номер Делюкс с большой кроватью King-size и окном, обеспечивающим естественное освещение."},
        'en': {'name': "Deluxe King with Window", 'description': "A comfortable Deluxe room featuring a King-size bed and a window for natural light."}
    },
    "4": { 
       'kz': {'name': "Суперлюкс King", 'description': "King-size өлшемді үлкен кереуеті бар, жайлылығы жоғары және кең бөлме."},
        'ru': {'name': "Суперлюкс King", 'description': "Просторный номер высшей категории с роскошной кроватью размера «king-size»."},
        'en': {'name': "Super Deluxe King", 'description': "A premium, spacious room featuring a luxurious King-size bed."}
    },
    "5": {
       'kz': {'name': "Арнайы King бөлмесі", 'description': "Мүмкіндігі шектеулі жандарға арналған, King-size кереуеті бар кең әрі ыңғайлы бөлме."},
        'ru': {'name': "Номер King (Accessible)", 'description': "Номер с кроватью «king-size», специально оборудованный для гостей с ограниченными физическими возможностями."},
        'en': {'name': "Accessible King Room", 'description': "A room with a King-size bed, specially adapted for guests with reduced mobility or disabilities."}
    },
    "6": {
        'kz': {'name': "Екі орынды Делюкс", 'description': "Екі бөлек кереуеті бар жайлы әрі кең бөлме."},
        'ru': {'name': "Двухместный Делюкс", 'description': "Просторный номер Делюкс с двумя отдельными кроватями."},
        'en': {'name': "Deluxe Twin Room", 'description': "A spacious Deluxe room with two separate beds."}
    }
}

INITIAL_ROOMS = [
  {
        "id": "6", 
        "price": 90, 
        "type": "", 
        "images": [
            "https://i.ibb.co.com/JWdLcBX7/Whats-App-Image-2025-12-16-at-23-30-17.jpg",
            "https://i.ibb.co.com/BKSyXLND/Whats-App-Image-2025-12-16-at-23-57-47.jpg",
            "https://i.ibb.co.com/RGkVz0yd/Whats-App-Image-2025-12-16-at-23-57-47-1.jpg",
            
        ]
    },
    {
        "id": "1", 
        "price": 120, 
        "type": "Standard", 
        "images": [
            "https://i.ibb.co.com/MyC15HzS/Whats-App-Image-2025-12-17-at-00-05-52.jpg",
            "https://i.ibb.co.com/BKSyXLND/Whats-App-Image-2025-12-16-at-23-57-47.jpg",
            "https://i.ibb.co.com/ZRQLzGkp/Whats-App-Image-2025-12-17-at-00-05-53.jpg",
        ]
    },
    {
        "id": "5", 
        "price": 150, 
        "type": "Family", 
        "images": [
            "https://i.ibb.co.com/4R51rZFR/Whats-App-Image-2025-12-17-at-00-14-26-1.jpg",
            "https://i.ibb.co.com/SDFm1NnF/Whats-App-Image-2025-12-17-at-00-14-26.jpg",
            "https://i.ibb.co.com/Mxnn1HZV/Whats-App-Image-2025-12-17-at-00-14-25.jpg",
        ]
    }, 
    {
        "id": "2", 
        "price": 180, 
        "type": "Deluxe", 
        "images": [
            "https://i.ibb.co.com/rGPg6kZ6/Whats-App-Image-2025-12-17-at-00-32-26-2.jpg",
            "https://i.ibb.co.com/vxXs56VL/Whats-App-Image-2025-12-17-at-00-32-26.jpg",
            "https://i.ibb.co.com/JWHVPHMy/Whats-App-Image-2025-12-17-at-00-32-26-1.jpg",
        ]
    },
    {
        "id": "3", 
        "price": 280, 
        "type": "Suite", 
        "images": [
            "https://i.ibb.co.com/B2mJp3Ns/Whats-App-Image-2025-12-17-at-00-39-14.jpg",
            "https://i.ibb.co.com/j9YbPW4Q/Whats-App-Image-2025-12-17-at-00-39-14-2.jpg",
            "https://i.ibb.co.com/rGPg6kZ6/Whats-App-Image-2025-12-17-at-00-32-26-2.jpg",
        ]
    },
    {
        "id": "4", 
        "price": 500, 
        "type": "Presidential", 
        "images": [
            "https://i.ibb.co.com/Xx91RNxB/Whats-App-Image-2025-12-17-at-00-45-11.jpg",
            "https://i.ibb.co.com/VYqf2Z8w/Whats-App-Image-2025-12-17-at-00-45-12.jpg",
            "https://i.ibb.co.com/ch4p06pJ/Whats-App-Image-2025-12-17-at-00-45-12-1.jpg",
        ]
    }
]

def t(key):
    lang = st.session_state.language
    return LANGUAGES.get(key, {}).get(lang, key)

def get_room_translation(room_id, lang):
    room_data = next((r for r in INITIAL_ROOMS if r['id'] == room_id), None)
    if room_data:
        translation = ROOM_TRANSLATIONS.get(room_id, {}).get(lang, {})
        translated_room = room_data.copy()
        translated_room['name'] = translation.get('name', f"Missing Name ({room_id})")
        translated_room['description'] = translation.get('description', f"Missing Description ({room_id})")
        return translated_room
    return None

if 'language' not in st.session_state: st.session_state.language = 'kz'
st.set_page_config(page_title=t('page_title'), page_icon="🏨", layout="wide")

# CSS
st.markdown("""
    <style>
    html, body, [class*="css"] { font-family: sans-serif; }
    h1 { font-size: 32px !important; font-weight: bold !important; }
    h2 { font-size: 26px !important; font-weight: bold !important; }
    h3 { font-size: 22px !important; font-weight: bold !important; }
    p, label, .stMarkdown, .stText, div[data-testid="stMarkdownContainer"] p {
        font-size: 18px !important;
        line-height: 1.5 !important;
    }
    div[data-testid="stCaptionContainer"] { font-size: 16px !important; }
    
    /* Батырмалардың негізгі стилі */
    .stButton > button {
        font-size: 20px !important;
        height: 3em !important;
        border-radius: 8px !important;
        font-weight: bold !important;
        width: 100% !important;
    }

    .stTextInput input, .stNumberInput input, .stDateInput input, .stSelectbox div[data-baseweb="select"] {
        font-size: 18px !important;
        min-height: 50px !important;
    }
    .stRadio label, .stCheckbox label { font-size: 18px !important; }
    div[data-testid="stRadio"] div[role="radiogroup"] > label { font-size: 18px !important; }
    section[data-testid="stSidebar"] { min-width: 300px !important; }
    section[data-testid="stSidebar"] .stButton button { width: 100%; font-size: 18px !important; }
    div[data-testid="stMetricValue"] { font-size: 24px !important; }
    .stAlert { font-size: 18px !important; }
    .task-card {
        padding: 15px; border-radius: 10px; background-color: #f0f2f6; margin-bottom: 10px; border-left: 5px solid #ff4b4b;
    }

    /* --- КАРТОЧКАЛАРДЫ БІРДЕЙ ҚЫЛУ (FLEXBOX) --- */
    
    /* Бағандарды (columns) созу */
    [data-testid="column"] {
        display: flex;
        flex-direction: column;
        height: 100%; 
    }

    /* Ішкі контейнерлерді созу */
    div[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stVerticalBlock"] {
        flex: 1; 
        display: flex;
        flex-direction: column;
    }

    /* Мазмұнды жоғарыға, батырманы төменге итеру */
    div[data-testid="stVerticalBlock"] > div {
        display: flex;
        flex-direction: column;
        justify-content: space-between; 
        flex-grow: 1;
    }
    
    </style>
    """, unsafe_allow_html=True)

if 'authenticated' not in st.session_state: st.session_state.authenticated = False
if 'username' not in st.session_state: st.session_state.username = None
if 'role' not in st.session_state: st.session_state.role = 'guest'
if 'active_tab' not in st.session_state: st.session_state.active_tab = 'browse'
if 'selected_room' not in st.session_state: st.session_state.selected_room = None

# МӘЗІР РЕТІ
with st.sidebar:
    st.header("Language | Тіл | Язык")
    lang_options = {'kz': 'Қазақ (KZ)', 'ru': 'Русский (RU)', 'en': 'English (EN)'}
    selected_lang_label = st.selectbox("", options=list(lang_options.keys()), format_func=lambda x: lang_options[x], key="lang_selector")
    if selected_lang_label != st.session_state.language:
        st.session_state.language = selected_lang_label
        st.rerun()
    st.divider()
    
    st.subheader(t('menu_title'))
    
    # 1. Жоғарғы бөлім Негізгі
    if st.button(t('tab_browse'), type="primary" if st.session_state.active_tab == 'browse' else "secondary"):
        st.session_state.active_tab = 'browse'
        st.rerun()
    
    user_role = st.session_state.role

    if st.session_state.authenticated and user_role == 'guest':
        if st.button(t('tab_bookings'), type="primary" if st.session_state.active_tab == 'bookings' else "secondary"):
            st.session_state.active_tab = 'bookings'
            st.rerun()

    if st.session_state.authenticated and user_role in ['admin', 'Receptionist', 'Manager']:
        _b_list = load_all_bookings_from_db()
        _active_count = len([b for b in _b_list if b['status'] == 'confirmed'])
        _btn_label = f"{t('tab_admin_bookings')} ({_active_count})"
        if st.button(_btn_label, type="primary" if st.session_state.active_tab == 'bookings' else "secondary"):
            st.session_state.active_tab = 'bookings'
            st.rerun()

    if st.button(t('tab_reviews'), type="primary" if st.session_state.active_tab == 'reviews' else "secondary"):
        st.session_state.active_tab = 'reviews'
        st.rerun()

    if st.button(t('tab_about'), type="primary" if st.session_state.active_tab == 'about' else "secondary"):
        st.session_state.active_tab = 'about'
        st.rerun()

    st.divider()

    # 3. Төменгі бөлім Қызметкерлер панельдері
    if st.session_state.authenticated and user_role in ['admin', 'Maid']:
        if st.button(t('tab_maid'), type="primary" if st.session_state.active_tab == 'maid' else "secondary"):
            st.session_state.active_tab = 'maid'
            st.rerun()

    if st.session_state.authenticated and user_role in ['admin', 'Security']:
        if st.button(t('tab_security'), type="primary" if st.session_state.active_tab == 'security' else "secondary"):
            st.session_state.active_tab = 'security'
            st.rerun()

    if st.session_state.authenticated and user_role in ['admin', 'Chef']:
        if st.button(t('tab_chef'), type="primary" if st.session_state.active_tab == 'chef' else "secondary"):
            st.session_state.active_tab = 'chef'
            st.rerun()

    
    if st.session_state.authenticated and user_role in ['admin', 'Manager']:
        st.divider()
        
        # аналитика
        if st.button("📊 Аналитика & Backup", type="primary" if st.session_state.active_tab == 'analytics' else "secondary"):
            st.session_state.active_tab = 'analytics'
            st.rerun()
        

        if st.button(t('tab_tasks'), type="primary" if st.session_state.active_tab == 'tasks' else "secondary"):
            st.session_state.active_tab = 'tasks'
            st.rerun()
        if st.button(t('tab_staff'), type="primary" if st.session_state.active_tab == 'staff' else "secondary"):
            st.session_state.active_tab = 'staff'
            st.rerun()

    st.divider()

    if st.session_state.authenticated:
        st.success(f"{t('welcome')}, {st.session_state.username}!")
        st.caption(f"{t('role_label')}: **{user_role}**")
        if st.button(t('logout')):
            st.session_state.authenticated = False
            st.session_state.username = None
            st.session_state.role = 'guest'
            st.rerun()
    else:
        st.header(t('auth_header'))
        auth_options = [t('login'), t('register')]
        auth_mode = st.radio(t('cancel'), auth_options, key="auth_mode_radio")
        if auth_mode == t('login'):
            login_user = st.text_input(t('login_input'))
            login_pass = st.text_input(t('password_input'), type="password")
            if st.button(t('login'), key="login_btn"):
                user_data = get_user_data(login_user)
                if user_data and user_data['password'] == login_pass:
                    st.session_state.authenticated = True
                    st.session_state.username = login_user
                    st.session_state.role = user_data['role']
                    st.session_state.active_tab = 'browse'
                    st.rerun()
                else:
                    st.error(t('login_error'))
        
        # тіркелу
        
        elif auth_mode == t('register'):
            new_user = st.text_input(t('new_user'))
            new_pass = st.text_input(t('new_pass'), type="password")
            new_pass_repeat = st.text_input(t('new_pass_repeat'), type="password")
            
            if st.button(t('register'), key="register_btn"):
                if new_user and new_pass and new_pass_repeat:
                    if new_pass != new_pass_repeat:
                        st.error(t('pass_not_match'))
                    else:
                        if add_user_to_db(new_user, new_pass, 'guest'):
                            st.session_state.authenticated = True
                            st.session_state.username = new_user
                            st.session_state.role = 'guest'
                            st.session_state.active_tab = 'browse'
                            st.rerun()
                        else:
                            st.error(t('user_exists'))
                else:
                    st.warning(t('fill_all'))

st.title(f"🏨 {t('page_title')}")
st.caption(t(''))
st.divider()

# 1 Админ панел
if st.session_state.active_tab == 'tasks':
    if st.session_state.role not in ['admin', 'Manager']:
        st.error("Access Denied / Қолжетімділік жоқ")
    else:
        st.header(t('tab_tasks'))
        st.info("Мұнда қызметкерлерге тапсырма бере аласыз.")

        with st.container(border=True):
            st.subheader(t('task_new'))
            with st.form("add_task_form"):
                role_options = list(ROLES_TRANSLATION.keys())
                selected_role_key = st.selectbox(
                    t('task_for'), 
                    role_options, 
                    format_func=lambda x: ROLES_TRANSLATION[x][st.session_state.language]
                )
                
                task_desc = st.text_area(t('task_text'), placeholder="Мысалы: 105-бөлмеге палау дайындау...")
                
                if st.form_submit_button(t('task_send'), type="primary"):
                    if task_desc:
                        add_task_to_db(selected_role_key, task_desc, st.session_state.username)
                        st.success("Тапсырма жіберілді! / Задача отправлена!")
                    else:
                        st.warning("Мәтінді жазыңыз.")

# 2. Повар
elif st.session_state.active_tab == 'chef':
    st.header(t('tab_chef'))
    
    # 2.1 Тапсырма
    st.subheader(f"🔔 {t('task_list')}")
    my_tasks = get_tasks_for_role('Chef')
    
    if not my_tasks:
        st.info(t('no_tasks'))
    else:
        for task in my_tasks:
            st.markdown(f"""
            <div class="task-card">
                <h4>👨‍🍳 {t('task_prefix')}: {task['description']}</h4>
                <p style="color:gray; font-size:0.8em">Admin: {task['created_by']} | {str(task['created_at'])[:16]}</p>
            </div>
            """, unsafe_allow_html=True)
            if st.button(t('task_done'), key=f"t_done_{task['id']}"):
                complete_task_in_db(task['id'])
                st.rerun()
    
    st.divider()
    
    # 2. Статистика
    guests = load_active_guests_today()
    total = sum([g['guests'] for g in guests])
    c1, c2 = st.columns(2)
    c1.metric("Guests (Breakfast)", total)
    c2.metric("Rooms", len(guests))
    st.write("Детали по комнатам:")
    for g in guests:
        st.write(f"- **{g['roomName']}**: {g['guests']} чел.")

# 3. Тазалааушы
elif st.session_state.active_tab == 'maid':
    st.header(t('tab_maid'))
    
    my_tasks = get_tasks_for_role('Maid')
    clean_list = load_rooms_to_clean()

    if not my_tasks and not clean_list:
        st.success(t('all_clean'))
    
    else:
        # 3 ТАПСЫРМАЛАР 
        if my_tasks:
            st.subheader(f"🔔 {t('task_list')}")
            for task in my_tasks:
                st.markdown(f"""
                <div class="task-card">
                    <h4>🧹 {t('task_prefix')}: {task['description']}</h4>
                    <p style="color:gray; font-size:0.8em">From: {task['created_by']}</p>
                </div>
                """, unsafe_allow_html=True)
                if st.button(t('task_done'), key=f"t_done_m_{task['id']}"):
                    complete_task_in_db(task['id'])
                    st.rerun()
            st.divider()

        # 3 ТАЗАЛАУ
        if clean_list:
            for r in clean_list:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([1, 2, 1])
                    c1.subheader(f"{r['roomName']}")
                    c2.write(f"Guest: {r['guestName']}")
                    if r['checkOut'] == str(datetime.date.today()):
                        c3.error("ВЫЕЗД")
                    else:
                        c3.warning("УБОРКА")

# 4. Күзет
elif st.session_state.active_tab == 'security':
    st.header(t('tab_security'))
    
    # 4 тапсырма
    st.subheader(f"🔔 {t('task_list')}")
    my_tasks = get_tasks_for_role('Security')
    if my_tasks:
        for task in my_tasks:
            st.warning(f"🛡️ {t('task_prefix')}: {task['description']}")
            if st.button(t('task_done'), key=f"t_done_s_{task['id']}"):
                complete_task_in_db(task['id'])
                st.rerun()
    
    st.divider()
    guests = load_active_guests_today()
    if not guests: st.info(t('empty_list')) 
    for g in guests:
        st.success(f"✅ {g['roomName']} - {g['guestName']} ({g['checkIn']} - {g['checkOut']})")

# 5.Басты бет + іздеу + бронь
elif st.session_state.active_tab == 'browse':
    
    with st.container(border=True):
        c1, c2, c3 = st.columns([2, 1, 2])
        search_term = c1.text_input(t('search_label'), placeholder=t('search_placeholder'))
        room_types = [t('all'), "Standard", "Deluxe", "Suite", "Presidential", "Family", "Studio"]
        selected_type = c2.selectbox(t('room_type_label'), room_types)
        max_price = c3.slider(t('max_price'), 0, 1000, 600, format="$%d")

    current_language_rooms = [get_room_translation(r['id'], st.session_state.language) for r in INITIAL_ROOMS]
    filtered_rooms = []
    for room in current_language_rooms:
        original_room = next(r for r in INITIAL_ROOMS if r['id'] == room['id'])
        matches_search = search_term.lower() in room['name'].lower() or search_term.lower() in room['description'].lower()
        matches_type = selected_type == t('all') or original_room['type'] == selected_type
        matches_price = original_room['price'] <= max_price
        if matches_search and matches_type and matches_price:
            filtered_rooms.append(room)

    st.write(f"**{len(filtered_rooms)} {t('rooms_shown_prefix')}**")

    # бронь жасау формасы
    if st.session_state.selected_room:
        if st.session_state.authenticated:
            selected_room_id = st.session_state.selected_room['id']
            r = get_room_translation(selected_room_id, st.session_state.language)
            r['price'] = st.session_state.selected_room['price'] 
            
            # слайдтар
            st.markdown(f"### 📸 {r['name']} - Галерея")
            room_images = st.session_state.selected_room['images']
            tabs = st.tabs([f"Фото {i+1}" for i in range(len(room_images))])
            for i, tab in enumerate(tabs):
                with tab:
                    st.image(room_images[i], use_container_width=True)

            with st.expander(t('form_header'), expanded=True):
                st.info(f"{t('selected_room')}: **{r['name']}** (${r['price']}{t('per_night')})")
                with st.form("booking_form"):
                    fc1, fc2 = st.columns(2)
                    g_name = fc1.text_input(t('guest_name'))
                    g_email = fc2.text_input(t('guest_email'))
                    g_phone = fc1.text_input(t('guest_phone'))
                    g_count = fc2.number_input(t('guest_count'), min_value=1, max_value=5, value=1)
                    dc1, dc2 = st.columns(2)
                    
                    # Бүгінгі күн
                    today = datetime.date.today()
                    tomorrow = today + datetime.timedelta(days=1)
                    
                    #Өткен күндерді таңдауға болмайды
                    d_in = dc1.date_input(t('check_in'), value=today, min_value=today)
                    
                    # Шығу күні кіру күнінен ерте болмауы керек
                    d_out = dc2.date_input(t('check_out'), value=tomorrow, min_value=tomorrow)
                    
                    submitted = st.form_submit_button(t('confirm_booking'), type="primary")
                    
                    if submitted:
                        if d_out <= d_in: 
                            st.error(t('checkout_error'))
                        elif not g_name: 
                            st.error(t('name_required'))
                        elif not g_email:
                            st.error(t('email_required'))
                        elif not g_phone:
                            st.error(t('phone_required'))
                        elif not check_availability(selected_room_id, d_in, d_out):
                            st.error("Room Busy / Бөлме бос емес!")
                        else: 
                            delta = d_out - d_in
                            nights = delta.days if delta.days > 0 else 1
                            total_price = nights * r['price']
                            new_booking = {
                                "id": str(uuid.uuid4()), "roomId": selected_room_id, "roomName": r['name'], 
                                "guestName": g_name, "guestEmail": g_email, "guestPhone": g_phone,
                                "checkIn": d_in, "checkOut": d_out, "guests": g_count,
                                "totalPrice": total_price, "status": 'confirmed', "createdAt": datetime.datetime.now(),
                                "bookedByUsername": st.session_state.username
                            }
                            save_booking_to_db(new_booking)
                            st.session_state.new_receipt = new_booking 
                            st.session_state.selected_room = None 
                            st.session_state.active_tab = 'bookings' 
                            st.success(t('booking_success'))
                            st.rerun()
                            
                if st.button(t('cancel'), key="cancel_booking_btn"):
                    st.session_state.selected_room = None
                    st.rerun()
        else:
            st.warning(t('not_logged_in_info'))
            if st.button(t('cancel'), key="cancel_select"):
                st.session_state.selected_room = None
                st.rerun()
            
    st.divider()

    cols = st.columns(3)
    for idx, room in enumerate(filtered_rooms):
        col = cols[idx % 3] 
        with col:
            with st.container(border=True):
                
                first_image = room['images'][0]
                
                st.markdown(f"""
                <div style="height: 250px; overflow: hidden; border-radius: 8px; margin-bottom: 10px;">
                    <img src="{first_image}" style="width: 100%; height: 100%; object-fit: cover;">
                </div>
                """, unsafe_allow_html=True)
                
                st.subheader(room['name'])
                st.caption(room['type']) 
                st.write(room['description'])
                st.markdown(f"### ${room['price']} <span style='font-size:0.8em; color:gray'>{t('per_night')}</span>", unsafe_allow_html=True)
                if st.button(t('book_btn'), key=f"btn_{room['id']}"):
                    st.session_state.selected_room = next(r_orig for r_orig in INITIAL_ROOMS if r_orig['id'] == room['id'])
                    st.rerun()
                    
    if len(filtered_rooms) == 0: st.warning(t('not_found'))

# 6. Менің броньдарым + Чек

elif st.session_state.active_tab == 'bookings' and st.session_state.authenticated:
    
    if 'new_receipt' in st.session_state and st.session_state.new_receipt:
        receipt_data = st.session_state.new_receipt
        receipt_text = generate_receipt_text(receipt_data)
        
        with st.container(border=True):
            st.success("✅ Брондау сәтті өтті! / Бронирование успешно! / Booking confirmed!")
            col_rc1, col_rc2 = st.columns([3, 1])
            with col_rc1:
                st.code(receipt_text, language="text")
            with col_rc2:
                st.write("")
                st.write("") 
                
                st.download_button(
                    label="📥 Скачать чек (.txt)",
                    data=receipt_text,
                    file_name=f"receipt_{receipt_data['id']}.txt",
                    mime="text/plain",
                    type="primary"
                )
                
                if st.button("OK, жабу"):
                    del st.session_state.new_receipt
                    st.rerun()
        st.divider()

    st.subheader(t('bookings_subheader'))
    st.caption(t('bookings_caption'))
    
    if st.session_state.role in ['admin', 'Receptionist', 'Manager']:
        bookings_list = load_all_bookings_from_db()
        st.warning(t('admin_warning'))
    else:
        bookings_list = load_bookings_from_db(st.session_state.username) 

    if not bookings_list: st.info(t('no_bookings'))

    for booking in bookings_list:
        with st.container(border=True):
            bc1, bc2, bc3 = st.columns([3, 2, 1.8]) 
            with bc1:
                st.markdown(f"### {booking['roomName']}")
                st.text(f"{t('guest_label')}: {booking['guestName']}")
                created_at_disp = str(booking['createdAt'])[:10]
                st.caption(f"{t('booked_at')}: {created_at_disp}")
            with bc2:
                st.write(f"📥 {booking['checkIn']}")
                st.write(f"📤 {booking['checkOut']}")
                if booking['status'] == 'confirmed':
                    st_txt = f"<span style='color:green; font-weight:bold'>{t('status_confirmed')}</span>"
                elif booking['status'] == 'completed':
                    st_txt = "<span style='color:blue; font-weight:bold'>Completed</span>"
                else:
                    st_txt = f"<span style='color:red; font-weight:bold'>{t('status_cancelled')}</span>"
                st.markdown(f"{t('status_label')}: {st_txt}", unsafe_allow_html=True)
            
            with bc3:
                if booking['status'] == 'confirmed':
                    st.write("")
                    
                    check_out_date = datetime.datetime.strptime(booking['checkOut'], "%Y-%m-%d").date()
                    today = datetime.date.today()
                    
                    if today >= check_out_date:
                        st.error(t('time_up'))
                        if st.session_state.role in ['admin', 'Receptionist', 'Manager']:
                            if st.button("✅ Check-out & Clean", key=f"co_{booking['id']}"):
                                update_booking_status_in_db(booking['id'], 'completed')
                                # Авто-тапсырма тазалаушы
                                add_task_to_db('Maid', f"Тазалау керек: {booking['roomName']} (Қонақ шықты)", 'System (Auto)')
                                st.success(t('checkout_done')) 
                                st.rerun()
                    
                    c_btn1, c_btn2 = st.columns(2)
                    with c_btn1:
                        if st.button("🧾", key=f"rcpt_{booking['id']}"):
                            st.session_state.new_receipt = booking
                            st.rerun()

                    with c_btn2:
                        check_in_obj = datetime.datetime.strptime(booking['checkIn'], "%Y-%m-%d").date()
                        days_until_checkin = (check_in_obj - datetime.date.today()).days
                        
                        if days_until_checkin >= 1 or st.session_state.role in ['admin', 'Receptionist', 'Manager']:
                            if st.button("❌", key=f"cancel_{booking['id']}"):
                                update_booking_status_in_db(booking['id'], 'cancelled')
                                st.rerun()

# 7. Админ панел (қызметкер)
elif st.session_state.active_tab == 'staff':
    if not st.session_state.authenticated or st.session_state.role not in ['admin', 'Manager']:
        st.error(t('access_denied'))
    else:
        st.header(t('staff_header'))

        with st.expander(f"➕ {t('add_staff')}", expanded=False):
            with st.form("add_employee_form"):
                c1, c2 = st.columns(2)
                e_name = c1.text_input(t('emp_name'))
                role_keys = list(ROLES_TRANSLATION.keys())
                e_pos = c2.selectbox(t('emp_position'), role_keys, format_func=lambda x: ROLES_TRANSLATION[x][st.session_state.language])
                
                c3, c4 = st.columns(2)
                e_phone = c3.text_input(t('emp_phone'))
                e_salary = c4.number_input(t('emp_salary'), min_value=0, step=50)
                e_schedule = st.text_input(t('emp_schedule'), placeholder="Example: 09:00 - 18:00, 2/2")
                
                st.markdown("---")
                st.markdown(f"**{t('create_login_header')}**")
                c5, c6 = st.columns(2)
                staff_login = c5.text_input(t('username_staff'), placeholder="user_security")
                staff_pass = c6.text_input(t('password_staff'), type="password")
                
                if st.form_submit_button(t('emp_add_btn'), type="primary"):
                    if e_name and e_pos and staff_login and staff_pass:
                        add_employee_to_db(e_name, e_pos, e_phone, e_salary, e_schedule)
                        if add_user_to_db(staff_login, staff_pass, role=e_pos):
                             st.success(f"Сотрудник {e_name} добавлен! Логин: {staff_login}")
                             st.rerun()
                        else:
                             st.error(t('user_exists'))
                    else:
                        st.warning(t('fill_all'))

        st.divider()
        st.subheader("🔥 Удаление пользователя (Login)")
        
        with st.container(border=True):
            du_col1, du_col2 = st.columns([3, 1])
            u_to_del = du_col1.text_input("Введите логин для удаления / Логин енгізіңіз", key="del_u_input")
            if du_col2.button("🗑️ Өшіру", key="btn_del_user"):
                if u_to_del:
                    if delete_user_by_name(u_to_del):
                        st.success(f"User {u_to_del} deleted!")
                    else:
                        st.error("User not found or Admin.")

        st.divider()
        st.subheader(t('emp_list'))

        employees = get_all_employees()
        if not employees:
            st.info(t('no_employees')) 
        
        for emp in employees:
            with st.container(border=True):
                c1, c2, c3, c4, c5, c6 = st.columns([0.5, 2, 1.5, 1.5, 1, 1])
                c1.write(f"#{emp['id']}")
                c2.write(f"**{emp['full_name']}**")
                display_pos = ROLES_TRANSLATION.get(emp['position'], {}).get(st.session_state.language, emp['position'])
                c3.write(f"_{display_pos}_")
                c4.write(emp['phone'])
                c5.write(f"${emp['salary']}")
                if c6.button("🗑️", key=f"del_emp_{emp['id']}"):
                    delete_employee_from_db(emp['id'])
                    st.rerun()

# 8. Отзывтар
elif st.session_state.active_tab == 'reviews':
    st.header(t('reviews_header'))

    if st.session_state.authenticated:
        with st.expander(t('leave_review'), expanded=True):
            with st.form("review_form"):
                rating_val = st.slider(t('rating_label'), 1, 5, 5)
                comment_val = st.text_area(t('comment_label'))
                submitted_review = st.form_submit_button(t('submit_review'), type="primary")

                if submitted_review:
                    if comment_val:
                        if add_review_to_db(st.session_state.username, rating_val, comment_val):
                            st.success(t('review_success'))
                            st.rerun()
                        else:
                            st.warning(t('fill_all'))
    else:
        st.info(t('login_to_review'))

    st.divider()

    all_reviews = get_all_reviews_from_db()
    if not all_reviews:
        st.write(t('no_reviews'))
    
    for r in all_reviews:
        with st.container(border=True):
            c1, c2, c3 = st.columns([1, 3, 1])
            with c1:
                st.markdown(f"#### {r['username']}")
                st.caption(str(r['created_at'])[:16])
                st.markdown(f"### {'⭐' * r['rating']}")
            with c2:
                st.write(r['comment'])
            
            with c3:
                if st.session_state.authenticated:
                    if st.session_state.username == r['username'] or st.session_state.role == 'admin':
                        if st.button(f"🗑️ {t('delete_review')}", key=f"del_rev_{r['id']}"):
                            if delete_review_from_db(r['id'], st.session_state.username, st.session_state.role):
                                st.rerun()

# 9. БІЗ ТУРАЛЫ 

elif st.session_state.active_tab == 'about':
    st.header(t('about_header'))
    col_about_img, col_about_text = st.columns([1, 1])
    with col_about_img:
        st.image("https://cdn-res.keymedia.com/cms/images/us/023/0270_637846713068533138.png", use_container_width=True)
    with col_about_text:
        st.write(t('about_text'))
        st.divider()
        st.subheader(t('contact_title'))
        st.info(f"📍 {t('address')}")
        st.success(f"📞 {t('phone')}")
  
    map_data = pd.DataFrame({
        'lat': [51.0906630955429],  
        'lon': [71.4105389364483]   
    })
    
    # Картаны көрсету
    st.map(map_data, zoom=1)
    
# 10 Аналитика Бэкап
elif st.session_state.active_tab == 'analytics':
    if not st.session_state.authenticated or st.session_state.role not in ['admin', 'Manager']:
        st.error("Access Denied / Қолжетімділік жоқ")
    else:
        st.header("📊 Аналитика және Басқару")
        
        with st.expander("💾 Дерекқордың резервтік көшірмесін жасау (Backup)", expanded=True):
            st.info("Бұл батырма барлық кестелерді (Users, Bookings, т.б.) оқып, бір файлға жинақтайды.")
            
            if st.button("🚀 Бэкап жасау (Universal)"):
                try:
                    conn = get_db_connection()
                    if conn:
                        
                        tables_query = "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public';"
                        tables = pd.read_sql(tables_query, conn)
                        
                        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        backup_filename = f"backup_full_{timestamp}.xlsx"
                        
                        with pd.ExcelWriter(backup_filename, engine='openpyxl') as writer:
                            for index, row in tables.iterrows():
                                table_name = row['tablename']
                                
                                df_table = pd.read_sql(f"SELECT * FROM {table_name}", conn)
                                
                                df_table.to_excel(writer, sheet_name=table_name, index=False)
                        
                        conn.close()
                        
                        st.success(f"✅ Бэкап сәтті жасалды! Барлық кестелер Excel файлына сақталды.")
                        
                        # Жүктеу кнопка
                        with open(backup_filename, "rb") as file:
                            st.download_button(
                                label="📥 Бэкапты жүктеу (.xlsx)",
                                data=file,
                                file_name=backup_filename,
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )
                    else:
                        st.error("Базаға қосылу мүмкін емес.")
                except Exception as e:
                    st.error(f"Қате шықты: {e}")
                    
                    st.warning("Егер қате 'openpyxl' десе, терминалға 'pip install openpyxl' деп жазыңыз.")

        st.divider()

        # Sql мен Аналитика
        st.subheader("📈 Қаржылық есептер")
        
        conn = get_db_connection()
        if conn:
            
            query_revenue = """
                SELECT room_name, COUNT(*) as bookings_count, SUM(total_price) as total_revenue
                FROM bookings
                WHERE status = 'confirmed' OR status = 'completed'
                GROUP BY room_name
                ORDER BY total_revenue DESC;
            """
            df_revenue = pd.read_sql(query_revenue, conn)
            
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Бөлмелер бойынша табыс (GROUP BY):**")
                st.dataframe(df_revenue)
            with c2:
                st.markdown("**Табыс диаграммасы:**")
                if not df_revenue.empty:
                    st.bar_chart(data=df_revenue, x='room_name', y='total_revenue')
            
            st.divider()

            query_users = """
                SELECT u.username, u.role, COUNT(b.id) as total_bookings
                FROM users u
                JOIN bookings b ON u.username = b.booked_by_username
                GROUP BY u.username, u.role
                ORDER BY total_bookings DESC
                LIMIT 10;
            """
            df_users = pd.read_sql(query_users, conn)
            
            st.markdown("**Ең белсенді пайдаланушылар (SQL JOIN):**")
            st.table(df_users)
            
            conn.close()
        else:
            st.error("Дерекқорға қосылу мүмкін емес.")