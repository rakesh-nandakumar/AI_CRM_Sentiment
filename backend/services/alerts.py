from models.post import Post
from database import db
from sqlalchemy import desc
import datetime

def check_alerts(user_id: int) -> dict:
    """Check for alert conditions and return alert data"""
    
    # Get last 100 posts
    recent_posts = db.session.query(Post).filter_by(user_id=user_id)\
                            .order_by(desc(Post.created_at))\
                            .limit(100).all()
    
    if len(recent_posts) < 10:
        return {"alert": False}
    
    neg_count = sum(1 for p in recent_posts if p.sentiment_label == "NEG")
    neg_percentage = (neg_count / len(recent_posts)) * 100
    
    # Check for NEG share >= 40%
    if neg_percentage >= 40:
        return {
            "alert": True,
            "type": "high_negative",
            "message": f"High negative sentiment detected: {neg_percentage:.1f}% negative in last {len(recent_posts)} posts",
            "severity": "red"
        }
    
    # Check momentum (last 15 minutes)
    fifteen_min_ago = datetime.datetime.now() - datetime.timedelta(minutes=15)
    recent_15min = [p for p in recent_posts if p.created_at >= fifteen_min_ago]
    
    if len(recent_15min) >= 5:
        recent_neg_pct = (sum(1 for p in recent_15min if p.sentiment_label == "NEG") / len(recent_15min)) * 100
        if recent_neg_pct - neg_percentage >= 20:
            return {
                "alert": True,
                "type": "negative_momentum",
                "message": f"Negative momentum spike: {recent_neg_pct - neg_percentage:.1f}pp increase in last 15 minutes",
                "severity": "red"
            }
    
    return {"alert": False}