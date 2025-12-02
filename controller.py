from flask import Flask, jsonify, request

from model import ChatManager, Message, User, UserManager

app = Flask(__name__)
user_manager = UserManager()
chat_manager = ChatManager()


@app.route("/login", methods=["POST"])
def login():
    data = request.json
    name = data.get("name")
    if not name:
        return jsonify({"success": False, "message": "Неверные данные"}), 400

    user = User(name)
    success, msg = user_manager.add_user(user)
    if not success:
        return jsonify({"success": False, "message": msg}), 400

    user_manager.update_user_status(user.user_id, "online")
    return jsonify({"success": True, "message": msg, "user": user.get_info()})


@app.route("/logout", methods=["POST"])
def logout():
    data = request.json
    user_id = data.get("user_id")
    if not user_id:
        return jsonify({"success": False, "message": "Не указан user_id"}), 400

    success, msg = user_manager.remove_user(user_id)
    return jsonify({"success": success, "message": msg})


@app.route("/online_users", methods=["GET"])
def online_users():
    users = user_manager.get_all_users()
    return jsonify({"success": True, "users": users})


@app.route("/send_message", methods=["POST"])
def send_message():
    data = request.json
    sender_id = data.get("sender_id")
    receiver_id = data.get("receiver_id")
    text = data.get("text")

    if not (sender_id and receiver_id and text):
        return jsonify({"success": False, "message": "Неверные данные"}), 400

    message = Message(sender_id, receiver_id, text)
    chat_manager.add_message(message)
    chat_manager.save_history("chat_history.json")

    return jsonify({"success": True, "message": "Сообщение отправлено"})


@app.route("/get_messages", methods=["POST"])
def get_messages():
    data = request.json
    user_id = data.get("user_id")

    if not user_id:
        return (
            jsonify({"success": False, "message": "Не указан user_id"}),
            400,
        )

    messages = chat_manager.get_all_messages_for_user(user_id)
    return jsonify({"success": True, "messages": messages})


@app.route("/get_all_dialogs", methods=["POST"])
def get_all_dialogs():
    data = request.json
    user_id = data.get("user_id")

    if not user_id:
        return jsonify({"success": False, "message": "Не указан user_id"}), 400

    dialogs = chat_manager.get_dialogs_for_user(user_id)
    return jsonify({"success": True, "dialogs": dialogs})


if __name__ == "__main__":
    chat_manager.load_history("chat_history.json")
    app.run(host="0.0.0.0", port=5000, debug=True)
