from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from jwt.exceptions import InvalidTokenError

from api.auth_service import auth_service


bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )

    try:

        token = credentials.credentials

        payload = auth_service.decode_access_token(token)

        user_id = payload.get("sub")

        if not user_id:
            raise credentials_exception

    except InvalidTokenError:
        raise credentials_exception

    except RuntimeError:
        raise HTTPException(
            status_code=500,
            detail="Authentication service is not configured."
        )

    user = auth_service.get_user_by_id(user_id)

    if not user:
        raise credentials_exception

    return user