"""URL alias for the common /modeltraing typo."""

import os

os.environ["SMART_TICKET_SUPPRESS_PAGE_AUTORUN"] = "1"
from pages.model_training import render
os.environ.pop("SMART_TICKET_SUPPRESS_PAGE_AUTORUN", None)

from utils.page_bootstrap import run_protected_page, should_auto_run_page


if should_auto_run_page():
    run_protected_page(render, "Model Training")
