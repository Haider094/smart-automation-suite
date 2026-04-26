"""
conftest.py — Shared pytest fixtures for the Smart Automation Suite.
"""

import pytest
import requests
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("BASE_URL", "https://jsonplaceholder.typicode.com")
WEB_BASE_URL = os.getenv("WEB_BASE_URL", "https://books.toscrape.com")


# ---------------------------------------------------------------------------
# API fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def api_base_url():
    """Base URL for REST API tests."""
    return BASE_URL


@pytest.fixture(scope="session")
def api_session():
    """Shared requests.Session for API tests — reuses TCP connections."""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    yield session
    session.close()


# ---------------------------------------------------------------------------
# Web UI fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def web_base_url():
    """Base URL for Web UI tests."""
    return WEB_BASE_URL


@pytest.fixture(scope="function")
def browser():
    """
    Provides a Chrome WebDriver instance (headless).
    Quits after each test to guarantee isolation.
    """
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
    )
    driver.implicitly_wait(10)
    yield driver
    driver.quit()


# ---------------------------------------------------------------------------
# RPA / data fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def sample_csv_path(tmp_path_factory):
    """
    Creates a temporary CSV file representing a realistic RPA input,
    e.g. a list of orders to be processed.
    """
    import csv

    tmp = tmp_path_factory.mktemp("data")
    csv_path = tmp / "orders.csv"

    rows = [
        {"order_id": "ORD-001", "product": "Laptop", "qty": 2, "price": 999.99, "status": "pending"},
        {"order_id": "ORD-002", "product": "Mouse",  "qty": 5, "price":  25.00, "status": "pending"},
        {"order_id": "ORD-003", "product": "Monitor","qty": 1, "price": 399.00, "status": "shipped"},
        {"order_id": "ORD-004", "product": "Keyboard","qty": 3,"price":  79.99, "status": "pending"},
        {"order_id": "ORD-005", "product": "Webcam", "qty": 0, "price":  49.00, "status": "cancelled"},
    ]

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    return str(csv_path)
