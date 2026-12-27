

# MediCare – Smart Pharmacy Management System

A web-based pharmacy management and billing application designed to simplify medicine catalogue management, inventory tracking, expiry monitoring, billing and sales operations.

## Overview

MediCare is a full-stack pharmacy management system developed using Python Flask and MySQL. It provides a centralized platform to manage pharmacy operations, check medicine availability, monitor stock levels, generate customer invoices and track sales.

## Key Features

- **Dashboard:** Overview of medicine catalogue, available stock, low-stock alerts and daily revenue.
- **Medicine Catalogue:** Search medicines by name, ID, manufacturer and composition, with pagination.
- **Medicine Availability:** Check medicine availability and stock information.
- **Inventory Management:** Manage medicine batches, quantities, purchase prices, selling prices and suppliers.
- **Expiry Management:** Identify expired medicines, batches expiring within 30 days and safe batches.
- **Billing System:** Generate customer bills with medicine selection, quantity and discount calculation.
- **GST Calculation:** Calculate and display CGST and SGST in the billing process.
- **Invoice Generation:** Generate invoices for completed sales.
- **Sales History:** View previous transactions, search invoices and monitor sales revenue.
- **Settings:** Manage pharmacy application settings.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | MySQL |
| Database Connectivity | PyMySQL |
| Data Handling | Pandas, OpenPyXL |
| Version Control | Git and GitHub |

## Project Structure

```text
MediCare/
│
├── app.py
├── db.py
├── import_medicines.py
├── test_db.py
│
├── data/
│   └── MediCare_Common_Medicines.xlsx
│
├── templates/
│   ├── dashboard.html
│   ├── medicines.html
│   ├── availability.html
│   ├── inventory.html
│   ├── expiry.html
│   ├── billing.html
│   ├── invoice.html
│   ├── sales_history.html
│   └── settings.html
│
└── .gitignore
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Sahana-2812/MediCare-Smart-Pharmacy-Management-System.git
cd MediCare-Smart-Pharmacy-Management-System
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install Flask PyMySQL pandas openpyxl
```

### 4. Configure MySQL

- Install and start MySQL Server.
- Create the `medicare_db` database.
- Configure your local database connection in `db.py`.
- Set up the required database tables before running the application.

### 5. Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Future Enhancements

- User authentication and role-based access.
- Automated low-stock notifications.
- Advanced sales analytics and reporting.
- PDF invoice download.
- Barcode-based medicine scanning.

## Author

**Sahana B M**

GitHub: [Sahana-2812](https://github.com/Sahana-2812)

---

*Developed as a full-stack pharmacy management project using Python Flask and MySQL.*





## Application Screenshots

### 1. Dashboard Overview
Displays total medicines, available stock, low-stock alerts and daily revenue.

![MediCare Dashboard](screenshots/dashboard.png)

### 2. Medicine Catalogue
Search and browse 10,000 medicine records with pagination.

![Medicine Catalogue](screenshots/medicines.png)

### 3. Inventory Management
Manage medicine batches, quantities, purchase prices, selling prices and expiry dates.

![Inventory Management](screenshots/inventory.png)

### 4. Medicine Availability
Check medicine stock availability and identify out-of-stock medicines.

![Medicine Availability](screenshots/availability.png)

### 5. Expiry Management
Monitor expired batches, medicines expiring within 30 days and safe stock.

![Expiry Management](screenshots/expiry.png)

### 6. Billing & Invoice
Create customer bills, add medicines, apply discounts and calculate GST.

![Billing System](screenshots/billing.png)

### 7. Sales History
Track previous transactions, invoice details and total sales revenue.

![Sales History](screenshots/sales-history.png)






