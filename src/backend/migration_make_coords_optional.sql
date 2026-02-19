-- Make latitude and longitude optional in field_locations
ALTER TABLE field_locations ALTER COLUMN latitude DROP NOT NULL;
ALTER TABLE field_locations ALTER COLUMN longitude DROP NOT NULL;
