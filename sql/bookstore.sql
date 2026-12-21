CREATE TABLE Users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    CONSTRAINT check_user_role CHECK (role IN ('ADMIN', 'CUSTOMER')));
    
Create TABLE Customers (
    user_id INT PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone_number VARCHAR(20) NOT NULL,
    shipping_address VARCHAR(255) NOT NULL,
    CONSTRAINT fk_customers_user
        FOREIGN KEY (user_id) REFERENCES Users(user_id)
        ON DELETE CASCADE ON UPDATE CASCADE);
    
CREATE TABLE Authors (
    author_id INT AUTO_INCREMENT PRIMARY KEY,
    author_name VARCHAR(150) NOT NULL);
    
CREATE TABLE Publisher (
    publisher_id INT AUTO_INCREMENT PRIMARY KEY,
    publisher_name VARCHAR(150) NOT NULL,
    address VARCHAR(255) NOT NULL,
    telephone_number VARCHAR(20) NOT NULL);
    
CREATE TABLE book (
    ISBN VARCHAR(20) PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    cover_url VARCHAR(500) NULL,
    category VARCHAR(100) NOT NULL,
    publication_year INT NOT NULL,
    selling_price DECIMAL(10, 2) NOT NULL,
    stock_quantity INT NOT NULL,
    threshold INT NOT NULL,
    publisher_id INT NOT NULL,
    CONSTRAINT check_book_price CHECK (selling_price >= 0),
    CONSTRAINT check_book_stock CHECK (stock_quantity >= 0),
    CONSTRAINT check_book_threshold CHECK (threshold >= 0),
    CONSTRAINT check_book_category CHECK (category IN ('Science', 'Art', 'Religion', 'History','Geography')),
    CONSTRAINT fk_book_publisher
        FOREIGN KEY (publisher_id) REFERENCES Publisher(publisher_id)
        ON DELETE RESTRICT ON UPDATE CASCADE);

CREATE TABLE Book_Authors (
    ISBN VARCHAR(20) NOT NULL,
    author_id INT NOT NULL,
    PRIMARY KEY (ISBN, author_id),
    CONSTRAINT fk_book
        FOREIGN KEY (ISBN) REFERENCES book(ISBN)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_author
        FOREIGN KEY (author_id) REFERENCES Authors(author_id)
        ON DELETE CASCADE ON UPDATE CASCADE );
        
CREATE TABLE Shopping_Cart (
    Cart_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    ISBN VARCHAR(20) NOT NULL,
    Items_no INT NOT NULL,
    CONSTRAINT check_items CHECK (Items_no > 0),
    CONSTRAINT uq_cart_user_book
        UNIQUE (user_id, ISBN),
    CONSTRAINT fk_shopping_customer
        FOREIGN KEY (user_id) REFERENCES Customers(user_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_cart
        FOREIGN KEY (ISBN) REFERENCES book(ISBN)
        ON DELETE CASCADE ON UPDATE CASCADE);
        
CREATE TABLE Sales_orders (
    Order_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    total_price DECIMAL(10, 2) NOT NULL,
    CONSTRAINT check_total CHECK (total_price > 0),
    CONSTRAINT fk_sales_customers
        FOREIGN KEY (user_id) REFERENCES Customers(user_id)
        ON DELETE RESTRICT ON UPDATE CASCADE);
        

CREATE TABLE Order_Details (
    Order_id INT NOT NULL,
    ISBN VARCHAR(20) NOT NULL,
    amount INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    PRIMARY KEY (Order_id, ISBN),
    CONSTRAINT check_amount CHECK (amount > 0),
    CONSTRAINT check_price CHECK (unit_price > 0),
    CONSTRAINT fk_order
        FOREIGN KEY (Order_id) REFERENCES Sales_orders(Order_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_order_book
        FOREIGN KEY (ISBN) REFERENCES book(ISBN)
        ON DELETE RESTRICT ON UPDATE CASCADE);
    
CREATE TABLE Payments (
    Payment_id INT AUTO_INCREMENT PRIMARY KEY,
    Order_id INT NULL,
    Status VARCHAR(30) NOT NULL,
    Payments_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payments_order
        FOREIGN KEY (Order_id)
        REFERENCES Sales_orders(Order_id)
        ON UPDATE CASCADE
);
    
CREATE TABLE Publisher_orders (
    Order_id INT AUTO_INCREMENT PRIMARY KEY,
    publisher_id INT NOT NULL,
    ISBN VARCHAR(20) NOT NULL,
    quantity INT NOT NULL,
    order_status VARCHAR(20) NOT NULL,
    order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT check_quantity CHECK (quantity > 0),
    CONSTRAINT check_status CHECK (order_status IN ('PENDING', 'CONFIRMED')),
    CONSTRAINT fk_publisher
        FOREIGN KEY (Publisher_id) REFERENCES Publisher(Publisher_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_publisher_book
        FOREIGN KEY (ISBN) REFERENCES book(ISBN)
        ON DELETE RESTRICT ON UPDATE CASCADE);