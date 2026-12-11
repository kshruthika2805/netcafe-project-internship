CREATE DATABASE IF NOT EXISTS shruthika_netcafe
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE shruthika_netcafe;

CREATE TABLE IF NOT EXISTS admin (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(80) NOT NULL UNIQUE,
  name VARCHAR(120) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS customers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  mobile CHAR(10) NOT NULL UNIQUE,
  email VARCHAR(254) NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS service_categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE,
  icon VARCHAR(60) NOT NULL DEFAULT 'bi-grid',
  description VARCHAR(255) NOT NULL,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS services (
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  name VARCHAR(150) NOT NULL,
  description VARCHAR(500) NULL,
  price DECIMAL(10,2) NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_services_category FOREIGN KEY (category_id)
    REFERENCES service_categories(id) ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_services_active (is_active, category_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS service_requests (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  request_code CHAR(13) NOT NULL UNIQUE,
  customer_id INT NOT NULL,
  service_id INT NOT NULL,
  customer_notes VARCHAR(1000) NULL,
  status ENUM('Submitted','Pending','Processing','Completed','Rejected')
    NOT NULL DEFAULT 'Submitted',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_requests_customer FOREIGN KEY (customer_id)
    REFERENCES customers(id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_requests_service FOREIGN KEY (service_id)
    REFERENCES services(id) ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_requests_customer_created (customer_id, created_at),
  INDEX idx_requests_status (status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  request_id BIGINT NOT NULL UNIQUE,
  amount DECIMAL(10,2) NOT NULL,
  payment_method ENUM('Cash','UPI','Card','Bank Transfer') NOT NULL,
  status ENUM('Pending','Paid','Failed','Refunded') NOT NULL DEFAULT 'Pending',
  paid_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_payments_request FOREIGN KEY (request_id)
    REFERENCES service_requests(id) ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_payments_status_paid_at (status, paid_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS receipts (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  receipt_no VARCHAR(24) NOT NULL UNIQUE,
  payment_id BIGINT NOT NULL UNIQUE,
  issued_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_receipts_payment FOREIGN KEY (payment_id)
    REFERENCES payments(id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

INSERT IGNORE INTO service_categories (name, icon, description, sort_order) VALUES
('Printing Services', 'bi-printer', 'Print, photocopy, scan and document preparation.', 1),
('Life Certificate Services', 'bi-person-vcard', 'Assistance with pension and life certificate processes.', 2),
('Examination Applications', 'bi-mortarboard', 'Guidance for government and entrance exam applications.', 3),
('Aadhaar Card Services', 'bi-person-badge', 'Guidance for Aadhaar-related service requests.', 4),
('PAN Card Services', 'bi-credit-card-2-front', 'Help with PAN applications and corrections.', 5),
('Government Certificate Services', 'bi-file-earmark-check', 'Assistance with commonly requested certificates.', 6),
('CSD Services', 'bi-shield-check', 'CSD portal and application assistance.', 7),
('AFD Services', 'bi-cart-check', 'AFD portal and purchase-process assistance.', 8);

INSERT INTO services (category_id, name, description, price)
SELECT c.id, s.name, s.description, s.price FROM (
  SELECT 'Printing Services' category, 'Black and White Printout' name, 'Black and white document printing.' description, 2.00 price UNION ALL
  SELECT 'Printing Services', 'Colour Printout', 'Colour document printing.', 10.00 UNION ALL
  SELECT 'Printing Services', 'Xerox / Photocopy', 'Document photocopy service.', 2.00 UNION ALL
  SELECT 'Printing Services', 'Document Scanning', 'Scan documents to a digital file.', 10.00 UNION ALL
  SELECT 'Printing Services', 'Resume Preparation', 'Resume formatting and preparation assistance.', 100.00 UNION ALL
  SELECT 'Life Certificate Services', 'Life Certificate Application Assistance', 'Assistance preparing a life certificate request.', 100.00 UNION ALL
  SELECT 'Life Certificate Services', 'Jeevan Pramaan Assistance', 'Guidance for the Jeevan Pramaan process.', 100.00 UNION ALL
  SELECT 'Life Certificate Services', 'Pensioner Certificate Support', 'General pensioner certificate support.', 100.00 UNION ALL
  SELECT 'Examination Applications', 'TNPSC Exam Applications', 'Guidance for TNPSC exam applications.', 100.00 UNION ALL
  SELECT 'Examination Applications', 'UPSC Exam Applications', 'Guidance for UPSC exam applications.', 150.00 UNION ALL
  SELECT 'Examination Applications', 'SSC Exam Applications', 'Guidance for SSC exam applications.', 100.00 UNION ALL
  SELECT 'Examination Applications', 'Railway Exam Applications', 'Guidance for railway exam applications.', 100.00 UNION ALL
  SELECT 'Examination Applications', 'College Entrance Exam Applications', 'Guidance for college entrance applications.', 100.00 UNION ALL
  SELECT 'Examination Applications', 'Other Government Exam Applications', 'Guidance for other government exam applications.', 100.00 UNION ALL
  SELECT 'Aadhaar Card Services', 'Aadhaar Correction Assistance', 'Guidance for Aadhaar correction services.', 100.00 UNION ALL
  SELECT 'Aadhaar Card Services', 'Name Correction', 'Guidance with a name correction request.', 100.00 UNION ALL
  SELECT 'Aadhaar Card Services', 'Address Update Assistance', 'Guidance for an address update request.', 100.00 UNION ALL
  SELECT 'Aadhaar Card Services', 'Date of Birth Update Guidance', 'Guidance for date-of-birth update requests.', 100.00 UNION ALL
  SELECT 'Aadhaar Card Services', 'Mobile Number Update Guidance', 'Guidance for mobile number update requests.', 100.00 UNION ALL
  SELECT 'PAN Card Services', 'New PAN Card Application', 'Guidance for a new PAN application.', 100.00 UNION ALL
  SELECT 'PAN Card Services', 'PAN Card Correction', 'Guidance for PAN correction requests.', 100.00 UNION ALL
  SELECT 'PAN Card Services', 'Name Correction', 'Guidance for a PAN name correction.', 100.00 UNION ALL
  SELECT 'PAN Card Services', 'Date of Birth Correction', 'Guidance for a PAN date-of-birth correction.', 100.00 UNION ALL
  SELECT 'PAN Card Services', 'PAN Details Update Assistance', 'Guidance for PAN details update requests.', 100.00 UNION ALL
  SELECT 'Government Certificate Services', 'Income Certificate', 'Assistance with an income certificate application.', 100.00 UNION ALL
  SELECT 'Government Certificate Services', 'Nativity Certificate', 'Assistance with a nativity certificate application.', 100.00 UNION ALL
  SELECT 'Government Certificate Services', 'Death Certificate', 'Guidance for death certificate services.', 100.00 UNION ALL
  SELECT 'CSD Services', 'CSD Card Assistance', 'Guidance for CSD card-related services.', 100.00 UNION ALL
  SELECT 'CSD Services', 'CSD Online Portal Assistance', 'Help navigating the CSD online portal.', 100.00 UNION ALL
  SELECT 'CSD Services', 'CSD Application Guidance', 'General CSD application guidance.', 100.00 UNION ALL
  SELECT 'AFD Services', 'AFD Portal Assistance', 'Help navigating the AFD portal.', 100.00 UNION ALL
  SELECT 'AFD Services', 'Two-Wheeler Purchase Assistance', 'Guidance through the two-wheeler purchase process.', 100.00 UNION ALL
  SELECT 'AFD Services', 'Four-Wheeler Purchase Assistance', 'Guidance through the four-wheeler purchase process.', 100.00 UNION ALL
  SELECT 'AFD Services', 'Electronic Goods Purchase Assistance', 'Guidance through electronic goods purchase.', 100.00
) AS s
JOIN service_categories c ON c.name=s.category
WHERE NOT EXISTS (
  SELECT 1 FROM services existing
  WHERE existing.category_id=c.id AND existing.name=s.name
);
