from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.user import User
from database import db

bp = Blueprint('profile', __name__)

@bp.route('/me', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    
    if 'product_name' in data:
        user.product_name = data['product_name']
    
    try:
        db.session.commit()
        return jsonify({'user': user.to_dict()})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Update failed'}), 500