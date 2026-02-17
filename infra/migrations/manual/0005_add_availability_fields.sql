-- Add is_available and notes fields to availability_slots table
ALTER TABLE availability_slots 
ADD COLUMN is_available BOOLEAN NOT NULL DEFAULT TRUE,
ADD COLUMN notes VARCHAR(500);
