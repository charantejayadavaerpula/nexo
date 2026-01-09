from flask import Flask, send_file, request
from flask_socketio import SocketIO, emit
import base64

app = Flask(__name__)
app.config["SECRET_KEY"] = "lan-chat"
socketio = SocketIO(app, cors_allowed_origins="*")

users = {}        # sid -> username
groups = {}       # group_name -> set(sid)

@app.route("/")
def home():
    return send_file("index.html")

@socketio.on("join")
def join(data):
    users[request.sid] = data["username"]
    emit("users", list(users.values()), broadcast=True)

@socketio.on("private_message")
def private_message(data):
    for sid, name in users.items():
        if name == data["to"]:
            emit("private_message", {
                "from": users[request.sid],
                "message": data["message"]
            }, room=sid)

@socketio.on("send_file")
def send_file_event(data):
    for sid, name in users.items():
        if name == data["to"]:
            emit("receive_file", {
                "from": users[request.sid],
                "filename": data["filename"],
                "filedata": data["filedata"]
            }, room=sid)

@socketio.on("create_group")
def create_group(data):
    group = data["group"]
    groups.setdefault(group, set()).add(request.sid)
    emit("group_update", list(groups.keys()), broadcast=True)

@socketio.on("join_group")
def join_group(data):
    groups.setdefault(data["group"], set()).add(request.sid)

@socketio.on("group_message")
def group_message(data):
    for sid in groups.get(data["group"], []):
        emit("group_message", {
            "group": data["group"],
            "from": users[request.sid],
            "message": data["message"]
        }, room=sid)

@socketio.on("group_file")
def group_file(data):
    for sid in groups.get(data["group"], []):
        emit("group_file", {
            "group": data["group"],
            "from": users[request.sid],
            "filename": data["filename"],
            "filedata": data["filedata"]
        }, room=sid)

@socketio.on("disconnect")
def disconnect():
    users.pop(request.sid, None)
    for g in groups.values():
        g.discard(request.sid)
    emit("users", list(users.values()), broadcast=True)

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000)
