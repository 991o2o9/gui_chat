import json
import time


class User:
    def __init__(self, name):
        self.name = name
        self.status = "offline"
        self.user_id = f"{name}_{int(time.time())}"

    def set_status(self, status):
        self.status = status
        return f"Установлен статус {status}"

    def get_info(self):
        return {
            "id": f"{self.user_id}",
            "name": f"{self.name}",
            "status": f"{self.status}",
        }


class UserManager:
    def __init__(self):
        self.users = {}

    def add_user(self, user: User):
        if user.user_id in self.users:
            return False, "Пользователь с таким ID уже есть"
        self.users[user.user_id] = user
        return True, "Пользователь добавлен"

    def remove_user(self, user_id):
        if user_id in self.users:
            del self.users[user_id]
            return True, "Пользователь успешно удален"
        return False, "Пользователь не найден"

    def get_user(self, user_id):
        return self.users.get(user_id)

    def get_all_users(self):
        return [user.get_info() for user in self.users.values()]

    def update_user_status(self, user_id, status):
        user = self.users.get(user_id)
        if not user:
            return False, "Пользователь не найден"
        result = user.set_status(status)
        return True, result


class Message:
    def __init__(self, sender_id, receiver_id, text, timestamp=None):
        self.sender_id = sender_id
        self.receiver_id = receiver_id
        self.text = text
        self.timestamp = timestamp or time.time()

    def get_summary(self):
        return {
            "from": self.sender_id,
            "to": self.receiver_id,
            "text": self.text,
            "timestamp": self.timestamp,
        }


class ChatManager:
    def __init__(self):
        self.chats = {}

    def add_message(self, message: Message):
        user_id = message.receiver_id
        if user_id not in self.chats:
            self.chats[user_id] = []
        self.chats[user_id].append(message)

    def get_chat_with(self, user_id):
        return [msg.get_summary() for msg in self.chats.get(user_id, [])]

    def get_all_messages_for_user(self, user_id):
        """Получить все сообщения пользователя (входящие и исходящие)"""
        all_messages = []

        # Входящие сообщения (где user_id - получатель)
        if user_id in self.chats:
            msgs = [msg.get_summary() for msg in self.chats[user_id]]
            all_messages.extend(msgs)

        # Исходящие сообщения (где user_id - отправитель)
        for receiver_id, messages in self.chats.items():
            for msg in messages:
                if msg.sender_id == user_id:
                    all_messages.append(msg.get_summary())

        # Сортируем по временной метке
        all_messages.sort(key=lambda x: x.get("timestamp", 0))
        return all_messages

    def get_dialogs_for_user(self, user_id):
        """Получить список всех диалогов пользователя (уникальные контакты)"""
        dialogs = {}

        # Сообщения, полученные пользователем
        if user_id in self.chats:
            for msg in self.chats[user_id]:
                sender_id = msg.sender_id
                if sender_id not in dialogs:
                    dialogs[sender_id] = {
                        "contact_id": sender_id,
                        "last_message": msg.text,
                        "timestamp": msg.timestamp,
                    }
                else:
                    # Обновить последнее сообщение если оно новее
                    if msg.timestamp > dialogs[sender_id]["timestamp"]:
                        dialogs[sender_id]["last_message"] = msg.text
                        dialogs[sender_id]["timestamp"] = msg.timestamp

        # Сообщения, отправленные пользователем
        for receiver_id, messages in self.chats.items():
            for msg in messages:
                if msg.sender_id == user_id:
                    if receiver_id not in dialogs:
                        dialogs[receiver_id] = {
                            "contact_id": receiver_id,
                            "last_message": msg.text,
                            "timestamp": msg.timestamp,
                        }
                    else:
                        if msg.timestamp > dialogs[receiver_id]["timestamp"]:
                            dialogs[receiver_id]["last_message"] = msg.text
                            dialogs[receiver_id]["timestamp"] = msg.timestamp

        return list(dialogs.values())

    def save_history(self, filename):
        data = {}
        for uid, msgs in self.chats.items():
            data[uid] = [msg.get_summary() for msg in msgs]
        with open(filename, "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def load_history(self, filename):
        try:
            with open(filename, "r") as f:
                data = json.load(f)
            for uid, msgs in data.items():
                loaded_msgs = []
                for msg in msgs:
                    # Преобразуем "from"/"to" в sender_id/receiver_id
                    message = Message(
                        sender_id=msg.get("from"),
                        receiver_id=msg.get("to"),
                        text=msg.get("text"),
                        timestamp=msg.get("timestamp"),
                    )
                    loaded_msgs.append(message)
                self.chats[uid] = loaded_msgs
        except FileNotFoundError:
            pass
