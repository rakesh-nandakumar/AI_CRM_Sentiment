from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.post import Post
from models.crm_contact import CRMContact
from database import db
from sqlalchemy import func, desc
import datetime

bp = Blueprint('stats', __name__, url_prefix='/stats')

@bp.route('/summary', methods=['GET'])
@jwt_required()
def get_summary():
    user_id = get_jwt_identity()
    
    # Get basic stats
    total_posts = db.session.query(func.count(Post.id)).filter_by(user_id=user_id).scalar() or 0
    pos_posts = db.session.query(func.count(Post.id)).filter_by(user_id=user_id, sentiment_label='POS').scalar() or 0
    neg_posts = db.session.query(func.count(Post.id)).filter_by(user_id=user_id, sentiment_label='NEG').scalar() or 0
    
    pos_percentage = (pos_posts / total_posts * 100) if total_posts > 0 else 0
    neg_percentage = (neg_posts / total_posts * 100) if total_posts > 0 else 0
    
    return jsonify({
        'total_posts': total_posts,
        'positive_posts': pos_posts,
        'negative_posts': neg_posts,
        'positive_percentage': round(pos_percentage, 1),
        'negative_percentage': round(neg_percentage, 1)
    })

@bp.route('/timeseries', methods=['GET'])
@jwt_required()
def get_timeseries():
    user_id = get_jwt_identity()
    
    # Get last 24 hours of data
    end_time = datetime.datetime.now()
    start_time = end_time - datetime.timedelta(hours=24)
    
    # Create hourly buckets
    hourly_stats = []
    for i in range(24):
        hour_start = start_time + datetime.timedelta(hours=i)
        hour_end = hour_start + datetime.timedelta(hours=1)
        
        posts = Post.query.filter(
            Post.user_id == user_id,
            Post.created_at >= hour_start,
            Post.created_at < hour_end
        ).all()
        
        total = len(posts)
        positive = sum(1 for p in posts if p.sentiment_label == 'POS')
        negative = sum(1 for p in posts if p.sentiment_label == 'NEG')
        
        hourly_stats.append({
            'hour': hour_start.isoformat(),
            'total': total,
            'positive': positive,
            'negative': negative
        })
    
    return jsonify({'timeseries': hourly_stats})

@bp.route('/contacts/top', methods=['GET'])
@jwt_required()
def top_contacts():
    user_id = get_jwt_identity()
    q = db.session.query(CRMContact).filter(CRMContact.user_id == user_id)
    pros = q.order_by(CRMContact.pos_posts.desc()).limit(10).all()
    cons = q.order_by(CRMContact.neg_posts.desc()).limit(10).all()

    def _ser(c):
        return {
            "handle": c.handle, "platform_user_id": c.platform_user_id,
            "total": c.total_posts, "pos": c.pos_posts, "neg": c.neg_posts,
            "last_sentiment": c.last_sentiment, "last_prob": c.last_prob,
            "first_seen": c.first_seen.isoformat(), "last_seen": c.last_seen.isoformat()
        }
    return jsonify({"top_promoters": [_ser(x) for x in pros], "top_detractors": [_ser(x) for x in cons]})