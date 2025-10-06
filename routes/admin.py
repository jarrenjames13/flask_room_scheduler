from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash
from init_db import get_db
from utils import validate_email, validate_password, hash_password, validate_status, verify_password, logger
import sqlite3

admin = Blueprint('admin', __name__)

# =========================
# USER MANAGEMENT ENDPOINTS
# =========================

# GET all users
@admin.route('/users', methods=['GET'])
def get_users():
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute('''
            SELECT id, email, role, full_name, status, created_at, updated_at 
            FROM users 
            ORDER BY created_at ASC
        ''')
        users = []
        for row in cursor.fetchall():
            users.append({
                'id': row['id'],
                'email': row['email'],
                'role': row['role'],
                'full_name': row['full_name'],
                'status': row['status'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at']
            })
        
        logger.info(f"Fetched {len(users)} users from database")
        return jsonify({
            'success': True,
            'data': users,
            'count': len(users),
            'message': 'Users retrieved successfully'
        }), 200
    except Exception as e:
        logger.error(f"Error fetching users: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Error fetching users'
        }), 500


# CREATE new user
@admin.route('/users/create', methods=['POST'])
def create_user():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'No input data provided'}), 400

        email = data.get('email', '').strip()
        password = data.get('password', '')
        role = data.get('role', '').strip().lower()
        full_name = data.get('full_name', '').strip()
        status = data.get('status', 'active').strip().lower()

        # validations
        is_valid_email, error_msg = validate_email(email)
        if not is_valid_email:
            return jsonify({'success': False, 'message': error_msg}), 400

        is_valid_password, error_msg = validate_password(password)
        if not is_valid_password:
            return jsonify({'success': False, 'message': error_msg}), 400

        is_valid_status, error_msg = validate_status(status)
        if not is_valid_status:
            return jsonify({'success': False, 'message': error_msg}), 400

        hashed_password = hash_password(password)

        db = get_db()
        cursor = db.cursor()

        # check if email exists
        cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
        if cursor.fetchone():
            return jsonify({'success': False, 'message': 'Email already exists'}), 400

        # insert new user
        cursor.execute('''
            INSERT INTO users (email, password, role, full_name, status) 
            VALUES (?, ?, ?, ?, ?)
        ''', (email, hashed_password, role, full_name, status))
        user_id = cursor.lastrowid
        db.commit()

        # fetch created user
        cursor.execute('''
            SELECT id, email, role, full_name, status, created_at, updated_at 
            FROM users WHERE id = ?
        ''', (user_id,))
        row = cursor.fetchone()
        user = dict(row) if row else {}

        logger.info(f"Created new user with ID {user_id}")
        return jsonify({
            'success': True,
            'data': user,
            'message': 'User created successfully'
        }), 201

    except sqlite3.IntegrityError as e:
        logger.error(f"Integrity error creating user: {str(e)}")
        return jsonify({'success': False, 'message': 'Database integrity error'}), 400
    except Exception as e:
        logger.error(f"Error creating user: {str(e)}")
        return jsonify({'success': False, 'message': 'Error creating user'}), 500


