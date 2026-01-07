import json
import os
import secrets
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, request, jsonify, session, redirect, url_for
from flask_cors import CORS
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user

import firebase_admin
from firebase_admin import credentials, firestore

from debt_calculator import DebtCalculator
from earnings_calculator import EarningsCalculator
from user_manager import UserManager

# Load environment variables
load_dotenv()

# Initialize Firebase
# Note: You need to set up a Firebase project and download the service account key
# Set FIREBASE_CREDENTIALS_PATH in .env or replace with the path to your serviceAccountKey.json
cred_path = os.getenv('FIREBASE_CREDENTIALS_PATH', 'backend/serviceAccountKey.json')
if os.path.exists(cred_path):
    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred)
    db = firestore.client()
else:
    print("Warning: Firebase credentials not found. Using local storage.")
    db = None

app = Flask(__name__)
CORS(app, origins=["http://localhost:8000", "http://127.0.0.1:8000"], supports_credentials=True)

# Flask-Login setup
app.secret_key = os.getenv('SECRET_KEY', secrets.token_hex(16))
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Initialize managers
debt_calc = DebtCalculator()
earnings_calc = EarningsCalculator()
user_manager = UserManager(db=db)

# Create data directory if it doesn't exist
os.makedirs('../data', exist_ok=True)

class User(UserMixin):
    def __init__(self, user_data):
        self.id = user_data['id']
        self.email = user_data['email']
        self.first_name = user_data.get('first_name', '')
        self.last_name = user_data.get('last_name', '')
        self.profile = user_data.get('profile', {})

@login_manager.user_loader
def load_user(user_id):
    user_data = user_manager.get_user_by_id(user_id)
    if user_data:
        return User(user_data)
    return None

# Authentication Routes
@app.route('/api/auth/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()

        if not email or not password:
            return jsonify({'success': False, 'error': 'Email and password are required'}), 400

        if len(password) < 6:
            return jsonify({'success': False, 'error': 'Password must be at least 6 characters long'}), 400

        result = user_manager.register_user(email, password, first_name, last_name)

        if result['success']:
            return jsonify({'success': True, 'message': 'Registration successful'})
        else:
            return jsonify({'success': False, 'error': result['error']}), 400

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        password = data.get('password', '')

        if not email or not password:
            return jsonify({'success': False, 'error': 'Email and password are required'}), 400

        result = user_manager.authenticate_user(email, password)

        if result['success']:
            user = User(result['user'])
            login_user(user)
            return jsonify({
                'success': True,
                'message': 'Login successful',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'profile': user.profile
                }
            })
        else:
            return jsonify({'success': False, 'error': result['error']}), 401

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/auth/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({'success': True, 'message': 'Logged out successfully'})

@app.route('/api/auth/status', methods=['GET'])
def auth_status():
    if current_user.is_authenticated:
        return jsonify({
            'authenticated': True,
            'user': {
                'id': current_user.id,
                'email': current_user.email,
                'first_name': current_user.first_name,
                'last_name': current_user.last_name,
                'profile': current_user.profile
            }
        })
    return jsonify({'authenticated': False})

@app.route('/api/auth/forgot-password', methods=['POST'])
def forgot_password():
    try:
        data = request.get_json()
        email = data.get('email', '').strip()

        if not email:
            return jsonify({'success': False, 'error': 'Email is required'}), 400

        # Generate reset token
        token_result = user_manager.generate_reset_token(email)

        if token_result['success']:
            # Send reset email (placeholder)
            email_result = user_manager.send_reset_email(email, token_result['token'])
            return jsonify({
                'success': True,
                'message': 'Password reset instructions sent to your email',
                'reset_link': email_result.get('reset_link')  # For development only
            })
        else:
            return jsonify({'success': False, 'error': token_result['error']}), 400

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/auth/reset-password', methods=['POST'])
def reset_password():
    try:
        data = request.get_json()
        token = data.get('token', '')
        new_password = data.get('new_password', '')

        if not token or not new_password:
            return jsonify({'success': False, 'error': 'Token and new password are required'}), 400

        if len(new_password) < 6:
            return jsonify({'success': False, 'error': 'Password must be at least 6 characters long'}), 400

        result = user_manager.reset_password(token, new_password)

        if result['success']:
            return jsonify({'success': True, 'message': 'Password reset successfully'})
        else:
            return jsonify({'success': False, 'error': result['error']}), 400

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Profile Routes
@app.route('/api/user/profile', methods=['GET'])
@login_required
def get_profile():
    return jsonify({
        'success': True,
        'profile': {
            'id': current_user.id,
            'email': current_user.email,
            'first_name': current_user.first_name,
            'last_name': current_user.last_name,
            'profile': current_user.profile
        }
    })

@app.route('/api/user/profile', methods=['PUT'])
@login_required
def update_profile():
    try:
        data = request.get_json()

        # Update user profile data
        profile_data = {}
        if 'first_name' in data:
            profile_data['first_name'] = data['first_name']
        if 'last_name' in data:
            profile_data['last_name'] = data['last_name']
        if 'monthly_expenses' in data:
            profile_data['monthly_expenses'] = data['monthly_expenses']
        if 'financial_goals' in data:
            profile_data['financial_goals'] = data['financial_goals']
        if 'sales_goals' in data:
            profile_data['sales_goals'] = data['sales_goals']

        result = user_manager.update_user_profile(current_user.id, profile_data)

        if result['success']:
            # Reload user data
            user_data = user_manager.get_user_by_id(current_user.id)
            if user_data:
                current_user.first_name = user_data.get('first_name', '')
                current_user.last_name = user_data.get('last_name', '')
                current_user.profile = user_data.get('profile', {})

            return jsonify({'success': True, 'message': 'Profile updated successfully'})
        else:
            return jsonify({'success': False, 'error': result['error']}), 400

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/user/change-password', methods=['POST'])
@login_required
def change_password():
    try:
        data = request.get_json()
        current_password = data.get('current_password', '')
        new_password = data.get('new_password', '')

        if not current_password or not new_password:
            return jsonify({'success': False, 'error': 'Current and new passwords are required'}), 400

        if len(new_password) < 6:
            return jsonify({'success': False, 'error': 'New password must be at least 6 characters long'}), 400

        result = user_manager.change_password(current_user.id, current_password, new_password)

        if result['success']:
            return jsonify({'success': True, 'message': 'Password changed successfully'})
        else:
            return jsonify({'success': False, 'error': result['error']}), 400

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Calculator Routes (now require authentication)
@app.route('/api/debt/calculate-timeline', methods=['POST'])
@login_required
def calculate_debt_timeline():
    try:
        data = request.get_json()
        result = debt_calc.calculate_debt_timeline(data.get('debts', []), data.get('monthly_payment', 0))
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/earnings/sales-target', methods=['POST'])
@login_required
def calculate_sales_target():
    try:
        data = request.get_json()
        result = earnings_calc.calculate_sales_target(
            data.get('target_profit', 0),
            data.get('monthly_expenses', 0),
            data.get('selling_price', 0),
            data.get('dealer_cost', 0)
        )
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'message': 'Financial Calculator API is running'})

if __name__ == '__main__':
    app.run(debug=True, port=5000) 