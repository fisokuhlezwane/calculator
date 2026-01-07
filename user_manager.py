import json
import os
import secrets
import smtplib
from datetime import datetime

from dotenv import load_dotenv
import bcrypt
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# Load environment variables
load_dotenv()

class UserManager:
    def __init__(self, data_dir='../data', db=None):
        self.data_dir = data_dir
        self.db = db
        if self.db:
            # Using Firestore
            self.users_collection = self.db.collection('users')
            self.reset_tokens_collection = self.db.collection('reset_tokens')
            self.session_data_collection = self.db.collection('session_data')
        else:
            # Using local JSON files
            self.users_file = os.path.join(data_dir, 'users.json')
            self.reset_tokens_file = os.path.join(data_dir, 'reset_tokens.json')
            self.session_data_file = os.path.join(data_dir, 'session_data.json')
            self.ensure_data_files()

    def ensure_data_files(self):
        """Ensure data files exist (only for local storage)"""
        if not self.db:
            os.makedirs(self.data_dir, exist_ok=True)

            if not os.path.exists(self.users_file):
                with open(self.users_file, 'w') as f:
                    json.dump({}, f)

            if not os.path.exists(self.reset_tokens_file):
                with open(self.reset_tokens_file, 'w') as f:
                    json.dump({}, f)

    def _load_users(self):
        """Load users from Firestore or file"""
        if self.db:
            users = {}
            docs = self.users_collection.stream()
            for doc in docs:
                users[doc.id] = doc.to_dict()
            return users
        else:
            try:
                with open(self.users_file, 'r') as f:
                    return json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                return {}

    def _save_users(self, users):
        """Save users to Firestore or file"""
        if self.db:
            for email, user_data in users.items():
                self.users_collection.document(email).set(user_data)
        else:
            with open(self.users_file, 'w') as f:
                json.dump(users, f, indent=2)

    def _load_reset_tokens(self):
        """Load reset tokens from Firestore or file"""
        if self.db:
            tokens = {}
            docs = self.reset_tokens_collection.stream()
            for doc in docs:
                tokens[doc.id] = doc.to_dict()
            return tokens
        else:
            try:
                with open(self.reset_tokens_file, 'r') as f:
                    return json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                return {}

    def _save_reset_tokens(self, tokens):
        """Save reset tokens to Firestore or file"""
        if self.db:
            for token, data in tokens.items():
                self.reset_tokens_collection.document(token).set(data)
        else:
            with open(self.reset_tokens_file, 'w') as f:
                json.dump(tokens, f, indent=2)

    def hash_password(self, password):
        """Hash a password"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def verify_password(self, password, hashed):
        """Verify a password against its hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

    def register_user(self, email, password, first_name='', last_name=''):
        """Register a new user"""
        users = self._load_users()

        if email.lower() in [u['email'].lower() for u in users.values()]:
            return {'success': False, 'error': 'Email already registered'}

        user_id = str(len(users) + 1)
        hashed_password = self.hash_password(password)

        user = {
            'id': user_id,
            'email': email.lower(),
            'password_hash': hashed_password,
            'first_name': first_name,
            'last_name': last_name,
            'created_at': datetime.now().isoformat(),
            'last_login': None,
            'is_active': True,
            'profile': {
                'monthly_expenses': 5000,
                'financial_goals': 'Become debt-free',
                'sales_goals': 'Achieve consistent monthly profit'
            }
        }

        users[user_id] = user
        self._save_users(users)

        return {'success': True, 'user_id': user_id, 'message': 'User registered successfully'}

    def authenticate_user(self, email, password):
        """Authenticate a user"""
        users = self._load_users()

        for user_id, user in users.items():
            if user['email'].lower() == email.lower() and user['is_active']:
                if self.verify_password(password, user['password_hash']):
                    # Update last login
                    user['last_login'] = datetime.now().isoformat()
                    self._save_users(users)
                    return {'success': True, 'user': user}
                break

        return {'success': False, 'error': 'Invalid email or password'}

    def get_user_by_id(self, user_id):
        """Get user by ID"""
        users = self._load_users()
        return users.get(user_id)

    def update_user_profile(self, user_id, profile_data):
        """Update user profile"""
        users = self._load_users()

        if user_id not in users:
            return {'success': False, 'error': 'User not found'}

        # Update profile fields
        if 'profile' not in users[user_id]:
            users[user_id]['profile'] = {}

        users[user_id]['profile'].update(profile_data)
        users[user_id]['updated_at'] = datetime.now().isoformat()

        self._save_users(users)
        return {'success': True, 'message': 'Profile updated successfully'}

    def change_password(self, user_id, current_password, new_password):
        """Change user password"""
        users = self._load_users()

        if user_id not in users:
            return {'success': False, 'error': 'User not found'}

        user = users[user_id]

        # Verify current password
        if not self.verify_password(current_password, user['password_hash']):
            return {'success': False, 'error': 'Current password is incorrect'}

        # Hash new password
        user['password_hash'] = self.hash_password(new_password)
        user['updated_at'] = datetime.now().isoformat()

        self._save_users(users)
        return {'success': True, 'message': 'Password changed successfully'}

    def generate_reset_token(self, email):
        """Generate password reset token"""
        users = self._load_users()
        tokens = self._load_reset_tokens()

        user_id = None
        for uid, user in users.items():
            if user['email'].lower() == email.lower():
                user_id = uid
                break

        if not user_id:
            return {'success': False, 'error': 'Email not found'}

        # Generate token
        token = secrets.token_urlsafe(32)
        tokens[token] = {
            'user_id': user_id,
            'email': email.lower(),
            'created_at': datetime.now().isoformat(),
            'used': False
        }

        self._save_reset_tokens(tokens)
        return {'success': True, 'token': token, 'message': 'Reset token generated'}

    def reset_password(self, token, new_password):
        """Reset password using token"""
        tokens = self._load_reset_tokens()
        users = self._load_users()

        if token not in tokens:
            return {'success': False, 'error': 'Invalid or expired token'}

        token_data = tokens[token]

        if token_data['used']:
            return {'success': False, 'error': 'Token has already been used'}

        # Check if token is not expired (24 hours)
        created_at = datetime.fromisoformat(token_data['created_at'])
        if (datetime.now() - created_at).total_seconds() > 86400:  # 24 hours
            return {'success': False, 'error': 'Token has expired'}

        user_id = token_data['user_id']
        if user_id not in users:
            return {'success': False, 'error': 'User not found'}

        # Update password
        users[user_id]['password_hash'] = self.hash_password(new_password)
        users[user_id]['updated_at'] = datetime.now().isoformat()

        # Mark token as used
        token_data['used'] = True
        tokens[token] = token_data

        self._save_users(users)
        self._save_reset_tokens(tokens)

        return {'success': True, 'message': 'Password reset successfully'}

    def send_reset_email(self, email, token):
        """Send password reset email"""
        try:
            # Email configuration from environment variables
            smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
            smtp_port = int(os.getenv('SMTP_PORT', 587))
            smtp_username = os.getenv('SMTP_USERNAME')
            smtp_password = os.getenv('SMTP_PASSWORD')

            if not smtp_username or not smtp_password:
                print("SMTP credentials not configured. Email not sent.")
                reset_link = f"http://localhost/reset-password.html?token={token}"
                return {'success': True, 'reset_link': reset_link}

            reset_link = f"http://localhost/reset-password.html?token={token}"

            # Create message
            msg = MIMEMultipart()
            msg['From'] = smtp_username
            msg['To'] = email
            msg['Subject'] = "Password Reset - Financial Calculator Suite"

            # Email body
            body = f"""
            Hello,

            You have requested to reset your password for the Financial Calculator Suite.

            Please click the following link to reset your password:
            {reset_link}

            This link will expire in 1 hour.

            If you did not request this password reset, please ignore this email.

            Best regards,
            Financial Calculator Suite Team
            """

            msg.attach(MIMEText(body, 'plain'))

            # Send email
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(smtp_username, smtp_password)
            text = msg.as_string()
            server.sendmail(smtp_username, email, text)
            server.quit()

            print(f"Password reset email sent to {email}")
            return {'success': True, 'reset_link': reset_link}

        except Exception as e:
            print(f"Failed to send email: {str(e)}")
            # For development, still return the link even if email fails
            reset_link = f"http://localhost:3000/reset-password?token={token}"
            return {'success': True, 'reset_link': reset_link}