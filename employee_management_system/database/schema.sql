-- Employee Management System - Microsoft SQL Server Schema
-- Run this script against your SQL Server instance to create the database objects.

IF DB_ID(N'EmployeeManagementDB') IS NULL
BEGIN
    CREATE DATABASE EmployeeManagementDB;
END
GO

USE EmployeeManagementDB;
GO

IF OBJECT_ID(N'dbo.LeaveRequests', N'U') IS NOT NULL DROP TABLE dbo.LeaveRequests;
IF OBJECT_ID(N'dbo.Attendance', N'U') IS NOT NULL DROP TABLE dbo.Attendance;
IF OBJECT_ID(N'dbo.Employees', N'U') IS NOT NULL DROP TABLE dbo.Employees;
IF OBJECT_ID(N'dbo.Admins', N'U') IS NOT NULL DROP TABLE dbo.Admins;
IF OBJECT_ID(N'dbo.Users', N'U') IS NOT NULL DROP TABLE dbo.Users;
IF OBJECT_ID(N'dbo.Departments', N'U') IS NOT NULL DROP TABLE dbo.Departments;
GO

CREATE TABLE dbo.Departments (
    DepartmentID INT IDENTITY(1, 1) NOT NULL PRIMARY KEY,
    Name NVARCHAR(100) NOT NULL UNIQUE,
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Departments_CreatedAt DEFAULT (SYSDATETIME())
);

CREATE TABLE dbo.Users (
    UserID INT IDENTITY(1, 1) NOT NULL PRIMARY KEY,
    Username NVARCHAR(50) NOT NULL UNIQUE,
    Email NVARCHAR(255) NOT NULL UNIQUE,
    PasswordHash NVARCHAR(255) NOT NULL,
    Role NVARCHAR(20) NOT NULL
        CONSTRAINT CK_Users_Role CHECK (Role IN (N'super_admin', N'admin', N'employee')),
    IsActive BIT NOT NULL CONSTRAINT DF_Users_IsActive DEFAULT (1),
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Users_CreatedAt DEFAULT (SYSDATETIME())
);

CREATE TABLE dbo.Admins (
    AdminID INT IDENTITY(1, 1) NOT NULL PRIMARY KEY,
    UserID INT NOT NULL UNIQUE
        REFERENCES dbo.Users (UserID) ON DELETE CASCADE,
    FullName NVARCHAR(200) NOT NULL,
    AdminRole NVARCHAR(20) NOT NULL
        CONSTRAINT CK_Admins_AdminRole CHECK (AdminRole IN (N'super_admin', N'admin')),
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Admins_CreatedAt DEFAULT (SYSDATETIME())
);

CREATE TABLE dbo.Employees (
    EmployeeID INT IDENTITY(1, 1) NOT NULL PRIMARY KEY,
    UserID INT NULL UNIQUE
        REFERENCES dbo.Users (UserID) ON DELETE CASCADE,
    EmployeeCode NVARCHAR(20) NOT NULL UNIQUE,
    FullName NVARCHAR(200) NOT NULL,
    Email NVARCHAR(255) NOT NULL,
    Phone NVARCHAR(20) NULL,
    Gender NVARCHAR(10) NULL,
    DateOfBirth DATE NULL,
    Address NVARCHAR(500) NULL,
    DepartmentID INT NULL
        REFERENCES dbo.Departments (DepartmentID),
    Designation NVARCHAR(100) NULL,
    Salary DECIMAL(18, 2) NULL,
    JoiningDate DATE NULL,
    ProfilePhoto NVARCHAR(255) NULL,
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Employees_CreatedAt DEFAULT (SYSDATETIME()),
    UpdatedAt DATETIME2 NULL
);

CREATE TABLE dbo.Attendance (
    AttendanceID INT IDENTITY(1, 1) NOT NULL PRIMARY KEY,
    EmployeeID INT NOT NULL
        REFERENCES dbo.Employees (EmployeeID) ON DELETE CASCADE,
    AttendanceDate DATE NOT NULL,
    Status NVARCHAR(15) NOT NULL
        CONSTRAINT CK_Attendance_Status CHECK (Status IN (N'Present', N'Absent', N'Half-Day')),
    CheckInTime TIME(0) NULL,
    CheckOutTime TIME(0) NULL,
    CONSTRAINT UQ_Attendance_Employee_Date UNIQUE (EmployeeID, AttendanceDate)
);

CREATE TABLE dbo.LeaveRequests (
    LeaveID INT IDENTITY(1, 1) NOT NULL PRIMARY KEY,
    EmployeeID INT NOT NULL
        REFERENCES dbo.Employees (EmployeeID) ON DELETE CASCADE,
    LeaveType NVARCHAR(20) NOT NULL
        CONSTRAINT CK_Leave_Type CHECK (LeaveType IN (N'Sick Leave', N'Casual Leave', N'Paid Leave')),
    StartDate DATE NOT NULL,
    EndDate DATE NOT NULL,
    Reason NVARCHAR(500) NOT NULL,
    AdminDeclineReason NVARCHAR(500) NULL,
    Status NVARCHAR(15) NOT NULL CONSTRAINT DF_Leave_Status DEFAULT (N'Pending')
        CONSTRAINT CK_Leave_Status CHECK (Status IN (N'Pending', N'Approved', N'Rejected')),
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Leave_CreatedAt DEFAULT (SYSDATETIME()),
    ProcessedByUserID INT NULL
        REFERENCES dbo.Users (UserID),
    ProcessedAt DATETIME2 NULL
);
GO

CREATE INDEX IX_Employees_DepartmentID ON dbo.Employees (DepartmentID);
CREATE INDEX IX_Attendance_Date ON dbo.Attendance (AttendanceDate);
CREATE INDEX IX_Leave_Employee ON dbo.LeaveRequests (EmployeeID);
CREATE INDEX IX_Leave_Status ON dbo.LeaveRequests (Status);
GO

-- Seed departments
INSERT INTO dbo.Departments (Name)
VALUES
    (N'Human Resources'),
    (N'Information Technology'),
    (N'Finance'),
    (N'Operations'),
    (N'Sales');
GO

PRINT 'Schema created successfully. Run: python seed.py (from project root) to create the default Super Admin user.';
