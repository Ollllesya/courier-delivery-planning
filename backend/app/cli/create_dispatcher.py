import getpass
import logging
import sys

from app.db.session import get_session_factory
from app.domain.errors import DomainError
from app.repositories import user_repository
from app.services import account_service

logger = logging.getLogger(__name__)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    login = input("Логін диспетчера: ").strip()
    full_name = input("ПІБ: ").strip()
    password = getpass.getpass("Пароль (не менше 8 символів): ")
    if getpass.getpass("Повторіть пароль: ") != password:
        logger.error("Паролі не збігаються.")
        return 1
    if not login or not full_name:
        logger.error("Логін і ПІБ не можуть бути порожніми.")
        return 1
    with get_session_factory()() as db:
        if user_repository.get_user_by_login(db, login) is not None:
            logger.error("Користувач із таким логіном уже існує.")
            return 1
        try:
            account_service.create_dispatcher(db, login, full_name, password)
        except DomainError as error:
            logger.error(error.message)
            return 1
        db.commit()
    logger.info("Диспетчера «%s» створено.", login)
    return 0


if __name__ == "__main__":
    sys.exit(main())
