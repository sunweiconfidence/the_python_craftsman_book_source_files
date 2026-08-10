from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import Role, User
from app.schemas import RoleCreate, RoleUpdate, UserCreate, UserUpdate
from app.services.auth import hash_password, verify_password


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: UserCreate) -> User:
        user = User(
            username=data.username,
            email=data.email,
            hashed_password=hash_password(data.password),
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def get_by_id(self, user_id: str) -> User | None:
        result = await self.db.execute(
            select(User).where(User.id == user_id).options(selectinload(User.roles))
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        result = await self.db.execute(
            select(User).where(User.username == username).options(selectinload(User.roles))
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[User]:
        result = await self.db.execute(
            select(User).options(selectinload(User.roles)).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def update(self, user_id: str, data: UserUpdate) -> User | None:
        user = await self.get_by_id(user_id)
        if not user:
            return None
        update_data = data.model_dump(exclude_unset=True)
        if "password" in update_data:
            update_data["hashed_password"] = hash_password(update_data.pop("password"))
        for key, value in update_data.items():
            setattr(user, key, value)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def delete(self, user_id: str) -> bool:
        user = await self.get_by_id(user_id)
        if not user:
            return False
        await self.db.delete(user)
        await self.db.flush()
        return True

    async def authenticate(self, username: str, password: str) -> User | None:
        user = await self.get_by_username(username)
        if not user or not user.is_active:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    async def assign_roles(self, user_id: str, role_ids: list[str]) -> User | None:
        user = await self.get_by_id(user_id)
        if not user:
            return None
        result = await self.db.execute(select(Role).where(Role.id.in_(role_ids)))
        roles = list(result.scalars().all())
        user.roles = roles
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def get_user_permissions(self, user_id: str) -> set[str]:
        user = await self.get_by_id(user_id)
        if not user:
            return set()
        permissions = set()
        for role in user.roles:
            for perm in role.permissions:
                permissions.add(perm.code)
        return permissions


class RoleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: RoleCreate) -> Role:
        role = Role(name=data.name, description=data.description)
        self.db.add(role)
        await self.db.flush()
        await self.db.refresh(role)
        return role

    async def get_by_id(self, role_id: str) -> Role | None:
        result = await self.db.execute(
            select(Role)
            .where(Role.id == role_id)
            .options(selectinload(Role.permissions), selectinload(Role.users))
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Role]:
        result = await self.db.execute(
            select(Role)
            .options(selectinload(Role.permissions))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def update(self, role_id: str, data: RoleUpdate) -> Role | None:
        role = await self.get_by_id(role_id)
        if not role:
            return None
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(role, key, value)
        await self.db.flush()
        await self.db.refresh(role)
        return role

    async def delete(self, role_id: str) -> bool:
        role = await self.get_by_id(role_id)
        if not role:
            return False
        await self.db.delete(role)
        await self.db.flush()
        return True

    async def assign_permissions(self, role_id: str, permission_ids: list[str]) -> Role | None:
        from app.models.user import Permission

        role = await self.get_by_id(role_id)
        if not role:
            return None
        result = await self.db.execute(
            select(Permission).where(Permission.id.in_(permission_ids))
        )
        permissions = list(result.scalars().all())
        role.permissions = permissions
        await self.db.flush()
        await self.db.refresh(role)
        return role
