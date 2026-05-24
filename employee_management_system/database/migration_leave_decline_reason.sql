-- Run once on existing database (SSMS or sqlcmd)
USE EmployeeManagementDB;
GO

IF COL_LENGTH('dbo.LeaveRequests', 'AdminDeclineReason') IS NULL
BEGIN
    ALTER TABLE dbo.LeaveRequests ADD AdminDeclineReason NVARCHAR(500) NULL;
END
GO

-- Optional: make employee Reason required for new rows (existing NULLs may remain)
-- ALTER TABLE dbo.LeaveRequests ALTER COLUMN Reason NVARCHAR(500) NOT NULL;
GO
