from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, BigInteger, func
from database import db

class Post(db.Model):
    __tablename__ = 'posts'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    tweet_id = Column(String(64), unique=True, nullable=False, index=True)
    author_id = Column(String(64), nullable=False)
    author_handle = Column(String(100), nullable=False)
    text = Column(Text, nullable=False)
    lang = Column(String(8), nullable=False)
    translated_text = Column(Text)
    sentiment_label = Column(String(3), nullable=False)  # POS/NEG
    sentiment_prob = Column(Float, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    tweet_created_at = Column(DateTime)
    retweets = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    
    def to_dict(self):
        return {
            'id': self.id,
            'tweet_id': self.tweet_id,
            'author_id': self.author_id,
            'author_handle': self.author_handle,
            'text': self.text,
            'lang': self.lang,
            'translated_text': self.translated_text,
            'sentiment_label': self.sentiment_label,
            'sentiment_prob': self.sentiment_prob,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'tweet_created_at': self.tweet_created_at.isoformat() if self.tweet_created_at else None,
            'retweets': self.retweets,
            'likes': self.likes
        }