# UPDATE user
@admin.route('/users/update/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'No input data provided'}), 400

        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT id FROM users WHERE id = ?', (user_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'User not found'}), 404

        update_fields, params = [], []

        # email
        if 'email' in data:
            email = data['email'].strip()
            is_valid_email, error_msg = validate_email(email)
            if not is_valid_email:
                return jsonify({'success': False, 'message': error_msg}), 400
            cursor.execute('SELECT id FROM users WHERE email = ? AND id != ?', (email, user_id))
            if cursor.fetchone():
                return jsonify({'success': False, 'message': 'Email already exists for another user'}), 400
            update_fields.append('email = ?')
            params.append(email)

        # password
        if 'password' in data:
            password = data['password']
            is_valid_password, error_msg = validate_password(password)
            if not is_valid_password:
                return jsonify({'success': False, 'message': error_msg}), 400
            hashed_password = hash_password(password)
            update_fields.append('password = ?')
            params.append(hashed_password)

        # role
        if 'role' in data:
            role = data['role'].strip().lower()
            update_fields.append('role = ?')
            params.append(role)

        # full_name
        if 'full_name' in data:
            full_name = data['full_name'].strip()
            update_fields.append('full_name = ?')
            params.append(full_name)

        # status
        if 'status' in data:
            status = data['status'].strip().lower()
            is_valid_status, error_msg = validate_status(status)
            if not is_valid_status:
                return jsonify({'success': False, 'message': error_msg}), 400
            update_fields.append('status = ?')
            params.append(status)

        if not update_fields:
            return jsonify({'success': False, 'message': 'No valid fields provided for update'}), 400

        update_fields.append('updated_at = CURRENT_TIMESTAMP')
        query = f"UPDATE users SET {', '.join(update_fields)} WHERE id = ?"
        params.append(user_id)
        cursor.execute(query, params)
        db.commit()

        # fetch updated user
        cursor.execute('''
            SELECT id, email, role, full_name, status, created_at, updated_at 
            FROM users WHERE id = ?
        ''', (user_id,))
        row = cursor.fetchone()
        user = dict(row) if row else {}

        logger.info(f"Updated user with ID {user_id}")
        return jsonify({'success': True, 'data': user, 'message': 'User updated successfully'}), 200

    except sqlite3.IntegrityError as e:
        logger.error(f"Integrity error updating user: {str(e)}")
        return jsonify({'success': False, 'message': 'Database integrity error'}), 400
    except Exception as e:
        logger.error(f"Error updating user: {str(e)}")
        return jsonify({'success': False, 'message': 'Error updating user'}), 500


# DELETE user
@admin.route('/users/delete/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    try:
        db = get_db()
        cursor = db.cursor()

        # check if user exists
        cursor.execute('SELECT id, email FROM users WHERE id = ?', (user_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({'success': False, 'message': 'User not found'}), 404

        email = row['email']

        # delete user
        cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
        db.commit()

        logger.info(f"Deleted user with ID {user_id} and email {email}")
        return jsonify({
            'success': True,
            'data': {'id': user_id, 'email': email},
            'message': f'User with email {email} deleted successfully'
        }), 200

    except Exception as e:
        logger.error(f"Error deleting user: {str(e)}")
        return jsonify({'success': False, 'message': 'Error deleting user'}), 500

#update status only
@admin.route('/users/status/<int:user_id>', methods=['PATCH'])
def update_user_status(user_id):
    try:
        db = get_db()
        cursor = db.cursor()

        # check if user exists
        cursor.execute('SELECT id FROM users WHERE id = ?', (user_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'User not found'}), 404

        data = request.get_json()
        status = data.get('status')
        if status not in ['active', 'inactive']:
            return jsonify({'success': False, 'message': 'Invalid status'}), 400

        # update user status
        cursor.execute('UPDATE users SET status = ? WHERE id = ?', (status, user_id))
        db.commit()

        logger.info(f"Updated status for user with ID {user_id} to {status}")
        #fetch updated user
        cursor.execute('''
            SELECT id, email, role, full_name, status, created_at, updated_at 
            FROM users WHERE id = ?
        ''', (user_id,))
        row = cursor.fetchone()
        user = dict(row) if row else {}

        logger.info(f"Updated status for user with ID {user_id} to {status}")
        return jsonify({'success': True, 
                        'data': user, 
                        'message': 'User status updated successfully'
                        }), 200

    except Exception as e:
        logger.error(f"Error updating user status: {str(e)}")
        return jsonify({'success': False, 'message': 'Error updating user status'}), 500
    
#BRANCH MANAGEMENT ENDPOINTS
    
#GET ALL BRANCHES
@admin.route('/branches', methods=['GET'])
def get_branches():
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute('''
                       SELECT id, branch_name, status, created_at, updated_at 
                       FROM branches
                       ORDER BY created_at ASC
                       ''')
        branches = []
        for row in cursor.fetchall():
            branches.append({
                'id': row['id'],
                'branch_name': row['branch_name'],
                'status': row['status'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at']
            })
        
        logger.info(f"Fetched {len(branches)} branches from database")
        return jsonify({
            'success': True,
            'data': branches,
            'count': len(branches),
            'message': 'Branches retrieved successfully'
        }), 200
    except Exception as e:
        logger.error(f"Error fetching branches: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Internal server error'
        }), 500
        
#CREATE BRANCH
@admin.route('/branches/create', methods=['POST'])
def create_branch():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'No input data provided'}), 400
        branch_name = data.get('branch_name', '').strip()
        status = data.get('status', 'active').strip().lower()   
        #validations
        if not branch_name:
            return jsonify({'success': False, 'message': 'Branch name is required'}), 400
        if status not in ['active', 'inactive']:
            return jsonify({'success': False, 'message': 'Invalid status'}), 400
        db = get_db()
        cursor = db.cursor()
        #check if branch exists
        cursor.execute('SELECT id FROM branches WHERE branch_name = ?', (branch_name,))
        if cursor.fetchone():
            return jsonify({'success': False, 'message': 'Branch name already exists'}), 400
        #insert new branch
        cursor.execute('''
                       INSERT INTO branches (branch_name, status) 
                       VALUES (?, ?)
                       ''', (branch_name, status))
        db.commit()
        logger.info(f"Created new branch: {branch_name}")
        return jsonify({'success': True, 'message': 'Branch created successfully'}), 201
    except Exception as e:
        logger.error(f"Error creating branch: {str(e)}")
        return jsonify({'success': False, 'message': 'Error creating branch'}), 500
    
#UPDATE BRANCH
@admin.route('/branches/update/<int:branch_id>', methods=['PUT'])
def update_branch(branch_id):
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'No input data provided'}), 400
        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT id FROM branches WHERE id = ?', (branch_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'Branch not found'}), 404
        update_fields, params = [], []
        # branch_name
        if 'branch_name' in data:
            branch_name = data['branch_name'].strip()
            if not branch_name:
                return jsonify({'success': False, 'message': 'Branch name cannot be empty'}), 400
            cursor.execute('SELECT id FROM branches WHERE branch_name = ? AND id != ?', (branch_name, branch_id))
            if cursor.fetchone():
                return jsonify({'success': False, 'message': 'Branch name already exists for another branch'}), 400
            update_fields.append('branch_name = ?')
            params.append(branch_name)
            if not update_fields:
                return jsonify({'success': False, 'message': 'No valid fields provided for update'}), 400
        update_fields.append('updated_at = CURRENT_TIMESTAMP')
        query = f"UPDATE branches SET {', '.join(update_fields)} WHERE id = ?"
        params.append(branch_id)
        cursor.execute(query, params)
        db.commit()
        #fetch updated branch
        cursor.execute('''
                       SELECT id, branch_name, status, created_at, updated_at 
                       FROM branches WHERE id = ?
                       ''', (branch_id,))
        row = cursor.fetchone()
        branch = dict(row) if row else {}
        logger.info(f"Updated branch with ID {branch_id}")
        if not row:
            return jsonify({'success': False, 'message': 'Branch not found'}), 404
        return jsonify({'success': True, 
                        'data': branch,
                        'message': 'Branch updated successfully'
                        }), 200
    except Exception as e:
        logger.error(f"Error updating branch: {str(e)}")
        return jsonify({'success': False, 'message': 'Error updating branch'}), 500
