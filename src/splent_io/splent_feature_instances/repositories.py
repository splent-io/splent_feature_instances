from splent_framework.repositories.BaseRepository import BaseRepository
from splent_io.splent_feature_auth.models import User


class UserRepository(BaseRepository):
    def __init__(self):
        super().__init__(User)

    def first(self) -> User | None:
        return User.query.first()
