-- Cria o banco e dois usuários: um que só lê e grava dados (app) e outro que altera a estrutura (migrações).
IF DB_ID('escudo_comercial') IS NULL CREATE DATABASE escudo_comercial;
GO
IF NOT EXISTS (SELECT 1 FROM sys.sql_logins WHERE name = 'escudo_migrator')
    CREATE LOGIN escudo_migrator WITH PASSWORD = '$(MIGRATOR_PASSWORD)', CHECK_POLICY = ON;
IF NOT EXISTS (SELECT 1 FROM sys.sql_logins WHERE name = 'escudo_app')
    CREATE LOGIN escudo_app WITH PASSWORD = '$(APP_PASSWORD)', CHECK_POLICY = ON;
GO
USE escudo_comercial;
GO
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'escudo_migrator') CREATE USER escudo_migrator FOR LOGIN escudo_migrator;
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'escudo_app') CREATE USER escudo_app FOR LOGIN escudo_app;
ALTER ROLE db_owner ADD MEMBER escudo_migrator;
ALTER ROLE db_datareader ADD MEMBER escudo_app;
ALTER ROLE db_datawriter ADD MEMBER escudo_app;
GO
