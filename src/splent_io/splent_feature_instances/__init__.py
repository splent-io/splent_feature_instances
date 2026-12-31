"""instances: the page where whoever runs the product makes another one, on
its own from the first day, and closes those that ended.

What keeps them apart is the framework's (splent_framework.instances).
"""

from flask_babel import lazy_gettext as _l
from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.decorators.decorators import register_access_policy
from splent_framework.instances import on_instance_created
from splent_framework.nav.menu_registry import register_menu_item

from splent_io.splent_feature_instances.services import can_manage, first_account

instances_bp = create_blueprint(__name__)


def init_feature(app):
    on_instance_created("instances", first_account)
    register_access_policy("instances.admin", lambda user, *_: can_manage(user))
    register_menu_item(
        "instances",
        _l("Instances"),
        endpoint="instances.admin",
        icon="layers",
        section="admin",
        order=29,
        match=("instances.",),
    )


def inject_context_vars(app):
    return {}
