from fastapi import APIRouter, Response, status

from app.api.deps import AnyScopeUser, DbSession
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    CourierInfo,
    LoginRequest,
    UserInfo,
)
from app.services import auth_service
from app.services.auth_service import AuthResult

router = APIRouter(prefix="/auth", tags=["Авторизація"])


def _to_response(result: AuthResult) -> AuthResponse:
    courier = result.courier
    return AuthResponse(
        access_token=result.access_token,
        role=result.role,
        must_change_password=result.must_change_password,
        user=UserInfo(full_name=result.full_name, role=result.role),
        courier=CourierInfo(
            id=courier.id,
            full_name=courier.full_name,
            phone=courier.phone,
            type=courier.type,
        )
        if courier
        else None,
    )


@router.post("/login", response_model=AuthResponse, summary="Вхід (логін або телефон)")
def login(body: LoginRequest, db: DbSession) -> AuthResponse:
    return _to_response(auth_service.login(db, body.login, body.phone, body.password))


@router.post(
    "/change-password",
    response_model=AuthResponse,
    summary="Зміна пароля (також дозволено з обмеженим токеном)",
)
def change_password(body: ChangePasswordRequest, db: DbSession, user: AnyScopeUser) -> AuthResponse:
    result = auth_service.change_password(db, user, body.current_password, body.new_password)
    return _to_response(result)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Вихід")
def logout(db: DbSession, user: AnyScopeUser) -> Response:
    auth_service.logout(db, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
