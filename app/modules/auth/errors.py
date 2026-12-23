from fastapi import HTTPException, status


def already_registered() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "Email or phone number is already registered")


def email_failed() -> HTTPException:
    return HTTPException(
        status.HTTP_502_BAD_GATEWAY, "Could not send the OTP email. Please try again"
    )


def invalid_otp() -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired OTP")


def invalid_credentials() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")


def invalid_token() -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def admin_only() -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")


def wrong_current_password() -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")


def same_password() -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, "New password must be different")
