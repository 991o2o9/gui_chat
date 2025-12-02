import sys
import time

import requests
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

SERVER_URL = "http://127.0.0.1:5000"


class ChatClient(QWidget):
    def __init__(self):
        super().__init__()
        self.user_id = None
        self.selected_contact_id = None
        self.last_message_check = 0
        self.users_map = {}  # Для хранения сопоставления имя -> user_id
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Mini Chat")
        self.setGeometry(100, 100, 500, 600)
        layout = QVBoxLayout()

        # ===== ЛОГИН =====
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Введите имя")
        layout.addWidget(QLabel("Имя:"))
        layout.addWidget(self.name_input)

        self.login_btn = QPushButton("Войти")
        self.login_btn.clicked.connect(self.login)
        layout.addWidget(self.login_btn)

        self.user_status_label = QLabel("Статус: не авторизован")
        layout.addWidget(self.user_status_label)

        # ===== ОНЛАЙН ПОЛЬЗОВАТЕЛИ =====
        layout.addWidget(QLabel("Онлайн пользователи:"))
        self.online_users_list = QListWidget()
        self.online_users_list.itemClicked.connect(self.select_user)
        layout.addWidget(self.online_users_list)

        # ===== ДИАЛОГИ =====
        layout.addWidget(QLabel("Ваши диалоги:"))
        self.dialogs_list = QListWidget()
        self.dialogs_list.itemClicked.connect(self.select_dialog)
        layout.addWidget(self.dialogs_list)

        # ===== ЧАТ =====
        layout.addWidget(QLabel("Чат:"))
        self.chat_window = QListWidget()
        layout.addWidget(self.chat_window)

        # ===== ОТПРАВКА СООБЩЕНИЯ =====
        h_layout = QHBoxLayout()
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Введите сообщение...")
        self.send_btn = QPushButton("Отправить")
        self.send_btn.clicked.connect(self.send_message)
        self.send_btn.setEnabled(False)
        h_layout.addWidget(self.message_input)
        h_layout.addWidget(self.send_btn)
        layout.addLayout(h_layout)

        self.setLayout(layout)

        # Таймер для автопроверки новых сообщений
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_new_messages)
        self.timer.start(2000)  # Проверяем каждые 2 секунды

    def login(self):
        """Авторизация на сервере"""
        name = self.name_input.text().strip()
        if not name:
            self.add_chat_message("❌ Введите имя!")
            return

        try:
            response = requests.post(
                f"{SERVER_URL}/login", json={"name": name}, timeout=5
            )
            data = response.json()
            if data.get("success"):
                self.user_id = data["user"]["id"]
                self.user_status_label.setText(
                    f"Статус: {data['user']['name']} ({self.user_id[:20]}...)"
                )
                self.login_btn.setEnabled(False)
                self.name_input.setEnabled(False)
                self.add_chat_message("✅ Вы вошли в систему!")
                self.refresh_dialogs()
                self.refresh_online_users()
            else:
                self.add_chat_message(f"❌ Ошибка: {data.get('message')}")
        except Exception as e:
            self.add_chat_message(f"❌ Ошибка соединения: {e}")

    def refresh_online_users(self):
        """Получить список онлайн пользователей"""
        if not self.user_id:
            return

        try:
            response = requests.get(f"{SERVER_URL}/online_users", timeout=5)
            data = response.json()
            if data.get("success") is not False:
                users = data.get("users", [])
                self.online_users_list.clear()
                self.users_map.clear()

                for user in users:
                    user_id = user.get("id")
                    name = user.get("name")
                    # Не показываем себя в списке
                    if user_id != self.user_id:
                        item = QListWidgetItem(f"{name}")
                        self.online_users_list.addItem(item)
                        self.users_map[name] = user_id
        except Exception:
            pass

    def select_user(self, item):
        """Выбрать пользователя для отправки сообщения"""
        user_name = item.text()
        self.selected_contact_id = self.users_map.get(user_name)
        if not self.selected_contact_id:
            self.add_chat_message("❌ Ошибка выбора контакта")
            return
        self.add_chat_message(f"✉️ Вы начали чат с {user_name}")
        self.chat_window.clear()
        self.send_btn.setEnabled(True)
        self.load_messages()

    def refresh_dialogs(self):
        """Получить список всех диалогов"""
        if not self.user_id:
            return

        try:
            response = requests.post(
                f"{SERVER_URL}/get_all_dialogs",
                json={"user_id": self.user_id},
                timeout=5,
            )
            data = response.json()
            if data.get("success"):
                dialogs = data.get("dialogs", [])
                self.dialogs_list.clear()

                for dialog in dialogs:
                    contact_id = dialog.get("contact_id")
                    last_msg = dialog.get("last_message", "(нет сообщений)")
                    item = QListWidgetItem(contact_id)
                    short_id = contact_id[:20]
                    short_msg = last_msg[:30]
                    item.setText(f"{short_id}...\n💬 {short_msg}...")
                    self.dialogs_list.addItem(item)
        except Exception:
            pass  # Тихо ловим ошибки при обновлении

    def select_dialog(self, item):
        """Выбрать диалог"""
        text = item.text()
        self.selected_contact_id = text.split("\n")[0][:20]

        # Находим полный ID
        try:
            response = requests.post(
                f"{SERVER_URL}/get_all_dialogs",
                json={"user_id": self.user_id},
                timeout=5,
            )
            data = response.json()
            if data.get("success"):
                for dialog in data.get("dialogs", []):
                    contact_id = dialog.get("contact_id")
                    if contact_id.startswith(self.selected_contact_id):
                        self.selected_contact_id = contact_id
                        break
        except Exception:
            pass

        self.send_btn.setEnabled(True)
        self.chat_window.clear()
        self.load_messages()

    def load_messages(self):
        """Загрузить сообщения с выбранным контактом"""
        if not self.user_id or not self.selected_contact_id:
            return

        try:
            response = requests.post(
                f"{SERVER_URL}/get_messages",
                json={"user_id": self.user_id},
                timeout=5,
            )
            data = response.json()
            if data.get("success"):
                messages = data.get("messages", [])

                self.chat_window.clear()
                for msg in messages:
                    sender = msg.get("from")
                    receiver = msg.get("to")
                    text = msg.get("text")

                    # Проверяем, относится ли сообщение
                    # к текущему диалогу
                    from_c = (
                        sender == self.selected_contact_id and receiver == self.user_id
                    )
                    to_c = (
                        sender == self.user_id and receiver == self.selected_contact_id
                    )
                    if from_c or to_c:
                        if sender == self.user_id:
                            msg_text = f"Вы: {text}"
                            self.add_chat_message(msg_text, "user")
                        else:
                            short_sender = sender[:10]
                            msg_text = f"{short_sender}...: {text}"
                            self.add_chat_message(msg_text, "other")
        except Exception:
            pass

    def check_new_messages(self):
        """Автоматически проверять новые сообщения"""
        if not self.user_id:
            return

        # Проверяем каждые 2 секунды
        current_time = time.time()
        if current_time - self.last_message_check < 1:
            return

        self.last_message_check = current_time

        # Обновляем список онлайн пользователей
        self.refresh_online_users()

        # Обновляем диалоги
        self.refresh_dialogs()

        # Загружаем новые сообщения в текущем диалоге
        if self.selected_contact_id:
            self.load_messages()
            self.load_messages()

    def send_message(self):
        """Отправить сообщение на сервер"""
        if not self.user_id or not self.selected_contact_id:
            self.add_chat_message("❌ Выберите контакт!")
            return

        text = self.message_input.text().strip()
        if not text:
            return

        try:
            response = requests.post(
                f"{SERVER_URL}/send_message",
                json={
                    "sender_id": self.user_id,
                    "receiver_id": self.selected_contact_id,
                    "text": text,
                },
                timeout=5,
            )
            data = response.json()
            if data.get("success"):
                self.add_chat_message(f"Вы: {text}", "user")
                self.message_input.clear()
                self.load_messages()
            else:
                self.add_chat_message(f"❌ Ошибка: {data.get('message')}")
        except Exception as e:
            self.add_chat_message(f"❌ Ошибка отправки: {e}")

    def add_chat_message(self, message, msg_type="system"):
        """Добавить сообщение в окно чата"""
        item = QListWidgetItem(message)
        if msg_type == "user":
            item.setText(f"➤ {message}")
        elif msg_type == "other":
            item.setText(f"◀ {message}")
        self.chat_window.addItem(item)
        self.chat_window.scrollToBottom()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ChatClient()
    window.show()
    sys.exit(app.exec_())
