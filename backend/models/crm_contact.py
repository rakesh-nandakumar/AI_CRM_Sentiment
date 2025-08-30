from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship
from database import db

class CRMContact(db.Model):
    __tablename__ = 'crm_contacts'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    platform_user_id = Column(String(64), nullable=False)
    handle = Column(String(64), nullable=False, index=True)
    display_name = Column(String(128))
    lang = Column(String(8))
    first_seen = Column(DateTime, server_default=func.now(), nullable=False)
    last_seen = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    total_posts = Column(Integer, default=0, nullable=False)
    pos_posts = Column(Integer, default=0, nullable=False)
    neg_posts = Column(Integer, default=0, nullable=False)
    last_sentiment = Column(String(3))
    last_prob = Column(Float)
    
    __table_args__ = (UniqueConstraint('user_id', 'platform_user_id', name='uq_contact_per_brand'),)

    def to_dict(self):
        return {
            'id': self.id,
            'platform_user_id': self.platform_user_id,
            'handle': self.handle,
            'display_name': self.display_name,
            'lang': self.lang,
            'first_seen': self.first_seen.isoformat() if self.first_seen else None,
            'last_seen': self.last_seen.isoformat() if self.last_seen else None,
            'total_posts': self.total_posts,
            'pos_posts': self.pos_posts,
            'neg_posts': self.neg_posts,
            'last_sentiment': self.last_sentiment,
            'last_prob': self.last_prob
        }