# -*- coding: utf-8 -*-
import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import Base, async_session, engine
from app.models.user import Permission, Role, User, user_role_association, role_permission_association
from app.services.auth import hash_password


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as db:
        perms = {}
        for code, name in [
            ("user:read", "查看用户"),
            ("user:create", "创建用户"),
            ("user:update", "更新用户"),
            ("user:delete", "删除用户"),
            ("role:read", "查看角色"),
            ("role:create", "创建角色"),
            ("role:update", "更新角色"),
            ("role:delete", "删除角色"),
            ("role:assign", "分配角色/权限"),
        ]:
            p = Permission(name=name, code=code, description=name)
            db.add(p)
            perms[code] = p

        admin_role = Role(name="admin", description="系统管理员")
        admin_role.permissions = list(perms.values())
        user_role = Role(name="user", description="普通用户")
        db.add(admin_role)
        db.add(user_role)

        admin = User(
            username="admin",
            email="admin@example.com",
            hashed_password=hash_password("admin123"),
            is_active=True,
            roles=[admin_role],
        )
        db.add(admin)

        normal = User(
            username="user",
            email="user@example.com",
            hashed_password=hash_password("user123"),
            is_active=True,
            roles=[user_role],
        )
        db.add(normal)

        await db.commit()
        print("Database initialized with seed data.")


if __name__ == "__main__":
    asyncio.run(init_db())
