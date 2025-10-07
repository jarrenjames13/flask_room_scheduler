
-- USERS TABLE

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


-- BRANCHES TABLE

CREATE TABLE IF NOT EXISTS branches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    branch_name TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

 
-- ROOMS TABLE
 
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


-- SCHEDULES TABLE

CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id INTEGER NOT NULL,
    room_id INTEGER NOT NULL,
    schedule_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    title TEXT,
    description TEXT,
    recurrence_id TEXT CHECK(recurrence_id IS NULL OR LENGTH(recurrence_id) = 36),
    recurrence_pattern TEXT CHECK(recurrence_pattern IN ('none', 'daily', 'weekly', 'monthly')),
    created_by INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' 
        CHECK(status IN ('active', 'inactive', 'completed', 'cancelled')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (room_id) REFERENCES rooms(id),
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
    
);


-- INDEXES

CREATE INDEX IF NOT EXISTS idx_schedules_date_room 
    ON schedules(schedule_date, room_id);

CREATE INDEX IF NOT EXISTS idx_schedules_teacher 
    ON schedules(teacher_id);

CREATE INDEX IF NOT EXISTS idx_rooms_branch 
    ON rooms(branch_id);

CREATE INDEX IF NOT EXISTS idx_schedules_recurrence_id 
    ON schedules(recurrence_id);


-- TRIGGERS FOR updated_at AUTO-UPDATE


-- Users
CREATE TRIGGER IF NOT EXISTS trg_update_users_timestamp
AFTER UPDATE ON users
FOR EACH ROW
WHEN NEW.updated_at = OLD.updated_at
BEGIN
    UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Branches
CREATE TRIGGER IF NOT EXISTS trg_update_branches_timestamp
AFTER UPDATE ON branches
FOR EACH ROW
WHEN NEW.updated_at = OLD.updated_at
BEGIN
    UPDATE branches SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Rooms
CREATE TRIGGER IF NOT EXISTS trg_update_rooms_timestamp
AFTER UPDATE ON rooms
FOR EACH ROW
WHEN NEW.updated_at = OLD.updated_at
BEGIN
    UPDATE rooms SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Schedules
CREATE TRIGGER IF NOT EXISTS trg_update_schedules_timestamp
AFTER UPDATE ON schedules
FOR EACH ROW
WHEN NEW.updated_at = OLD.updated_at
BEGIN
    UPDATE schedules SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;


-- TRIGGER: DEFAULT RECURRENCE PATTERN

CREATE TRIGGER IF NOT EXISTS trg_default_recurrence_pattern
AFTER INSERT ON schedules
FOR EACH ROW
WHEN NEW.recurrence_pattern IS NULL
BEGIN
    UPDATE schedules
    SET recurrence_pattern = 'none'
    WHERE id = NEW.id;
END;
