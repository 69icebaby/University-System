from settings.base import *
# Django Unfold provides the Modern Navy admin interface.
INSTALLED_APPS = ["unfold", *INSTALLED_APPS]

UNFOLD = {
    "SITE_TITLE": "University Admin",
    "SITE_HEADER": "University Management System",
    "SITE_SUBHEADER": "Administration Panel",
    "SITE_SYMBOL": "school",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "DASHBOARD_CALLBACK": "apps.dashboard.dashboard_callback",
    "COLORS": {
        "primary": {
            "50": "239 246 255",
            "100": "219 234 254",
            "200": "191 219 254",
            "300": "147 197 253",
            "400": "96 165 250",
            "500": "59 130 246",
            "600": "37 99 235",
            "700": "29 78 216",
            "800": "30 64 175",
            "900": "30 58 138",
            "950": "23 37 84",
        },
    },
}
