"""The results database's URL: no password is built in, and none is printed."""

from hydroplan import db


def test_the_default_url_holds_no_password():
    userinfo = db.DEFAULT_URL.split("://", 1)[1].split("@", 1)[0]
    assert userinfo == "hydroplan"


def test_a_password_in_the_url_is_hidden_in_messages():
    secret = "not-a-real-one"
    shown = db.shown_url("postgresql://someone:" + secret + "@db.example:5432/runs")
    assert secret not in shown
    assert shown == "postgresql://someone:***@db.example:5432/runs"


def test_a_url_without_a_password_is_shown_as_it_is():
    assert db.shown_url("postgresql://someone@db.example:5432/runs") == "postgresql://someone@db.example:5432/runs"
