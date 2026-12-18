-- RideEasy database for MySQL Workbench.
-- In Workbench: File > Open SQL Script > pick this file > click the lightning bolt (Execute).
CREATE DATABASE IF NOT EXISTS rideeasy CHARACTER SET utf8mb4;
USE rideeasy;

CREATE TABLE IF NOT EXISTS users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  role          VARCHAR(20)  NOT NULL,      -- 'customer' or 'driver' (the admin login is in admin_controller.py)
  name          VARCHAR(120) NOT NULL,
  email         VARCHAR(190) NOT NULL UNIQUE,
  phone         VARCHAR(40),
  address       VARCHAR(255),
  pw            VARCHAR(255) NOT NULL,      -- hashed password
  vehicle_model VARCHAR(80)  NULL,          -- driver only
  vehicle_plate VARCHAR(30)  NULL,          -- driver only
  vehicle_type  VARCHAR(30)  NULL,          -- Sedan / Hatchback / SUV / Van
  vehicle_color VARCHAR(30)  NULL,
  license_no    VARCHAR(40)  NULL
);

CREATE TABLE IF NOT EXISTS bookings (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT NOT NULL,
  pickup      VARCHAR(255) NOT NULL,
  dropoff     VARCHAR(255) NOT NULL,
  date        VARCHAR(10)  NOT NULL,        -- YYYY-MM-DD
  time        VARCHAR(5)   NOT NULL,        -- HH:MM
  driver_id   INT NULL,
  status      VARCHAR(20) DEFAULT 'Pending',
  FOREIGN KEY (customer_id) REFERENCES users(id),
  FOREIGN KEY (driver_id)   REFERENCES users(id)
);

-- ALREADY HAVE AN OLD rideeasy DATABASE? The app adds the vehicle columns by itself when it starts.
-- To add them by hand instead, run these once:
-- ALTER TABLE users ADD COLUMN vehicle_model VARCHAR(80) NULL;
-- ALTER TABLE users ADD COLUMN vehicle_plate VARCHAR(30) NULL;
-- ALTER TABLE users ADD COLUMN vehicle_type  VARCHAR(30) NULL;
-- ALTER TABLE users ADD COLUMN vehicle_color VARCHAR(30) NULL;
-- ALTER TABLE users ADD COLUMN license_no    VARCHAR(40) NULL;

-- Handy checks:
-- SELECT * FROM users;
-- SELECT name, vehicle_model, vehicle_plate, vehicle_type, vehicle_color, license_no FROM users WHERE role='driver';