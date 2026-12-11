import subprocess
import time
from contextlib import contextmanager
from uuid import uuid4

import pytest
import requests
from playwright.sync_api import sync_playwright
from sqlalchemy import text

from app.database import Base, engine, get_sessionmaker
from app.models.user import User


def create_fake_user():
    suffix = uuid4().hex
    return {
        "first_name": "Test",
        "last_name": "User",
        "email": f"{suffix}@example.com",
        "username": f"user_{suffix}",
        "password": "Password123",
    }


@contextmanager
def managed_db_session():
    SessionLocal = get_sessionmaker(engine)
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@pytest.fixture(scope="session")
def db_engine():
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    User.metadata.create_all(bind=engine)
    yield engine


@pytest.fixture
def db_session(db_engine):
    SessionLocal = get_sessionmaker(db_engine)
    session = SessionLocal()
    try:
        session.execute(text("TRUNCATE TABLE users RESTART IDENTITY CASCADE"))
        session.commit()
        yield session
    finally:
        session.rollback()
        session.execute(text("TRUNCATE TABLE users RESTART IDENTITY CASCADE"))
        session.commit()
        session.close()


@pytest.fixture
def fake_user_data():
    return create_fake_user()


@pytest.fixture
def seed_users(db_session):
    users = [User(**create_fake_user()) for _ in range(3)]
    db_session.add_all(users)
    db_session.commit()
    return users


@pytest.fixture
def test_user(db_session):
    user = User(**create_fake_user())
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

@pytest.fixture(scope='session')
def fastapi_server():
    """
    Fixture to start the FastAPI server before E2E tests and stop it after tests complete.
    """
    # Start FastAPI app
    fastapi_process = subprocess.Popen(['python', 'main.py'])
    
    # Define the URL to check if the server is up
    server_url = 'http://127.0.0.1:8000/'
    
    # Wait for the server to start by polling the root endpoint
    timeout = 30  # seconds
    start_time = time.time()
    server_up = False
    
    print("Starting FastAPI server...")
    
    while time.time() - start_time < timeout:
        try:
            response = requests.get(server_url)
            if response.status_code == 200:
                server_up = True
                print("FastAPI server is up and running.")
                break
        except requests.exceptions.ConnectionError:
            pass
        time.sleep(1)
    
    if not server_up:
        fastapi_process.terminate()
        raise RuntimeError("FastAPI server failed to start within timeout period.")
    
    yield
    
    # Terminate FastAPI server
    print("Shutting down FastAPI server...")
    fastapi_process.terminate()
    fastapi_process.wait()
    print("FastAPI server has been terminated.")

@pytest.fixture(scope="session")
def playwright_instance_fixture():
    """
    Fixture to manage Playwright's lifecycle.
    """
    with sync_playwright() as p:
        yield p

@pytest.fixture(scope="session")
def browser(playwright_instance_fixture):
    """
    Fixture to launch a browser instance.
    """
    browser = playwright_instance_fixture.chromium.launch(headless=True)
    yield browser
    browser.close()

@pytest.fixture(scope="function")
def page(browser):
    """
    Fixture to create a new page for each test.
    """
    page = browser.new_page()
    yield page
    page.close()
