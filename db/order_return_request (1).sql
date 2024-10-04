-- phpMyAdmin SQL Dump
-- version 5.2.0
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Oct 01, 2024 at 03:11 PM
-- Server version: 10.4.27-MariaDB
-- PHP Version: 7.4.33

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `order_return_request`
--

-- --------------------------------------------------------

--
-- Table structure for table `alembic_version`
--

CREATE TABLE `alembic_version` (
  `version_num` varchar(32) NOT NULL
) ENGINE=MyISAM DEFAULT CHARSET=utf8 COLLATE=utf8_general_ci;

--
-- Dumping data for table `alembic_version`
--

INSERT INTO `alembic_version` (`version_num`) VALUES
('c8835ceb2a99');

-- --------------------------------------------------------

--
-- Table structure for table `return_request`
--

CREATE TABLE `return_request` (
  `id` varchar(36) NOT NULL,
  `customer_email` varchar(120) NOT NULL,
  `line_item_name` varchar(255) NOT NULL,
  `line_item_id` varchar(50) NOT NULL,
  `order_id` varchar(50) NOT NULL,
  `quantity` int(11) NOT NULL,
  `reason` varchar(50) NOT NULL,
  `tracking_number` varchar(100) DEFAULT NULL,
  `shipping_carrier` varchar(100) DEFAULT NULL,
  `created_at` datetime DEFAULT NULL,
  `status` varchar(20) DEFAULT NULL,
  `line_item_price` decimal(10,2) NOT NULL,
  `comments` text DEFAULT NULL
) ENGINE=MyISAM DEFAULT CHARSET=utf8 COLLATE=utf8_general_ci;

--
-- Dumping data for table `return_request`
--

