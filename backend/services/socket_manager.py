from flask_socketio import emit, join_room, leave_room
from flask_jwt_extended import decode_token
import threading
import time

# Store active streams
active_streams = {}
socket_rooms = {}

def register_socketio_events(socketio):
    @socketio.on('connect')
    def handle_connect(auth=None):
        if auth and 'token' in auth:
            try:
                token_data = decode_token(auth['token'])
                user_id = token_data['sub']
                join_room(f"user_{user_id}")
                socket_rooms[user_id] = f"user_{user_id}"
                emit('connected', {'status': 'Connected to real-time updates'})
            except Exception as e:
                emit('error', {'message': 'Invalid token'})
        else:
            emit('error', {'message': 'Authentication required'})

    @socketio.on('disconnect')
    def handle_disconnect():
        # Clean up rooms
        pass

def broadcast_post(user_id: int, post_data: dict, socketio):
    """Broadcast new post to user's room"""
    room = f"user_{user_id}"
    socketio.emit('new_post', post_data, room=room)

def broadcast_alert(user_id: int, alert_data: dict, socketio):
    """Broadcast alert to user's room"""
    room = f"user_{user_id}"
    socketio.emit('alert', alert_data, room=room)