#CHANGE BRANCH STATUS
@admin.route('/branches/status/<int:branch_id>', methods=['PATCH'])
def update_branch_status(branch_id):
    try:
        db=get_db()
        cursor=db.cursor()
        #check if branch exists
        cursor.execute('SELECT id FROM branches WHERE id = ?', (branch_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'Branch not found'}), 404
        data = request.get_json()
        status = data.get('status')
        if status not in ['active', 'inactive']:
            return jsonify({'success': False, 'message': 'Invalid status'}), 400
        #update branch status
        cursor.execute('UPDATE branches SET status = ? WHERE id = ?', (status, branch_id))
        db.commit()
        logger.info(f"Updated status for branch with ID {branch_id} to {status}")
        #fetch updated branch
        cursor.execute('''
                       SELECT id, branch_name, status, created_at, updated_at 
                       FROM branches WHERE id = ?
                       ''', (branch_id,))
        row = cursor.fetchone()
        branch = dict(row) if row else {}
        return jsonify({'success': True, 
                        'data': branch,
                        'message': 'Branch status updated successfully'
                        }), 200
    except Exception as e:
        logger.error(f"Error updating branch status: {str(e)}")
        return jsonify({'success': False, 'message': 'Error updating branch status'}), 500
    
#DELETE BRANCH
@admin.route('/branches/delete/<int:branch_id>', methods=['DELETE'])
def delete_branch(branch_id):
    try:
        db = get_db()
        cursor= db.cursor()
        #check if branch exists
        cursor.execute('SELECT id, branch_name FROM branches WHERE id = ?', (branch_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({'success': False, 'message': 'Branch not found'}), 404
        branch_name = row['branch_name']
        #delete branch
        cursor.execute('DELETE FROM branches WHERE id = ?', (branch_id,))
        db.commit()
        logger.info(f"Deleted branch with ID {branch_id} and name {branch_name}")
        return jsonify({'success': True, 'message': 'Branch deleted successfully'}), 200
    except Exception as e:
        logger.error(f"Error deleting branch: {str(e)}")
        return jsonify({'success': False, 'message': 'Error deleting branch'}), 500

#ROOM MANAGEMENT ENDPOINT

#GET ALL ROOMS
@admin.route('/rooms', methods=['GET'])
def get_all_rooms():
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute('''
                       SELECT id, room_name, capacity, branch_id, status, created_at, updated_at
                       FROM rooms
                       ''')
        rows = cursor.fetchall()
        rooms = [dict(row) for row in rows] if rows else []
        return jsonify({'success': True, 'data': rooms}), 200
    except Exception as e:
        logger.error(f"Error fetching rooms: {str(e)}")
        return jsonify({'success': False, 'message': 'Error fetching rooms'}), 500

#CREATE ROOM
@admin.route('/rooms/create', methods=['POST'])
def create_room():
    try:
        db = get_db()
        cursor = db.cursor()
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'No input data provided'}), 400
        
        room_name = data.get('room_name', '').strip()
        branch_id = data.get('branch_id')
        capacity = data.get('capacity')
        status = data.get('status', 'active').strip().lower()
        if not room_name:
            return jsonify({'success': False, 'message': 'Room name is required'}), 400
        if not branch_id or not isinstance(branch_id, int):
            return jsonify({'success': False, 'message': 'Valid branch_id is required'}), 400
        if not capacity or not isinstance(capacity, int) or capacity <= 0:
            return jsonify({'success': False, 'message': 'Valid capacity is required'}), 400
        #check if branch exists
        cursor.execute('SELECT id FROM branches WHERE id = ?', (branch_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'Branch not found'}), 404
        #create room
        cursor.execute('INSERT INTO rooms (room_name, branch_id, capacity, status) VALUES (?, ?, ?, ?)',
                       (room_name, branch_id, capacity, status))
        db.commit()
        logger.info(f"Created room: {room_name} in branch ID {branch_id}")
        return jsonify({'success': True, 'message': 'Room created successfully'}), 201
    
    except Exception as e:
        logger.error(f"Error creating room: {str(e)}")
        return jsonify({'success': False, 'message': 'Error creating room'}), 500
    
#UPDATE ROOM
@admin.route('/rooms/update/<int:room_id>', methods=['PUT'])
def update_room(room_id):
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'No input data provided'}), 400
        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT id FROM rooms WHERE id = ?', (room_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'Room not found'}), 404
        update_fields, params = [], []
        # room_name
        if 'room_name' in data:
            room_name = data['room_name'].strip()
            if not room_name:
                return jsonify({'success': False, 'message': 'Room name cannot be empty'}), 400
            update_fields.append('room_name = ?')
            params.append(room_name)
        # status
        if 'status' in data:
            status = data['status'].strip().lower()
            if status not in ['active', 'inactive']:
                return jsonify({'success': False, 'message': 'Invalid status'}), 400
            update_fields.append('status = ?')
            params.append(status)
        if not update_fields:
            return jsonify({'success': False, 'message': 'No valid fields to update'}), 400
        params.append(room_id)
        cursor.execute(f'UPDATE rooms SET {", ".join(update_fields)} WHERE id = ?', params)
        db.commit()
        logger.info(f"Updated room ID {room_id}: {data}")
        return jsonify({'success': True, 'message': 'Room updated successfully'}), 200
    except Exception as e:
        logger.error(f"Error updating room: {str(e)}")
        return jsonify({'success': False, 'message': 'Error updating room'}), 500
    
