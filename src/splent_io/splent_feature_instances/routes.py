from flask import abort, flash, redirect, render_template, request, url_for
from flask_babel import gettext as _
from flask_login import current_user, login_required
from splent_framework.instances import catalog

from splent_io.splent_feature_instances import instances_bp, services
from splent_io.splent_feature_instances.forms import ActionForm


def _allowed():
    if not services.can_manage(current_user):
        abort(404)


def _page(title="", name="", status=200):
    found = catalog().all()
    page = render_template(
        "instances/admin.html",
        instances=found,
        # What is being prepared is ready in seconds.
        waiting=any(one.state == "preparing" for one in found),
        root=request.script_root.rpartition("/")[0],
        host=request.host,
        manages=services.can_manage(current_user),
        title=title,
        name=name,
        form=ActionForm(),
    )
    return page, status


@instances_bp.route("/admin/instances", methods=["GET"])
@login_required
def admin():
    if not services.can_see(current_user):
        abort(404)
    return _page()


@instances_bp.route("/admin/instances", methods=["POST"])
@login_required
def create():
    _allowed()
    if not ActionForm().validate_on_submit():
        abort(400)
    title, name = request.form.get("title", ""), request.form.get("name", "")
    try:
        services.create(current_user, name, title)
    except services.InstanceRefused as refused:
        flash(str(refused), "danger")
        return _page(title, name, 400)
    flash(_("It is being prepared. It takes less than a minute."), "success")
    return redirect(url_for("instances.admin"))


@instances_bp.route(
    "/admin/instances/<name>/<any(current,close,reopen,forget,again):what>",
    methods=["POST"],
)
@login_required
def change(name, what):
    _allowed()
    if not ActionForm().validate_on_submit():
        abort(400)
    try:
        if what == "again":
            services.again(current_user, name)
        else:
            services.change(what, name)
        flash(_("Done."), "success")
    except services.InstanceRefused as refused:
        flash(str(refused), "danger")
    if what == "current" and not services.can_manage(current_user):
        # From now on this is done over there.
        root = request.script_root.rpartition("/")[0]
        return redirect(f"{root}/{name}/admin/instances")
    return redirect(url_for("instances.admin"))