INSERT INTO `return_request` (`id`, `customer_email`, `line_item_name`, `line_item_id`, `order_id`, `quantity`, `reason`, `tracking_number`, `shipping_carrier`, `created_at`, `status`, `line_item_price`, `comments`) VALUES
('e1520a29-1378-460b-8dcb-f4013e587c1c', 'hasibur@techievolve.com', 'Copy of Example T-Shirt - Medium / Blue', '14274460221476', '5610777346084', 1, 'Return and Refund', '1234', 'DTDC', '2024-09-29 10:50:24', 'Approved', '0.00', 'qwefr3w2r23r23'),
('91c76b56-2bb0-486a-baee-16ec50c0039e', 'hasibur@techievolve.com', 'cold forest', '14274460287012', '5610777346084', 3, 'Return', '1234', 'DTDC', '2024-09-29 10:50:24', 'Rejected', '0.00', 'gergre'),
('845df394-2b2d-499e-a5cc-4bd5a62e9521', 'hasibur@techievolve.com', 'iphone Tough Cases - iPhone 15 / Glossy', '14274460221476', '5610777346084', 1, 'Return', 'adae1234', 'E kart', '2024-09-29 10:53:14', 'Pending', '0.00', NULL),
('f2104f29-6f0f-40a8-9330-074d06ba107a', 'hasibur@techievolve.com', 'bitter field', '14274460221476', '5610777346084', 1, 'Return', 'w12', 'ccc', '2024-09-29 11:01:53', 'Pending', '0.00', NULL),
('23843f1a-81b5-4cf9-b17e-266a50cdc254', 'hasibur@techievolve.com', 'Copy of Example T-Shirt - ss / Red', '14274460254244', '5610777346084', 2, 'Return and Refund', 'xd5df', '1ere', '2024-09-29 11:13:16', 'Approved', '0.00', 'qdqd13ed'),
('baa8fc13-a831-4b95-9cbd-2ea1a3c12849', 'hasibur@techievolve.com', 'cold forest', '14274460287012', '5610777346084', 5, 'Return and Refund', '1se43', 'g5t43', '2024-09-29 11:21:54', 'Rejected', '0.00', 'sfgwerf3t4wtf43t43'),
('9affd1c4-d410-43fd-ab17-ec0354fbc7c6', 'hasibur@techievolve.com', 'cold forest', '14274460287012', '5610777346084', 3, 'Return and Refund', 's12345s', 'sssss', '2024-09-29 14:10:45', 'Pending', '0.00', NULL),
('ba2e0e41-5937-463b-925e-15a4c44eaddc', 'hasibur@techievolve.com', 'bitter field', '14274460319780', '5610777346084', 1, 'Return and Refund', 's12345s', 'sssss', '2024-09-29 14:10:45', 'Pending', '0.00', NULL),
('0f9b8a7d-196e-4435-99da-d20cb055d526', 'hasibur@techievolve.com', 'iphone Tough Cases - iPhone 15 / Glossy', '14274091581476', '5610573004836', 1, 'Return and Refund', 'fbedbd', 'gwrgwergrw', '2024-09-29 14:15:55', 'Approved', '0.00', 'iPhone 15 - test'),
('0895640c-15bb-4ed8-8571-1b7028ff1b16', 'hasibur@techievolve.com', 'Copy of Example T-Shirt - Medium / Blue', '14274460221476', '5610777346084', 1, 'Return', 'fbedbd', 'gwrgwergrw', '2024-09-29 14:15:55', 'Pending', '0.00', NULL),
('59bdaca2-0ba2-40a5-9393-9ac3b8e27642', 'hasibur@techievolve.com', 'iphone Tough Cases - iPhone 15 / Glossy', '14274091581476', '5610573004836', 1, 'Return', 'tye5', '5yeyv', '2024-09-29 20:23:13', 'Pending', '0.00', NULL),
('6f54c7e6-de4c-4560-87ac-f0a5a180414e', 'hasibur@techievolve.com', 'cold forest', '14274460287012', '5610777346084', 2, 'Return and Refund', '123456tr', 'afwefw', '2024-10-01 02:53:11', 'Approved', '0.00', 'ynryj'),
('ce675d2e-cf82-43db-b3ef-9356ea072052', 'hasibur@techievolve.com', 'bitter field', '14274460319780', '5610777346084', 3, 'Return and Refund', 'qwerty', 'asdftg', '2024-10-01 02:59:13', 'Pending', '0.00', NULL),
('914e361f-6066-48fb-8219-18ea83adaf2f', 'hasibur@techievolve.com', 'Copy of Example T-Shirt - ss / Red', '14274460254244', '5610777346084', 1, 'Return and Refund', 'fcwefrwef', '23e4fdver', '2024-10-01 03:08:29', 'Approved', '25.00', 'test');

-- --------------------------------------------------------

--
-- Table structure for table `shopify_owner`
--

CREATE TABLE `shopify_owner` (
  `id` varchar(36) NOT NULL,
  `email` varchar(255) NOT NULL,
  `password` varchar(255) NOT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `created_at` datetime DEFAULT NULL,
  `updated_at` datetime DEFAULT NULL,
  `role` enum('ADMIN','USER') NOT NULL
) ENGINE=MyISAM DEFAULT CHARSET=utf8 COLLATE=utf8_general_ci;

--
-- Dumping data for table `shopify_owner`
--

INSERT INTO `shopify_owner` (`id`, `email`, `password`, `is_active`, `created_at`, `updated_at`, `role`) VALUES
('6eb315bd-4c3c-4e37-a434-acc53162ccd5', 'hasibur959@gmail.com', 'e510172ab646ff6974ae9810bedb6177', 1, '2024-09-28 00:40:58', '2024-09-28 00:40:58', 'ADMIN');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `alembic_version`
--
ALTER TABLE `alembic_version`
  ADD PRIMARY KEY (`version_num`);

--
-- Indexes for table `return_request`
--
ALTER TABLE `return_request`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `id` (`id`);

--
-- Indexes for table `shopify_owner`
--
ALTER TABLE `shopify_owner`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `id` (`id`),
  ADD UNIQUE KEY `email` (`email`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
