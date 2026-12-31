from flask import current_app
from flask_babel import gettext as _
from splent_framework.audit import record_event
from splent_framework.db import db
from splent_framework.instances import (
    CLOSED,
    FAILED,
    READY,
    InstanceError,
    catalog,
    create_instance,
    current_instance,
    instances_on,
)
from splent_framework.instances.catalog import NAME_LENGTH, check_name
from splent_framework.instances.create import start_preparing
from splent_framework.optional import optional_module
from splent_framework.roles import ADMIN_ROLES
from splent_io.splent_feature_auth.models import User

from splent_io.splent_feature_instances.repositories import UserRepository


class InstanceRefused(ValueError):
    """What is wrong, in words for whoever tried."""


def can_see(user) -> bool:
    """Whoever administers any of them sees the list, and goes to the others
    from it. There they sign in as in any."""
    return getattr(user, "role", None) in ADMIN_ROLES and instances_on()


def can_manage(user) -> bool:
    """Whoever runs the current one. An administrator of one that ended has
    nothing to say about the rest."""
    if not can_see(user):
        return False
    current = catalog().current()
    return current is not None and current.name == current_instance()


def create(by, name: str, title: str) -> None:
    name, title = name.strip().lower(), " ".join(title.split())
    if not title or len(title) > 120:
        raise InstanceRefused(_("Write its name, of 120 characters at most."))
    try:
        check_name(name)
    except InstanceError:
        raise InstanceRefused(
            _(
                "The address has lower case letters, digits and hyphens, "
                "%(most)s at most.",
                most=NAME_LENGTH,
            )
        ) from None
    if catalog().get(name):
        raise InstanceRefused(_("There is one at that address already."))
    create_instance(current_app, name, title, account_of(by))
    record("created", name)


def again(by, name: str) -> None:
    one = catalog().get(name)
    if one is None or one.state != FAILED:
        raise InstanceRefused(_("It did not fail."))
    catalog().again(name)
    start_preparing(name, account_of(by))


def change(what: str, name: str) -> None:
    """Make it the current one, close it, open it again or forget it."""
    known = catalog()
    one = known.get(name)
    if one is None:
        raise InstanceRefused(_("It is not on the list any more."))
    if what == "close" and one.current:
        raise InstanceRefused(_("It is the current one. Make another it first."))
    needed = {"current": READY, "close": READY, "reopen": CLOSED, "forget": FAILED}
    if one.state != needed[what]:
        raise InstanceRefused(_("It has changed meanwhile. Look at it again."))
    {
        "current": known.make_current,
        "close": known.close,
        "reopen": known.reopen,
        "forget": known.forget,
    }[what](name)
    record(what, name)


def record(what: str, name: str) -> None:
    record_event(f"instances.{what}", data={"instance": name}, session=db.session())
    db.session.commit()


# -- the first account of a new one -------------------------------------------


def account_of(user) -> dict:
    """What goes from whoever creates one: how to sign in, and their name."""
    profile = getattr(user, "profile", None)
    return {
        "email": user.email,
        "password": user.password if user.has_usable_password else None,
        "name": getattr(profile, "name", ""),
        "surname": getattr(profile, "surname", ""),
    }


def first_account(instance, given: dict) -> None:
    """In the new one: whoever created it administers it. One made in the
    terminal has none yet (``splent user:create-admin``)."""
    if not given.get("email") or UserRepository().first():
        return
    user = User(email=given["email"], active=True, role="admin")
    user.set_unusable_password()
    if given.get("password"):
        user.password, user.has_usable_password = given["password"], True
    db.session.add(user)
    profiles = optional_module("splent_io.splent_feature_profile.models")
    if profiles is not None:
        user.profile = profiles.UserProfile(
            name=given.get("name") or "", surname=given.get("surname") or ""
        )
    db.session.commit()
