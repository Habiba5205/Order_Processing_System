DELIMITER $$
CREATE TRIGGER trigger_book
BEFORE UPDATE ON book
FOR EACH ROW
BEGIN
    IF NEW.stock_quantity < 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Stock quantity cannot be negative';
    END IF;
END$$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trigger_order_after_insert
AFTER INSERT ON Order_Details
FOR EACH ROW
BEGIN
    UPDATE book
    SET stock_quantity = stock_quantity - NEW.amount
    WHERE ISBN = NEW.ISBN;
END$$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trigger_order_after_delete
AFTER DELETE ON Order_Details
FOR EACH ROW
BEGIN
    UPDATE book
    SET stock_quantity = stock_quantity + OLD.amount
    WHERE ISBN = OLD.ISBN;
END$$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trigger_auto_reorder
AFTER UPDATE ON book
FOR EACH ROW
BEGIN
    IF NEW.stock_quantity <= NEW.threshold AND OLD.stock_quantity > NEW.threshold THEN
        IF NOT EXISTS (
            SELECT 1
            FROM publisher_orders
            WHERE ISBN = NEW.ISBN
              AND order_status = 'Pending'
        ) THEN
            INSERT INTO publisher_orders (ISBN, publisher_id, quantity, order_status, order_date)
            VALUES (
                NEW.ISBN,
                NEW.publisher_id,
                NEW.threshold,
                'Pending',
                CURRENT_DATE
            );
        END IF;
    END IF;
END$$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trigger_publisher_order_confirmed
AFTER UPDATE ON publisher_orders
FOR EACH ROW
BEGIN
    IF NEW.order_status = 'Confirmed' AND OLD.order_status <> 'Confirmed' THEN
        UPDATE book
        SET stock_quantity = stock_quantity + NEW.quantity
        WHERE ISBN = NEW.ISBN;
    END IF;
END$$
DELIMITER ;


