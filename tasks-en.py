import os
import shutil

from robocorp import browser
from robocorp.tasks import task
from RPA.Archive import Archive
from RPA.HTTP import HTTP
from RPA.PDF import PDF
from RPA.Tables import Tables


@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    browser.configure(slowmo=1250)

    open_robot_order_website()
    download_orders_file()
    orders = get_orders()

    for order in orders:
        fill_and_submit_orders_form(order)

    archive_receipts()
    clean_up()


def open_robot_order_website():
    """
    Navigates to the robot order website and closes the initial modal.
    """
    browser.goto("https://robotsparebinindustries.com/#/robot-order")
    close_modal()


def close_modal():
    """
    Closes the confirmation modal by clicking the OK button.
    """
    page = browser.page()
    # if page.query_selector("text=OK"):
    page.click("text=OK")


def download_orders_file():
    """
    Downloads the orders CSV file from the provided URL.
    """
    http = HTTP()
    http.download(
        url="https://robotsparebinindustries.com/orders.csv",
        overwrite=True
    )


def get_orders():
    """
    Reads and returns the robot orders from the CSV file.
    """
    csv = Tables()
    return csv.read_table_from_csv(
        "orders.csv",
        columns=["Order number", "Head", "Body", "Legs", "Address"]
    )


def fill_and_submit_orders_form(order):
    """
    Fills in the robot order form using data from the CSV file and submits the order.
    """
    page = browser.page()

    page.select_option("#head", order["Head"])
    page.click(f"input[id='id-body-{order["Body"]}']")
    page.fill(
        "input[placeholder='Enter the part number for the legs']",
        order["Legs"]
    )
    page.fill("#address", order["Address"])
    page.click("text=Preview")

    while True:
        page.click("#order")
        if page.query_selector("#order-another"):
            pdf_path = store_receipt_as_pdf(order["Order number"])
            screenshot_path = screenshot_robot(
                order["Order number"])
            embed_screenshot_to_receipt(screenshot_path, pdf_path)
            page.click("#order-another")
            close_modal()
            break

    # order_number = page.locator(
    #     ".badge.badge-success").inner_text().split("-")[-1]
    # return order_number


def store_receipt_as_pdf(order_number):
    """
    Saves the order receipt displayed on the page as a PDF file.
    """
    page = browser.page()
    receipt_html = page.locator("#receipt").inner_html()

    os.makedirs("output/receipts", exist_ok=True)
    path = f"output/receipts/Order nº {order_number}.pdf"

    PDF().html_to_pdf(receipt_html, path)
    return path


def screenshot_robot(order_number):
    """
    Takes a screenshot of the robot preview image.
    """
    page = browser.page()

    os.makedirs("output/screenshots", exist_ok=True)
    path = f"output/screenshots/Order nº {order_number}.png"

    page.locator("#robot-preview-image").screenshot(path=path)
    return path


def embed_screenshot_to_receipt(screenshot, pdf_file):
    """
    Embeds the robot screenshot into the corresponding PDF receipt.
    """
    PDF().add_watermark_image_to_pdf(
        image_path=screenshot,
        source_path=pdf_file,
        output_path=pdf_file
    )


def archive_receipts():
    """
    Archives all receipt PDF files into a single ZIP file.
    """
    Archive().archive_folder_with_zip(
        "output/receipts",
        "output/receipts.zip"
        # "receipts.zip"
    )


def clean_up():
    """
    Removes the directories used to store receipt PDFs and screenshots.
    """
    shutil.rmtree("output/receipts", ignore_errors=True)
    shutil.rmtree("output/screenshots", ignore_errors=True)
