from flask import Blueprint, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.hashtag import Hashtag
from models.post import Post
from services.streamer import start_stream
from services.contacts import upsert_contact
from services.socket_manager import broadcast_post, active_streams
from services.alerts import check_alerts
from database import db
import threading
import time
import traceback
import logging

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

bp = Blueprint('stream', __name__, url_prefix='/stream')

# Process stream data
def process_stream_data(user_id: int, socketio):
    """Process stream data in background thread"""
    logger.info(f"Starting stream processing for user {user_id}")
    
    if user_id not in active_streams:
        logger.error(f"User {user_id} not in active_streams")
        return
    
    queue = active_streams[user_id]['queue']
    
    while active_streams.get(user_id, {}).get('active', False):
        try:
            # Get data from queue with timeout
            try:
                data = queue.get(timeout=1)
                logger.debug(f"Received data: {data}")
            except:
                continue
            
            # Create post in database
            try:
                post = Post(
                    user_id=data['user_id'],
                    tweet_id=str(data['tweet_id']),
                    author_id=data['author_id'],
                    author_handle=data['author_handle'],
                    text=data['text'],
                    lang=data['lang'],
                    translated_text=data['translated_text'],
                    sentiment_label=data['label'],
                    sentiment_prob=data['prob'],
                    tweet_created_at=data.get('created_at')
                )
            except Exception as e:
                logger.error(f"Error creating post object: {e}")
                logger.error(f"Post data that failed: {data}")
                logger.error(traceback.format_exc())
                continue
            
            try:
                db.session.add(post)
                db.session.commit()
                logger.debug(f"Saved post {post.id} to database")
                
                # Update CRM contact
                try:
                    with current_app.config['DB_SESSION']() as session:
                        upsert_contact(
                            session,
                            user_id=data['user_id'],
                            platform_user_id=data['author_id'],
                            handle=data['author_handle'],
                            display_name=None,
                            lang=data['lang'],
                            label=data['label'],
                            prob=data['prob']
                        )
                except Exception as e:
                    logger.error(f"Error updating CRM contact: {e}")
                    logger.error(traceback.format_exc())
                
                # Broadcast to frontend
                try:
                    broadcast_post(user_id, post.to_dict(), socketio)
                except Exception as e:
                    logger.error(f"Error broadcasting post: {e}")
                    logger.error(traceback.format_exc())
                
                # Check for alerts
                try:
                    alert_data = check_alerts(user_id)
                    if alert_data.get('alert'):
                        from services.socket_manager import broadcast_alert
                        broadcast_alert(user_id, alert_data, socketio)
                except Exception as e:
                    logger.error(f"Error checking alerts: {e}")
                    logger.error(traceback.format_exc())
                    
            except Exception as e:
                db.session.rollback()
                logger.error(f"Error saving post to database: {e}")
                logger.error(traceback.format_exc())
                
        except Exception as e:
            logger.error(f"Error processing stream data: {e}")
            logger.error(traceback.format_exc())
            time.sleep(1)

@bp.route('/start', methods=['POST'])
@jwt_required()
def start_streaming():
    logger.info("=== STREAM START ENDPOINT CALLED ===")
    
    try:
        user_id = get_jwt_identity()
        logger.info(f"User ID: {user_id}")
        
        # Check if already streaming
        if user_id in active_streams and active_streams[user_id].get('active'):
            logger.info(f"Stream already active for user {user_id}")
            return jsonify({'message': 'Stream already active'}), 200
        
        # Get user's hashtags
        logger.info("Fetching user hashtags...")
        try:
            hashtags = Hashtag.query.filter_by(user_id=user_id).all()
            logger.info(f"Found {len(hashtags)} hashtags")
        except Exception as e:
            logger.error(f"Database error fetching hashtags: {e}")
            logger.error(traceback.format_exc())
            return jsonify({'error': f'Database error: {str(e)}'}), 500
        
        if not hashtags:
            logger.warning("No hashtags configured")
            return jsonify({'error': 'No hashtags configured'}), 400
        
        hashtag_list = [h.tag for h in hashtags]
        logger.info(f"Hashtag list: {hashtag_list}")
        
        try:
            # Start stream with CRM callback
            logger.info("Setting up CRM callback...")
            def crm_callback(**kwargs):
                try:
                    logger.debug(f"CRM callback called: {kwargs}")
                    with current_app.config['DB_SESSION']() as session:
                        upsert_contact(session, **kwargs)
                except Exception as e:
                    logger.error(f"CRM callback error: {e}")
                    logger.error(traceback.format_exc())
            
            logger.info("Starting Twitter stream...")
            queue = start_stream(user_id, hashtag_list, on_contact=crm_callback)
            logger.info(f"Stream started, got queue: {queue}")
            
            if queue is None:
                logger.error("start_stream returned None - check Twitter credentials")
                return jsonify({'error': 'Failed to start Twitter stream - check credentials'}), 500
            
            # Store stream info
            active_streams[user_id] = {
                'queue': queue,
                'active': True,
                'hashtags': hashtag_list
            }
            logger.info("Stream info stored")
            
            # Start processing thread
            logger.info("Starting processing thread...")
            try:
                from app import socketio
                logger.info(f"Got socketio: {socketio}")
                
                thread = threading.Thread(
                    target=process_stream_data,
                    args=(user_id, socketio),
                    daemon=True
                )
                thread.start()
                logger.info(f"Thread started: {thread.name}")
                
            except ImportError as e:
                logger.error(f"Import error getting socketio: {e}")
                logger.error(traceback.format_exc())
                # Clean up
                if user_id in active_streams:
                    del active_streams[user_id]
                return jsonify({'error': f'SocketIO import error: {str(e)}'}), 500
            except Exception as e:
                logger.error(f"Error starting thread: {e}")
                logger.error(traceback.format_exc())
                # Clean up
                if user_id in active_streams:
                    del active_streams[user_id]
                return jsonify({'error': f'Thread start error: {str(e)}'}), 500
            
            logger.info("Stream start successful!")
            return jsonify({
                'message': 'Stream started',
                'hashtags': hashtag_list
            }), 200
            
        except Exception as e:
            logger.error(f"Stream setup error: {e}")
            logger.error(traceback.format_exc())
            return jsonify({'error': f'Stream setup failed: {str(e)}'}), 500
        
    except Exception as e:
        logger.error(f"CRITICAL ERROR in start_streaming: {e}")
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Critical error: {str(e)}'}), 500

@bp.route('/stop', methods=['POST'])
@jwt_required()
def stop_streaming():
    logger.info("=== STREAM STOP ENDPOINT CALLED ===")
    
    try:
        user_id = get_jwt_identity()
        
        if user_id in active_streams:
            active_streams[user_id]['active'] = False
            del active_streams[user_id]
            logger.info(f"Stream stopped for user {user_id}")
        else:
            logger.info(f"No active stream for user {user_id}")
    
        return jsonify({'message': 'Stream stopped'}), 200
        
    except Exception as e:
        logger.error(f"Error stopping stream: {e}")
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Stop stream error: {str(e)}'}), 500

@bp.route('/status', methods=['GET'])
@jwt_required()
def stream_status():
    try:
        user_id = get_jwt_identity()
        
        if user_id in active_streams and active_streams[user_id].get('active'):
            return jsonify({
                'active': True,
                'hashtags': active_streams[user_id].get('hashtags', [])
            })
    
        return jsonify({'active': False})
        
    except Exception as e:
        logger.error(f"Error getting stream status: {e}")
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Status check error: {str(e)}'}), 500