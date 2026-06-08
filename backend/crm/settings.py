import os

environment = os.getenv("DJANGO_ENV", "dev").lower()

if environment == "prod":
    from crm.settings_prod import *  # noqa: F403
else:
    from crm.settings_dev import *  # noqa: F403
