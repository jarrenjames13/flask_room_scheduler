import re
from bcrypt import hashpw, gensalt, checkpw
import logging
from datetime import datetime, timedelta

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
    
#CONFLICTS CHECKING HELPER FUNCTION
def check_time_conflicts(cursor, *, teacher_id, room_id, start_date, end_date,
                         start_time, end_time, recurrence_days=None, exclude_id=None):
    """
    Checks for time conflicts across a date range or recurrence pattern.

    Args:
        cursor: SQLite cursor
        teacher_id (int): Teacher's ID
        room_id (int): Room's ID
        start_date (date): First date to check
        end_date (date): Last date to check
        start_time (str): 'HH:MM' start time
        end_time (str): 'HH:MM' end time
        recurrence_days (list[int]): Optional list of weekdays (0=Mon ... 6=Sun)
        exclude_id (int): Optional schedule ID to exclude (for updates)

    Returns:
        dict: {
            "has_conflict": bool,
            "conflicts": [
                {
                    "type": "room" | "teacher" | "both",
                    "date": "YYYY-MM-DD",
                    "room_conflicts": [...],
                    "teacher_conflicts": [...]
                }
            ]
        }
    """
    results = []
    has_conflict = False
    exclude_clause = "AND id != ?" if exclude_id else ""
    exclude_param = (exclude_id,) if exclude_id else ()

    current_date = start_date
    while current_date <= end_date:
        if recurrence_days is None or current_date.weekday() in recurrence_days:
            params_common = (current_date, end_time, start_time)

            # --- ROOM conflicts ---
            cursor.execute(f"""
                SELECT id, teacher_id, start_time, end_time
                FROM schedules
                WHERE room_id = ? AND schedule_date = ?
                  AND (start_time < ? AND end_time > ?)
                  {exclude_clause}
            """, (room_id, *params_common, *exclude_param))
            room_conflicts = [dict(row) for row in cursor.fetchall()]

            # --- TEACHER conflicts ---
            cursor.execute(f"""
                SELECT id, room_id, start_time, end_time
                FROM schedules
                WHERE teacher_id = ? AND schedule_date = ?
                  AND (start_time < ? AND end_time > ?)
                  {exclude_clause}
            """, (teacher_id, *params_common, *exclude_param))
            teacher_conflicts = [dict(row) for row in cursor.fetchall()]

            if room_conflicts or teacher_conflicts:
                has_conflict = True
                conflict_type = (
                    "both" if room_conflicts and teacher_conflicts
                    else "room" if room_conflicts
                    else "teacher"
                )
                results.append({
                    "type": conflict_type,
                    "date": current_date.isoformat(),
                    "room_conflicts": room_conflicts,
                    "teacher_conflicts": teacher_conflicts
                })

        current_date += timedelta(days=1)

    return {"has_conflict": has_conflict, "conflicts": results}
