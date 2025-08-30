from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func
from database import db

class Hashtag(db.Model):
    __tablename__ = 'hashtags'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    tag = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'tag': self.tag,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }