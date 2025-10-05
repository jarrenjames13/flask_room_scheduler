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
                       SELECT id, room_name, status, created_at, updated_at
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