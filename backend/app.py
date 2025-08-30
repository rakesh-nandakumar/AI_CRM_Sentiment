import os
from flask import Flask
from flask_socketio import SocketIO
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET', 'jwt-secret-key')
app.config['DATABASE_URL'] = os.getenv('DATABASE_URL', 'sqlite:///social_crm.db')

# Initialize extensions
CORS(app, origins=[os.getenv('NEXTJS_ORIGIN', 'http://localhost:3000')])
jwt = JWTManager(app)
socketio = SocketIO(app, cors_allowed_origins=[os.getenv('NEXTJS_ORIGIN', 'http://localhost:3000')])

# Database setup
from database import init_db, db
init_db(app)

# Register blueprints
from blueprints.auth import bp as auth_bp
from blueprints.profile import bp as profile_bp
from blueprints.hashtags import bp as hashtags_bp
from blueprints.stream import bp as stream_bp
from blueprints.posts import bp as posts_bp
from blueprints.stats import bp as stats_bp
from blueprints.debug import bp as debug_bp

app.register_blueprint(auth_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(hashtags_bp)
app.register_blueprint(stream_bp)
app.register_blueprint(posts_bp)
app.register_blueprint(stats_bp)
app.register_blueprint(debug_bp)

# Socket.IO events
from services.socket_manager import register_socketio_events
register_socketio_events(socketio)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    socketio.run(app, debug=True, port=5000)