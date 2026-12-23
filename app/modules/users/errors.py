from fastapi import HTTPException, status


def user_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "User not found")


def cannot_approve() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "User is already approved")


def not_pending() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "Only pending requests can be rejected")


def email_failed() -> HTTPException:
    return HTTPException(
        status.HTTP_502_BAD_GATEWAY, "Could not send the email. The user was not approved"
    )
