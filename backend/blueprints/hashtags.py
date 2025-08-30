from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.hashtag import Hashtag
from database import db

bp = Blueprint('hashtags', __name__, url_prefix='/hashtags')

@bp.route('', methods=['GET'])
@jwt_required()
def get_hashtags():
    user_id = get_jwt_identity()
    hashtags = Hashtag.query.filter_by(user_id=user_id).all()
    return jsonify({'hashtags': [h.to_dict() for h in hashtags]})

@bp.route('', methods=['POST'])
@jwt_required()
def create_hashtag():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'tag' not in data:
        return jsonify({'error': 'Tag is required'}), 400
    
    hashtag = Hashtag(user_id=user_id, tag=data['tag'].strip())
    
    try:
        db.session.add(hashtag)
        db.session.commit()
        return jsonify({'hashtag': hashtag.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create hashtag'}), 500

@bp.route('/<int:hashtag_id>', methods=['DELETE'])
@jwt_required()
def delete_hashtag(hashtag_id):
    user_id = get_jwt_identity()
    hashtag = Hashtag.query.filter_by(id=hashtag_id, user_id=user_id).first()
    
    if not hashtag:
        return jsonify({'error': 'Hashtag not found'}), 404
    
    try:
        db.session.delete(hashtag)
        db.session.commit()
        return jsonify({'message': 'Hashtag deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete hashtag'}), 500