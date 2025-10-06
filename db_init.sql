-- ===========================================
-- USERS TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'teacher')),
    full_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ===========================================
-- BRANCHES TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS branches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    branch_name TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ===========================================
-- ROOMS TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    branch_id INTEGER NOT NULL,
    room_name TEXT NOT NULL,
    capacity INTEGER DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (branch_id) REFERENCES branches(id) ON DELETE CASCADE,
    UNIQUE(branch_id, room_name)
);

-- ===========================================
-- SCHEDULES TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id INTEGER NOT NULL,
    room_id INTEGER NOT NULL,
    schedule_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    title TEXT,
    description TEXT,
    created_by INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' 
        CHECK(status IN ('active', 'inactive', 'completed', 'cancelled')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (teacher_id) REFERENCES users(id),
    FOREIGN KEY (room_id) REFERENCES rooms(id),
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- ===========================================
-- SCHEDULE RECURRENCES TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS schedule_recurrences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    schedule_id INTEGER NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    recurrence_type TEXT NOT NULL CHECK(recurrence_type IN ('daily', 'weekly', 'biweekly', 'monthly', 'yearly')),
    day_of_week INTEGER CHECK(day_of_week BETWEEN 0 AND 6),  -- 0=Monday ... 6=Sunday
    FOREIGN KEY (schedule_id) REFERENCES schedules(id) ON DELETE CASCADE
);

-- ===========================================
-- SCHEDULE OCCURRENCES TABLE
-- ===========================================
CREATE TABLE IF NOT EXISTS schedule_occurrences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    schedule_id INTEGER NOT NULL,
    occurrence_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK(status IN ('active', 'cancelled', 'completed', 'rescheduled')),
    FOREIGN KEY (schedule_id) REFERENCES schedules(id) ON DELETE CASCADE,
    UNIQUE(schedule_id, occurrence_date)
);

-- ===========================================
-- INDEXES
-- ===========================================
CREATE INDEX IF NOT EXISTS idx_schedules_date_room 
    ON schedules(schedule_date, room_id);

CREATE INDEX IF NOT EXISTS idx_schedules_teacher 
    ON schedules(teacher_id);

CREATE INDEX IF NOT EXISTS idx_rooms_branch 
    ON rooms(branch_id);

CREATE INDEX IF NOT EXISTS idx_schedules_room_time 
    ON schedules(room_id, schedule_date, start_time, end_time);

CREATE INDEX IF NOT EXISTS idx_occurrences_room_date_time
ON schedule_occurrences(occurrence_date, start_time, end_time);

-- ===========================================
-- TRIGGERS FOR updated_at AUTO-UPDATE
-- ===========================================

-- Users: auto-update timestamp
CREATE TRIGGER IF NOT EXISTS trg_update_users_timestamp
BEFORE UPDATE ON users
FOR EACH ROW
BEGIN
    SET NEW.updated_at = CURRENT_TIMESTAMP;
END;

-- Branches: auto-update timestamp
CREATE TRIGGER IF NOT EXISTS trg_update_branches_timestamp
BEFORE UPDATE ON branches
FOR EACH ROW
BEGIN
    SET NEW.updated_at = CURRENT_TIMESTAMP;
END;

-- Rooms: auto-update timestamp
CREATE TRIGGER IF NOT EXISTS trg_update_rooms_timestamp
BEFORE UPDATE ON rooms
FOR EACH ROW
BEGIN
    SET NEW.updated_at = CURRENT_TIMESTAMP;
END;

-- Schedules: auto-update timestamp
CREATE TRIGGER IF NOT EXISTS trg_update_schedules_timestamp
BEFORE UPDATE ON schedules
FOR EACH ROW
BEGIN
    SET NEW.updated_at = CURRENT_TIMESTAMP;
END;

-- ===========================================
-- AUTO-DEACTIVATE TRIGGER FOR SCHEDULES
-- ===========================================
-- When a recurrence is updated or inserted,
-- automatically set its schedule to 'inactive' 
-- if the end_date has already passed.
CREATE TRIGGER IF NOT EXISTS trg_auto_inactivate_schedule
AFTER INSERT ON schedule_recurrences
FOR EACH ROW
BEGIN
    UPDATE schedules
    SET status = 'inactive',
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.schedule_id
      AND DATE(NEW.end_date) < DATE('now');
END;

-- Also handle when an existing recurrence is updated
CREATE TRIGGER IF NOT EXISTS trg_auto_inactivate_schedule_update
AFTER UPDATE ON schedule_recurrences
FOR EACH ROW
BEGIN
    UPDATE schedules
    SET status = 'inactive',
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.schedule_id
      AND DATE(NEW.end_date) < DATE('now');
END;
