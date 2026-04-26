"""
tests/web/test_web.py

Web UI automation tests targeting Books to Scrape (https://books.toscrape.com).
A legal, purpose-built scraping/testing sandbox — no ToS issues.

Uses Page Object Model (POM) pattern for maintainability.
"""

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select


# ---------------------------------------------------------------------------
# Page Object Model
# ---------------------------------------------------------------------------

class BasePage:
    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, 10)

    def navigate_to(self, path=""):
        self.driver.get(f"{self.base_url}/{path}")

    def get_title(self):
        return self.driver.title

    def find(self, by, value):
        return self.wait.until(EC.presence_of_element_located((by, value)))

    def find_all(self, by, value):
        self.wait.until(EC.presence_of_element_located((by, value)))
        return self.driver.find_elements(by, value)


class HomePage(BasePage):
    BOOK_ARTICLES = (By.CSS_SELECTOR, "article.product_pod")
    NEXT_BUTTON   = (By.CSS_SELECTOR, "li.next a")
    CATEGORY_LINKS = (By.CSS_SELECTOR, "ul.nav-list li a")

    def get_books_on_page(self):
        return self.find_all(*self.BOOK_ARTICLES)

    def get_category_links(self):
        return self.find_all(*self.CATEGORY_LINKS)

    def click_next_page(self):
        btn = self.find(*self.NEXT_BUTTON)
        btn.click()


class BookPage(BasePage):
    BOOK_TITLE      = (By.CSS_SELECTOR, "div.product_main h1")
    PRICE           = (By.CSS_SELECTOR, "p.price_color")
    AVAILABILITY    = (By.CSS_SELECTOR, "p.availability")
    RATING          = (By.CSS_SELECTOR, "p.star-rating")
    DESCRIPTION     = (By.CSS_SELECTOR, "#product_description ~ p")
    ADD_TO_BASKET   = (By.CSS_SELECTOR, "button.btn-add-to-basket")

    def get_title(self):
        return self.find(*self.BOOK_TITLE).text

    def get_price(self):
        raw = self.find(*self.PRICE).text
        return float(raw.replace("Â£", "").replace("£", "").strip())

    def get_availability(self):
        return self.find(*self.AVAILABILITY).text.strip()

    def get_rating_class(self):
        return self.find(*self.RATING).get_attribute("class")


class CategoryPage(BasePage):
    BOOK_ARTICLES = (By.CSS_SELECTOR, "article.product_pod")
    PAGE_HEADER   = (By.CSS_SELECTOR, "div.page-header h1")

    def get_books(self):
        return self.find_all(*self.BOOK_ARTICLES)

    def get_category_name(self):
        return self.find(*self.PAGE_HEADER).text


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def home_page(browser, web_base_url):
    page = HomePage(browser, web_base_url)
    page.navigate_to()
    return page


@pytest.fixture
def book_page(browser, web_base_url):
    return BookPage(browser, web_base_url)


# ---------------------------------------------------------------------------
# Tests: Homepage
# ---------------------------------------------------------------------------

class TestHomePage:

    def test_page_title_contains_books(self, home_page):
        assert "Books" in home_page.get_title()

    def test_homepage_shows_20_books(self, home_page):
        books = home_page.get_books_on_page()
        assert len(books) == 20

    def test_all_books_have_price(self, home_page):
        books = home_page.get_books_on_page()
        for book in books:
            price_el = book.find_element(By.CSS_SELECTOR, "p.price_color")
            assert price_el.text.strip() != ""

    def test_all_books_have_title(self, home_page):
        books = home_page.get_books_on_page()
        for book in books:
            title_el = book.find_element(By.CSS_SELECTOR, "h3 a")
            assert title_el.get_attribute("title").strip() != ""

    def test_all_books_have_rating(self, home_page):
        books = home_page.get_books_on_page()
        valid_ratings = {"One", "Two", "Three", "Four", "Five"}
        for book in books:
            rating_el = book.find_element(By.CSS_SELECTOR, "p.star-rating")
            classes = rating_el.get_attribute("class").split()
            rating_word = [c for c in classes if c != "star-rating"]
            assert len(rating_word) == 1
            assert rating_word[0] in valid_ratings

    def test_category_sidebar_exists(self, home_page):
        categories = home_page.get_category_links()
        assert len(categories) > 0

    def test_next_page_navigation(self, home_page):
        initial_url = home_page.driver.current_url
        home_page.click_next_page()
        assert home_page.driver.current_url != initial_url
        assert "page-2" in home_page.driver.current_url or "catalogue" in home_page.driver.current_url


# ---------------------------------------------------------------------------
# Tests: Book detail page
# ---------------------------------------------------------------------------

class TestBookDetailPage:

    def test_book_detail_has_title(self, browser, web_base_url):
        browser.get(f"{web_base_url}/catalogue/a-light-in-the-attic_1000/index.html")
        page = BookPage(browser, web_base_url)
        title = page.get_title()
        assert title != ""
        assert len(title) > 2

    def test_book_price_is_float(self, browser, web_base_url):
        browser.get(f"{web_base_url}/catalogue/a-light-in-the-attic_1000/index.html")
        page = BookPage(browser, web_base_url)
        price = page.get_price()
        assert isinstance(price, float)
        assert price > 0

    def test_book_availability_shown(self, browser, web_base_url):
        browser.get(f"{web_base_url}/catalogue/a-light-in-the-attic_1000/index.html")
        page = BookPage(browser, web_base_url)
        availability = page.get_availability()
        assert availability != ""

    def test_book_rating_has_valid_class(self, browser, web_base_url):
        browser.get(f"{web_base_url}/catalogue/a-light-in-the-attic_1000/index.html")
        page = BookPage(browser, web_base_url)
        rating_class = page.get_rating_class()
        valid = {"One", "Two", "Three", "Four", "Five"}
        assert any(r in rating_class for r in valid)


# ---------------------------------------------------------------------------
# Tests: Category browsing
# ---------------------------------------------------------------------------

class TestCategoryBrowsing:

    def test_mystery_category_loads(self, browser, web_base_url):
        browser.get(f"{web_base_url}/catalogue/category/books/mystery_3/index.html")
        page = CategoryPage(browser, web_base_url)
        name = page.get_category_name()
        assert "Mystery" in name

    def test_category_page_has_books(self, browser, web_base_url):
        browser.get(f"{web_base_url}/catalogue/category/books/mystery_3/index.html")
        page = CategoryPage(browser, web_base_url)
        books = page.get_books()
        assert len(books) > 0

    def test_science_category_loads(self, browser, web_base_url):
        browser.get(f"{web_base_url}/catalogue/category/books/science_22/index.html")
        page = CategoryPage(browser, web_base_url)
        books = page.get_books()
        assert len(books) > 0
