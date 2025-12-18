import streamlit as st
import datetime
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor
import os 

# !!! ВАЖНО: Добавьте эту строку, чтобы подключить файл переводов !!!
from translations import LANGUAGES, ROLES_TRANSLATION, ROOM_TRANSLATIONS 

DB_CONFIG = {
    # ... (дальше ваш код базы данных, функции init_db и т.д. остаются без изменений)
    # translations.py

# --- ОСНОВНЫЕ ПЕРЕВОДЫ ---
LANGUAGES = {
    'page_title': {'kz': 'Гранд Қонақ үй', 'ru': 'Отель Гранд', 'en': 'Grand Hotel'},
    'page_subtitle': {'kz': 'Люкс баспана және брондау', 'ru': 'Роскошное проживание и бронирование', 'en': 'Luxury Stay and Booking'},
    'menu_title': {'kz': 'Мәзір', 'ru': 'Меню', 'en': 'Menu'},
    'tab_browse': {'kz': '🏠 Бөлмелер', 'ru': '🏠 Номера', 'en': '🏠 Rooms'},
    'tab_bookings': {'kz': '📅 Менің брондауларым', 'ru': '📅 Мои бронирования', 'en': '📅 My Bookings'},
    'tab_admin_bookings': {'kz': '📅 Барлық брондаулар', 'ru': '📅 Бронированные комнаты', 'en': '📅 All Bookings'}, 
    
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
    'about_text': {'kz': 'Grand Hotel - қаланың қақ ортасында орналасқан...', 'ru': 'Grand Hotel — это сочетание комфорта...', 'en': 'Grand Hotel is a combination...'},
    'contact_title': {'kz': 'Байланыс', 'ru': 'Контакты', 'en': 'Contacts'},
    'address': {'kz': 'Мекен-жайы: Абай даңғылы 10, Астана', 'ru': 'Адрес: пр. Абая 10, Астана', 'en': 'Address: 10 Abay Ave, Astana'},
    'phone': {'kz': 'Телефон: +7 (777) 123-45-67', 'ru': 'Телефон: +7 (777) 123-45-67', 'en': 'Phone: +7 (777) 123-45-67'},

    # --- ПЕРЕВОДЫ ДЛЯ ПЕРСОНАЛА ---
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

    'logout': {'kz': 'Шығу', 'ru': 'Выход', 'en': 'Logout'},
    'auth_header': {'kz': 'Авторизация', 'ru': 'Авторизация', 'en': 'Authorization'},
    'login': {'kz': 'Кіру', 'ru': 'Вход', 'en': 'Login'},
    'register': {'kz': 'Тіркелу', 'ru': 'Регистрация', 'en': 'Register'},
    'login_input': {'kz': 'Логин', 'ru': 'Логин', 'en': 'Login'},
    'password_input': {'kz': 'Құпия сөз', 'ru': 'Пароль', 'en': 'Password'},
    'new_user': {'kz': 'Жаңа Логин', 'ru': 'Новый Логин', 'en': 'New Login'},
    'new_pass': {'kz': 'Жаңа Құпия сөз', 'ru': 'Новый Пароль', 'en': 'New Password'},
    'welcome': {'kz': 'Қош келдіңіз', 'ru': 'Добро пожаловать', 'en': 'Welcome'},
    'login_error': {'kz': 'Логин немесе құпия сөз қате!', 'ru': 'Неверный логин или пароль!', 'en': 'Invalid login or password!'},
    'user_exists': {'kz': 'Бұл логин бос емес!', 'ru': 'Этот логин занят!', 'en': 'This username is taken!'},
    'reg_success': {'kz': 'Тіркелу сәтті! Енді кіріңіз.', 'ru': 'Регистрация успешна! Теперь войдите.', 'en': 'Registration successful! Now log in.'},
    'fill_all': {'kz': 'Барлық өрістерді толтырыңыз.', 'ru': 'Заполните все поля.', 'en': 'Please fill in all fields.', 'en': 'Please fill in all fields.'},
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
    'admin_warning': {'kz': "⚠️ **Әкімші режимі:** Сіз жүйедегі **БАРЛЫҚ** брондауларды көресіз.", 'ru': "⚠️ **Режим Администратора:** Вы видите **ВСЕ** бронирования в системе.", 'en': "⚠️ **Administrator Mode:** You are viewing **ALL** bookings in the system."}
}

# --- АУДАРМАЛАР ЛАУАЗЫМДАР ҮШІН (ЖАҢА) ---
ROLES_TRANSLATION = {
    "Manager": {'kz': 'Менеджер', 'ru': 'Менеджер', 'en': 'Manager'},
    "Receptionist": {'kz': 'Қабылдаушы (Ресепшн)', 'ru': 'Администратор (Ресепшн)', 'en': 'Receptionist'},
    "Maid": {'kz': 'Бөлме тазалаушы', 'ru': 'Горничная', 'en': 'Maid'},
    "Security": {'kz': 'Күзетші', 'ru': 'Охрана', 'en': 'Security'},
    "Chef": {'kz': 'Аспаз', 'ru': 'Повар', 'en': 'Chef'},
    "Other": {'kz': 'Басқа', 'ru': 'Другое', 'en': 'Other'}
}

# --- АУДАРМАЛАР БӨЛМЕЛЕР ҮШІН ---
ROOM_TRANSLATIONS = {
    "1": { 
        'kz': {'name': "Стандартты бөлме", 'description': "Қаланың көрінісі бар заманауи жайлылықтары бар жайлы бөлме."},
        'ru': {'name': "Стандартный номер", 'description': "Уютный номер с современными удобствами и видом на город."},
        'en': {'name': "Standard Room", 'description': "A comfortable room with modern amenities and a city view."}
    },
    "2": { 
        'kz': {'name': "Люкс бөлме", 'description': "Сәнді жиһазбен және керемет көріністермен кең бөлме."},
        'ru': {'name': "Номер Люкс", 'description': "Просторный номер с роскошной мебелью и прекрасным видом."},
        'en': {'name': "Deluxe Room", 'description': "A spacious room with luxurious furniture and excellent views."}
    },
    "3": { 
        'kz': {'name': "Басшы люкс", 'description': "Бөлек қонақ бөлмесі және сапалы жайлылықтары бар люкс бөлме."},
        'ru': {'name': "Представительский Люкс", 'description': "Люксовый номер с отдельной гостиной и высококачественными удобствами."},
        'en': {'name': "Executive Suite", 'description': "A luxury suite with a separate living room and high-quality amenities."}
    },
    "4": { 
        'kz': {'name': "Президенттік люкс", 'description': "Бірнеше жатын бөлмелері, асхана аймағы бар үздік люкс."},
        'ru': {'name': "Президентский Люкс", 'description': "Премиальный люкс с несколькими спальнями и обеденной зоной."},
        'en': {'name': "Presidential Suite", 'description': "A top-tier suite with multiple bedrooms and a dining area."}
    },
    "5": {
        'kz': {'name': "Отбасылық бөлме", 'description': "Үлкен отбасыларға арналған қосымша кереуеттері бар кең бөлме."},
        'ru': {'name': "Семейный номер", 'description': "Просторный номер с дополнительными кроватями, идеально подходит для большой семьи."},
        'en': {'name': "Family Room", 'description': "A spacious room with extra beds, perfect for a large family."}
    },
    "6": {
        'kz': {'name': "Студия", 'description': "Ас үй бұрышы және жұмыс аймағы бар ыңғайлы бір бөлмелі нұсқа."},
        'ru': {'name': "Студия", 'description': "Уютный однокомнатный вариант с мини-кухней и рабочей зоной."},
        'en': {'name': "Studio", 'description': "A cozy single-room option with a kitchenette and a workspace."}
    }
}