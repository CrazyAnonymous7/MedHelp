# Users App Documentation

## 📖 Overview
The `users` app serves as the authentication and identity management foundation for MedHelp. Unlike standard Django setups, it implements a custom `User` model optimized for email-based login and separating sensitive authentication data from user profile preferences.

## 🔄 Authentication Flows

### 1. User Registration Flow
The registration process handles strict validation and automatic profile creation.

```mermaid
sequenceDiagram
    participant C as Client
    participant V as RegisterView
    participant S as Serializer
    participant DB as Database
    
    C->>V: POST /api/auth/register
    V->>S: Validate(email, password)
    alt Invalid Data
        S-->>V: Error (400)
        V-->>C: Validation Error
    else Valid Data
        S->>DB: Check Email Uniqueness
        S->>DB: Create User (Hashed Password)
        S->>DB: Create UserProfile (Empty)
        S-->>V: User Instance
        V->>V: Generate JWT Tokens (Access + Refresh)
        V-->>C: Success (201) + User + Tokens
    end
```

### 2. Login Flow (JWT)
We use `rest_framework_simplejwt` for stateless authentication.

```mermaid
sequenceDiagram
    participant C as Client
    participant V as LoginView
    participant DB as Database
    
    C->>V: POST /api/auth/login
    V->>DB: Verify Credentials
    alt Invalid
        V-->>C: Unauthorized (401)
    else Valid
        V->>V: Generate Access Token (5m)
        V->>V: Generate Refresh Token (24h)
        V-->>C: Success (200) + Tokens
    end
```

## 🏗️ Data Architecture

### User Model (`models.User`)
Custom model inheriting `AbstractBaseUser`.
- **`email`**: Primary identifier (Username field).
- **`tenant_id`**: Reserved for future multi-tenancy (SaaS) separation.
- **`is_verified`**: Tracks email verification status (critical for production).

### User Profile (`models.UserProfile`)
Separated from the core User model to keep auth lightweight and allow easy extension.
- **`reports_uploaded`**: Analyzing usage patterns.
- **`analyses_generated`**: Tracking AI cost per user.
- **`questions_asked`**: Monitoring engagement.

## 🛠️ Service Details

### Serializers & Validation
The `serializers.py` file enforces strict rules:
1.  **`UserRegistrationSerializer`**:
    - **Password Strength**: Uses Django's `validate_password`.
    - **Email Normalization**: Converts all emails to lowercase before checking uniqueness.
2.  **`CustomTokenObtainPairSerializer`**:
    - **Custom Claims**: Injects `email` and `name` into the JWT payload, allowing the frontend to render user info without an extra API call.

### Security Implementation
- **Throttling**: The `RegisterView` and `LoginView` use `AuthRateThrottle` (default: 5/min) to prevent brute-force attacks.
- **Sanitization**: Password fields are `write_only` and never returned in API responses.

## 📡 API Reference

| Endpoint | Method | Permission | Description |
| :--- | :--- | :--- | :--- |
| `/api/auth/register` | `POST` | `AllowAny` | Create new account & auto-login. |
| `/api/auth/login` | `POST` | `AllowAny` | Authenticate & retrieve JWT pair. |
| `/api/auth/refresh` | `POST` | `AllowAny` | Rotate access token using invalid refresh token. |
| `/api/users/me` | `GET` | `IsAuthenticated` | Get full profile details. |
| `/api/users/me` | `PATCH` | `IsAuthenticated` | Update non-sensitive fields (name). |
