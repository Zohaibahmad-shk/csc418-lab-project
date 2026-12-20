"""Selenium functional tests for LabNotes (CSC418 Lab Project).

Run from the repository root after starting the application:
    APP_URL=http://localhost:15000 \\
    SELENIUM_REMOTE_URL=http://localhost:4444/wd/hub \\
    pytest tests/test_functional.py -v

The pipeline runs these tests against the Docker-built services with a
selenium/standalone-chrome container (see scripts/run-functional-tests.sh).
A screenshot is saved to screenshots/ whenever a test fails.
"""

import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

APP_URL = os.environ.get("APP_URL", "http://localhost:15000")
SELENIUM_REMOTE_URL = os.environ.get(
    "SELENIUM_REMOTE_URL", "http://localhost:4444/wd/hub"
)
SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), "..", "screenshots")


@pytest.fixture()
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    remote = webdriver.Remote(command_executor=SELENIUM_REMOTE_URL, options=options)
    remote.implicitly_wait(5)
    yield remote
    remote.quit()


def _save_screenshot(driver, name):
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    path = os.path.join(SCREENSHOT_DIR, f"{name}.png")
    driver.save_screenshot(path)
    print(f"Screenshot saved to {path}")


def test_home_page_loads(driver):
    try:
        driver.get(APP_URL)
        assert "LabNotes" in driver.title
        assert "Add a new note" in driver.find_element(By.TAG_NAME, "body").text
    except Exception:
        _save_screenshot(driver, "test_home_page_loads")
        raise


def test_create_note_appears_on_page(driver):
    title = f"Selenium test {uuid.uuid4().hex[:8]}"
    try:
        driver.get(APP_URL)
        driver.find_element(By.NAME, "title").send_keys(title)
        driver.find_element(By.NAME, "content").send_keys("Created by Selenium")
        author = driver.find_element(By.NAME, "author")
        author.clear()
        author.send_keys("zohaib")
        driver.find_element(By.CSS_SELECTOR, "form[action='/add'] button[type='submit']").click()
        WebDriverWait(driver, 10).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), title)
        )
        body = driver.find_element(By.TAG_NAME, "body").text
        assert "Created by Selenium" in body
        assert "zohaib" in body
    except Exception:
        _save_screenshot(driver, "test_create_note_appears_on_page")
        raise


def test_create_and_delete_note(driver):
    title = f"Selenium delete {uuid.uuid4().hex[:8]}"
    try:
        driver.get(APP_URL)
        driver.find_element(By.NAME, "title").send_keys(title)
        driver.find_element(By.NAME, "content").send_keys("To be deleted")
        author = driver.find_element(By.NAME, "author")
        author.clear()
        author.send_keys("zohaib")
        driver.find_element(By.CSS_SELECTOR, "form[action='/add'] button[type='submit']").click()
        WebDriverWait(driver, 10).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), title)
        )
        # The list is newest first, so the new note is the first card.
        driver.find_element(By.CSS_SELECTOR, ".note form button.del").click()
        WebDriverWait(driver, 10).until(
            lambda d: title not in d.find_element(By.TAG_NAME, "body").text
        )
    except Exception:
        _save_screenshot(driver, "test_create_and_delete_note")
        raise


def test_unknown_author_is_rejected(driver):
    try:
        driver.get(APP_URL)
        driver.find_element(By.NAME, "title").send_keys("Ghost note")
        driver.find_element(By.NAME, "content").send_keys("No such author")
        author = driver.find_element(By.NAME, "author")
        author.clear()
        author.send_keys("ghostuser")
        driver.find_element(By.CSS_SELECTOR, "form[action='/add'] button[type='submit']").click()
        WebDriverWait(driver, 10).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "Unknown user")
        )
    except Exception:
        _save_screenshot(driver, "test_unknown_author_is_rejected")
        raise
