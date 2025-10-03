import re
from bcrypt import hashpw, gensalt, checkpw
import logging

#logging setup
# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


#validation utils
def validate_email(email):
    if not email or not isinstance(email, str):
        return False, "Email is required and must be a string"
    
    # Simple regex for emails
    email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if re.match(email_regex, email):
        return True, "Valid email format"
    else:
        return False, "Invalid email format"

def validate_password(password):

    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r'[0-9]', password):
        return False, "Password must contain at least one number"
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character"
    return True, ""


def validate_status(status):
    valid_statuses = ['active', 'inactive']
    if not status or not isinstance(status, str):
        return False, "Status is required and must be a string"
    
    status = status.lower().strip()

    if status not in valid_statuses:
        return False, f"Status must be one of {', '.join(valid_statuses)}"
    return True, "None"

#password utils

def hash_password(password):
    try:
     salt = gensalt()   
     hashed = hashpw(password.encode('utf-8'), salt)
     return hashed.decode('utf-8')
    except Exception as e:
        logger.error(f"Error hashing password: {str(e)}")
        return str(e)

def verify_password(password, hashed_password):
    try:
        return checkpw(
            password.ecode('utf-8'),
            hashed_password.encode('utf-8')
        )
    except Exception as e:
        logger.error(f"Error verifying password: {str(e)}")
        return False