#CHANGE ROOM STATUS
@admin.route('/rooms/status/<int:room_id>', methods=['PATCH'])
def update_room_status(room_id):
    try:
        db = get_db()
        cursor = db.cursor()
        #check if room exists
        cursor.execute('SELECT id FROM rooms WHERE id = ?', (room_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'Room not found'}), 404
        data = request.get_json()
        status = data.get('status')
        if status not in ['active', 'inactive']:
            return jsonify({'success': False, 'message': 'Invalid status'}), 400
        #update room status
        cursor.execute('UPDATE rooms SET status = ? WHERE id = ?', (status, room_id))
        db.commit()
        logger.info(f"Updated status for room with ID {room_id} to {status}")
        #fetch updated room
        cursor.execute('''
                       SELECT id, room_name, status, created_at, updated_at
                       FROM rooms WHERE id = ?
                       ''', (room_id,))
        row = cursor.fetchone()
        room = dict(row) if row else {}
        return jsonify({'success': True, 
                        'data': room,
                        'message': 'Room status updated successfully'
                        }), 200
    
    except Exception as e:
        logger.error(f"Error updating room status: {str(e)}")
        return jsonify({'success': False, 'message': 'Error updating room status'}), 500
    
    #DELETE ROOM
@admin.route('/rooms/delete/<int:room_id>', methods=['DELETE'])
def delete_room(room_id):
    try:
        db = get_db()
        cursor= db.cursor()
        #check if room exists
        cursor.execute('SELECT id, room_name FROM rooms WHERE id = ?', (room_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({'success': False, 'message': 'Room not found'}), 404
        room_name = row['room_name']
        #delete room
        cursor.execute('DELETE FROM rooms WHERE id = ?', (room_id,))
        db.commit()
        logger.info(f"Deleted room with ID {room_id} and name {room_name}")
        return jsonify({'success': True, 'message': 'Room deleted successfully'}), 200
    except Exception as e:
        logger.error(f"Error deleting room: {str(e)}")
        return jsonify({'success': False, 'message': 'Error deleting room'}), 500

#SCHEDULE MANAGEMENT ENDPOINTS

#GET ALL SCHEDULES with optional filters
# GET all schedules with optional filters
@admin.route('/schedules', methods=['GET'])
def get_schedules():
    try:
        # ---  Extract Query Parameters ---
        teacher_id = request.args.get('teacher_id', type=int)
        room_id = request.args.get('room_id', type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        # ---  Base Query ---
        query = '''
            SELECT 
                s.*, 
                u.full_name AS teacher_name, 
                r.room_name,
                b.branch_name
            FROM schedules s
            JOIN users u ON s.teacher_id = u.id
            JOIN rooms r ON s.room_id = r.id
            JOIN branches b ON r.branch_id = b.id
            WHERE 1=1
        '''
        query_params = []

        # ---  Dynamic Filters ---
        if teacher_id:
            query += " AND s.teacher_id = ?"
            query_params.append(teacher_id)

        if room_id:
            query += " AND s.room_id = ?"
            query_params.append(room_id)

        if start_date:
            query += " AND s.schedule_date >= ?"
            query_params.append(start_date)

        if end_date:
            query += " AND s.schedule_date <= ?"
            query_params.append(end_date)

        query += " ORDER BY s.schedule_date DESC, s.start_time ASC"

        # --- 4️⃣ Execute Main Query ---
        db = get_db()
        cursor = db.cursor()
        cursor.execute(query, query_params)
        schedules_data = cursor.fetchall()

        if not schedules_data:
            return jsonify({'success': True, 'data': [], 'count': 0}), 200

        # --- 5️⃣ Fetch Recurrence Data in One Query (Optimized) ---
        schedule_ids = [row['id'] for row in schedules_data]
        recurrence_map = {}

        if schedule_ids:
            placeholder = ','.join(['?'] * len(schedule_ids))
            cursor.execute(
                f"SELECT * FROM schedule_recurrences WHERE schedule_id IN ({placeholder})",
                schedule_ids
            )
            recurrences = cursor.fetchall()
            recurrence_map = {r['schedule_id']: dict(r) for r in recurrences}

        # --- 6️⃣ Combine Results ---
        schedules = []
        for schedule in schedules_data:
            s = dict(schedule)
            if s['id'] in recurrence_map:
                s['recurrence'] = recurrence_map[s['id']]
            schedules.append(s)

        # --- 7️⃣ Return JSON Response ---
        return jsonify({
            'success': True,
            'data': schedules,
            'count': len(schedules)
        }), 200

    except Exception as e:
        logger.error(f"Error fetching schedules: {e}")
        return jsonify({'success': False, 'message': 'Error fetching schedules'}), 500
    
#CHECK CONFLICTS
from datetime import datetime, timedelta

@admin.route('/schedules/check-conflicts', methods=['POST'])
def check_schedule_conflicts():
    try:
        data = request.get_json()
        schedule_id = data.get('schedule_id')  # None for new schedules
        teacher_id = data.get('teacher_id')
        room_id = data.get('room_id')
        schedule_date = data.get('schedule_date')
        start_time = data.get('start_time')
        end_time = data.get('end_time')
        recurrence = data.get('recurrence')

        #  Validate required fields
        if not all([teacher_id, room_id, schedule_date, start_time, end_time]):
            return jsonify({'success': False, 'message': 'Missing required fields'}), 400

        db = get_db()
        cursor = db.cursor()
        conflicts = []

        #  Base conflict check query
        base_query = '''
            SELECT s.id, s.title, s.teacher_id, s.room_id,
                   u.full_name AS teacher_name, r.room_name,
                   s.schedule_date, s.start_time, s.end_time
            FROM schedules s
            JOIN users u ON s.teacher_id = u.id
            JOIN rooms r ON s.room_id = r.id
            WHERE s.schedule_date IN ({})
              AND ((s.start_time < ? AND s.end_time > ?) OR 
                   (s.start_time >= ? AND s.start_time < ?) OR
                   (s.end_time > ? AND s.end_time <= ?))
              AND (s.teacher_id = ? OR s.room_id = ?)
        '''

        #  Generate all dates to check (single or recurring)
        dates_to_check = [schedule_date]

        if recurrence and recurrence.get('type') == 'weekly':
            days = recurrence.get('days_of_week', [])
            rec_start = recurrence.get('start_date') or schedule_date
            rec_end = recurrence.get('end_date') or schedule_date

            def generate_recurrence_dates(start, end, days):
                start = datetime.strptime(start, "%Y-%m-%d")
                end = datetime.strptime(end, "%Y-%m-%d")
                days = [d.lower() for d in days]
                day_map = {
                    "monday": 0, "tuesday": 1, "wednesday": 2,
                    "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6
                }
                day_nums = [day_map[d] for d in days if d in day_map]
                all_dates = []
                current = start
                while current <= end:
                    if current.weekday() in day_nums:
                        all_dates.append(current.strftime("%Y-%m-%d"))
                    current += timedelta(days=1)
                return all_dates

            recurrence_dates = generate_recurrence_dates(rec_start, rec_end, days)
            # Combine and remove duplicates
            dates_to_check = list(set(dates_to_check + recurrence_dates))

        #  Build placeholders dynamically for SQL IN clause
        placeholders = ','.join(['?'] * len(dates_to_check))
        query = base_query.format(placeholders)

        params = (
            *dates_to_check,
            end_time, start_time, start_time, end_time, start_time, end_time,
            teacher_id, room_id
        )

        #  Exclude the current schedule if it's an update
        if schedule_id:
            query += " AND s.id != ?"
            params = (*params, schedule_id)

        cursor.execute(query, params)
        conflicts_data = cursor.fetchall()

        #  Process and label conflicts
        for conflict in conflicts_data:
            c = dict(conflict)
            c['conflict_type'] = []
            if c['teacher_id'] == teacher_id:
                c['conflict_type'].append('teacher')
            if c['room_id'] == room_id:
                c['conflict_type'].append('room')

            # Tag recurrence date if it belongs to recurrence pattern
            if c['schedule_date'] != schedule_date:
                c['recurrence_date'] = c['schedule_date']

            conflicts.append(c)

        #  Final response
        return jsonify({
            'success': True,
            'has_conflicts': len(conflicts) > 0,
            'conflicts': conflicts
        }), 200

    except Exception as e:
        logger.error(f"Error checking schedule conflicts: {str(e)}")
        return jsonify({'success': False, 'message': 'Error checking conflicts'}), 500

#CREATE NEW SCHEDULE
from datetime import datetime, timedelta

@admin.route('/schedules/create', methods=['POST'])
def create_schedule():
    try:
        data = request.get_json()

        #  Required fields validation
        required_fields = ['teacher_id', 'room_id', 'schedule_date', 'start_time', 'end_time', 'title']
        missing = [f for f in required_fields if f not in data]
        if missing:
            return jsonify({'success': False, 'message': f'Missing required fields: {", ".join(missing)}'}), 400

        teacher_id = data['teacher_id']
        room_id = data['room_id']
        schedule_date = data['schedule_date']
        start_time = data['start_time']
        end_time = data['end_time']
        title = data['title']
        description = data.get('description', '')
        created_by = data.get('created_by')
        status = data.get('status', 'active')
        recurrence = data.get('recurrence', {})

        db = get_db()
        cursor = db.cursor()

        #  Begin transaction
        db.execute("BEGIN")

        # --- Step 1: Insert main schedule ---
        cursor.execute('''
            INSERT INTO schedules (
                teacher_id, room_id, schedule_date, start_time, end_time,
                title, description, created_by, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (teacher_id, room_id, schedule_date, start_time, end_time,
              title, description, created_by, status))

        schedule_id = cursor.lastrowid

        # --- Step 2: Handle recurrence if provided ---
        rec_type = recurrence.get('type', 'none')
        if rec_type != 'none':
            start_date = recurrence.get('start_date', schedule_date)
            end_date = recurrence.get('end_date', schedule_date)

            # Insert recurrence metadata
            cursor.execute('''
                INSERT INTO schedule_recurrences (schedule_id, start_date, end_date, recurrence_type)
                VALUES (?, ?, ?, ?)
            ''', (schedule_id, start_date, end_date, rec_type))

            # Generate occurrences
            occurrences = generate_occurrences(schedule_id, rec_type, start_date, end_date, start_time, end_time)

            # Bulk insert occurrences
            cursor.executemany('''
                INSERT OR IGNORE INTO schedule_occurrences
                (schedule_id, occurrence_date, start_time, end_time, status)
                VALUES (?, ?, ?, ?, 'active')
            ''', occurrences)

        #  Commit everything
        db.commit()

        return jsonify({
            'success': True,
            'data': {'id': schedule_id},
            'message': 'Schedule created successfully'
        }), 201

    except Exception as e:
        db.execute("ROLLBACK")
        logger.error(f"Error creating schedule: {str(e)}")
        return jsonify({'success': False, 'message': f'Error creating schedule: {str(e)}'}), 500


def generate_occurrences(schedule_id, rec_type, start_date, end_date, start_time, end_time):
    """
    Generate (schedule_id, occurrence_date, start_time, end_time) tuples
    for bulk insert depending on recurrence type.
    """
    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
    occurrences = []

    if rec_type == 'daily':
        current = start_dt
        while current <= end_dt:
            occurrences.append((schedule_id, current.strftime("%Y-%m-%d"), start_time, end_time))
            current += timedelta(days=1)

    elif rec_type == 'weekly':
        # Repeat every 7 days starting from the same weekday
        current = start_dt
        original_weekday = start_dt.weekday()
        # move to the first date matching the original weekday
        while current.weekday() != original_weekday:
            current += timedelta(days=1)
        while current <= end_dt:
            occurrences.append((schedule_id, current.strftime("%Y-%m-%d"), start_time, end_time))
            current += timedelta(days=7)
    elif rec_type == 'biweekly':
        # Repeat every 14 days starting from the same weekday
        current = start_dt
        original_weekday = start_dt.weekday()
        # move to the first date matching the original weekday
        while current.weekday() != original_weekday:
            current += timedelta(days=1)
        while current <= end_dt:
            occurrences.append((schedule_id, current.strftime("%Y-%m-%d"), start_time, end_time))
            current += timedelta(days=14)
    # You can extend easily here:
    # elif rec_type == 'monthly': ...

    return occurrences

#UPDATE SCHEDULE
@admin.route('/schedules/update/<int:schedule_id>', methods=['PUT'])
def update_schedule(schedule_id):
    try:
        data = request.get_json()
        db = get_db()
        cursor = db.cursor()

        #  Validate schedule existence
        cursor.execute('SELECT id FROM schedules WHERE id = ?', (schedule_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'Schedule not found'}), 404

        db.execute("BEGIN TRANSACTION")

        try:
            #  Define allowed fields and build dynamic query
            allowed_fields = [
                'teacher_id', 'room_id', 'schedule_date',
                'start_time', 'end_time', 'title', 'description', 'status'
            ]

            update_fields = [f"{key} = ?" for key in allowed_fields if key in data]
            params = [data[key] for key in allowed_fields if key in data]

            if update_fields:
                query = f"UPDATE schedules SET {', '.join(update_fields)} WHERE id = ?"
                params.append(schedule_id)
                cursor.execute(query, params)

            #  Handle recurrence logic
            recurrence = data.get('recurrence')
            if recurrence:
                cursor.execute('DELETE FROM schedule_recurrences WHERE schedule_id = ?', (schedule_id,))
                cursor.execute('''
                    DELETE FROM schedule_occurrences
                    WHERE schedule_id = ? AND occurrence_date >= CURRENT_DATE
                ''', (schedule_id,))

                rec_type = recurrence.get('type')
                if rec_type and rec_type.lower() != 'none':
                    start_date = recurrence.get('start_date', data.get('schedule_date'))
                    end_date = recurrence.get('end_date')

                    if not start_date or not end_date:
                        raise ValueError("Recurrence must include start_date and end_date")

                    day_of_week = None
                    if rec_type == 'weekly':
                        from datetime import datetime
                        schedule_dt = datetime.strptime(start_date, '%Y-%m-%d')
                        day_of_week = schedule_dt.weekday()

                    cursor.execute('''
                        INSERT INTO schedule_recurrences (schedule_id, start_date, end_date, day_of_week)
                        VALUES (?, ?, ?, ?)
                    ''', (schedule_id, start_date, end_date, day_of_week))

                    generate_occurrences(schedule_id, recurrence)

            db.commit()
            return jsonify({'success': True, 'message': 'Schedule updated successfully'}), 200

        except Exception as e:
            db.execute("ROLLBACK")
            logger.error(f"Transaction error updating schedule: {str(e)}")
            return jsonify({'success': False, 'message': f'Error updating schedule: {str(e)}'}), 500

    except Exception as e:
        logger.error(f"Error updating schedule: {str(e)}")
        return jsonify({'success': False, 'message': 'Error updating schedule'}), 500

# Delete schedule
@admin.route('/schedules/delete/<int:schedule_id>', methods=['DELETE'])
def delete_schedule(schedule_id):
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Check if schedule exists
        cursor.execute('SELECT id FROM schedules WHERE id = ?', (schedule_id,))
        if not cursor.fetchone():
            return jsonify({'success': False, 'message': 'Schedule not found'}), 404
        
        # Start transaction
        db.execute("BEGIN TRANSACTION")
        
        try:
            # Delete recurrences and occurrences first (due to foreign key constraints)
            cursor.execute('DELETE FROM schedule_recurrences WHERE schedule_id = ?', (schedule_id,))
            cursor.execute('DELETE FROM schedule_occurrences WHERE schedule_id = ?', (schedule_id,))
            
            # Delete the schedule
            cursor.execute('DELETE FROM schedules WHERE id = ?', (schedule_id,))
            
            # Commit the transaction
            db.commit()
            
            return jsonify({
                'success': True,
                'message': 'Schedule deleted successfully'
            }), 200
            
        except Exception as e:
            # Rollback on error
            db.execute("ROLLBACK")
            logger.error(f"Transaction error deleting schedule: {str(e)}")
            return jsonify({'success': False, 'message': f'Error deleting schedule: {str(e)}'}), 500
        
    except Exception as e:
        logger.error(f"Error deleting schedule: {str(e)}")
        return jsonify({'success': False, 'message': 'Error deleting schedule'}), 500