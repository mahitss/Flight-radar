# User Authentication & Token Lifecycles

This document describes token management, JWT token signatures, and authorization workflows.

## 1. Register & Login Workflows
1. **Signup (`POST /auth/register`)**: Inserts new user record. Password is hashed with `bcrypt`.
2. **Login (`POST /auth/login`)**: Validates credentials and returns:
   - `access_token` (expires in 15 mins)
   - `refresh_token` (expires in 7 days)
   - `token_type` ("bearer")
   - `role` ("user")

## 2. Token Verification
Backend endpoints verify tokens using `jwt.decode` with the HMAC-SHA256 signature key:
- If the token is expired, a `401 Unauthorized` exception is thrown.
- Token refresh request (`POST /auth/refresh`) validates the refresh token and returns a new access token.

## 3. Session Auditing
Key operations (e.g. login, alerts clearance, model retraining) write audit log entries to the `user_audit_logs` table (detailing user ID, event action, IP address, and timestamp).
