CREATE DATABASE IF NOT EXISTS cricket_booking;
USE cricket_booking;

-- 1. Users Table
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL
);

-- 2. Matches Table
CREATE TABLE matches (
    match_id INT AUTO_INCREMENT PRIMARY KEY,
    match_title VARCHAR(150) NOT NULL,
    venue VARCHAR(100) NOT NULL,
    match_datetime DATETIME NOT NULL
);

-- 3. Stadium Stands (Tiers & Pricing)
CREATE TABLE stands (
    stand_id INT AUTO_INCREMENT PRIMARY KEY,
    stand_name VARCHAR(50) NOT NULL,
    price DECIMAL(10, 2) NOT NULL
);

-- 4. Physical Seats Layout
CREATE TABLE seats (
    seat_id INT AUTO_INCREMENT PRIMARY KEY,
    stand_id INT NOT NULL,
    row_label VARCHAR(5) NOT NULL,
    seat_number INT NOT NULL,
    FOREIGN KEY (stand_id) REFERENCES stands(stand_id),
    UNIQUE (stand_id, row_label, seat_number)
);

-- 5. Match-Specific Seat Inventory (Core Concurrency Table)
CREATE TABLE match_seats (
    match_seat_id INT AUTO_INCREMENT PRIMARY KEY,
    match_id INT NOT NULL,
    seat_id INT NOT NULL,
    status ENUM('AVAILABLE', 'HELD', 'BOOKED') DEFAULT 'AVAILABLE',
    held_by_user_id INT NULL,
    held_until DATETIME NULL,
    version INT DEFAULT 0,
    FOREIGN KEY (match_id) REFERENCES matches(match_id),
    FOREIGN KEY (seat_id) REFERENCES seats(seat_id),
    FOREIGN KEY (held_by_user_id) REFERENCES users(user_id),
    UNIQUE (match_id, seat_id)
);



-- Sample Users
INSERT INTO users (full_name, email) VALUES 
('Rahul Sharma', 'rahul@example.com'),
('Priya Patel', 'priya@example.com');

-- Sample Match
INSERT INTO matches (match_title, venue, match_datetime) VALUES 
('India vs Australia - 1st T20I', 'Rajiv Gandhi International Stadium, Hyderabad', '2026-12-30 19:00:00');

-- Sample Stands
INSERT INTO stands (stand_name, price) VALUES 
('North Pavilion', 3500.00),
('East Stand', 1200.00);

-- Sample Physical Seats (Row A, Seats 1-5 in both stands)
INSERT INTO seats (stand_id, row_label, seat_number) VALUES 
(1, 'A', 1), (1, 'A', 2), (1, 'A', 3), (1, 'A', 4), (1, 'A', 5),
(2, 'A', 1), (2, 'A', 2), (2, 'A', 3), (2, 'A', 4), (2, 'A', 5);

-- Initialize all seats as AVAILABLE for Match 1
INSERT INTO match_seats (match_id, seat_id, status)
SELECT 1, seat_id, 'AVAILABLE' FROM seats;


UPDATE match_seats
SET 
    status = 'HELD',
    held_by_user_id = 1,
    held_until = DATE_ADD(NOW(), INTERVAL 5 MINUTE),
    version = version + 1
WHERE match_id = 1 
  AND seat_id = 1
  AND (status = 'AVAILABLE' OR (status = 'HELD' AND held_until < NOW()));
-- Check ROW_COUNT() in your app: 1 = Locked successfully, 0 = Already taken!

UPDATE match_seats
SET 
    status = 'BOOKED',
    held_until = NULL,
    version = version + 1
WHERE match_id = 1 
  AND seat_id = 1
  AND status = 'HELD'
  AND held_by_user_id = 1
  AND held_until >= NOW();



UPDATE match_seats
SET 
    status = 'AVAILABLE',
    held_by_user_id = NULL,
    held_until = NULL
WHERE match_seat_id > 0
  AND status = 'HELD' 
  AND held_until < NOW();



USE cricket_booking;

-- 1. Add 2 New Stands (Total 4 Stands)
INSERT INTO stands (stand_name, price) VALUES 
('South VIP Lounge', 5000.00),
('West Stand', 1500.00);

-- 2. Add Extra Rows (Row B) to Existing Stands (IDs 1 & 2)
INSERT IGNORE INTO seats (stand_id, row_label, seat_number) VALUES 
-- North Pavilion (stand_id = 1) - Row B
(1, 'B', 1), (1, 'B', 2), (1, 'B', 3), (1, 'B', 4), (1, 'B', 5),
-- East Stand (stand_id = 2) - Row B & Row C
(2, 'B', 1), (2, 'B', 2), (2, 'B', 3), (2, 'B', 4), (2, 'B', 5),
(2, 'C', 1), (2, 'C', 2), (2, 'C', 3), (2, 'C', 4), (2, 'C', 5);

-- 3. Add Seats for South VIP Lounge (stand_id = 3) - Rows A & B
INSERT IGNORE INTO seats (stand_id, row_label, seat_number) VALUES 
(3, 'A', 1), (3, 'A', 2), (3, 'A', 3), (3, 'A', 4), (3, 'A', 5),
(3, 'B', 1), (3, 'B', 2), (3, 'B', 3), (3, 'B', 4), (3, 'B', 5);

-- 4. Add Seats for West Stand (stand_id = 4) - Rows A & B
INSERT IGNORE INTO seats (stand_id, row_label, seat_number) VALUES 
(4, 'A', 1), (4, 'A', 2), (4, 'A', 3), (4, 'A', 4), (4, 'A', 5),
(4, 'B', 1), (4, 'B', 2), (4, 'B', 3), (4, 'B', 4), (4, 'B', 5);

-- 5. Sync All New Seats into Match 1 Inventory
INSERT IGNORE INTO match_seats (match_id, seat_id, status)
SELECT 1, seat_id, 'AVAILABLE' FROM seats;




SELECT st.stand_name, st.price, COUNT(ms.seat_id) AS total_seats
FROM match_seats ms
JOIN seats s ON ms.seat_id = s.seat_id
JOIN stands st ON s.stand_id = st.stand_id
WHERE ms.match_id = 1
GROUP BY st.stand_id, st.stand_name, st.price;
