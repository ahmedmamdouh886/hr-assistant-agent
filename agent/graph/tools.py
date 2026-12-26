import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import dotenv_values, find_dotenv, load_dotenv
from langchain_core.tools import tool

ENV_PATH = find_dotenv() or find_dotenv(usecwd=True)
load_dotenv(ENV_PATH, override=True)


@tool
def send_mail_tool(subject: str, body: str, receiver_email: str):
    """
    Send an email using Gmail's SMTP server with enhanced error handling and logging.

    Args:
        subject (str): Subject of the email.
        body (str): Body content of the email.
        receiver_email (str): Recipient's email address.

    Returns:
        str: Success or error message with detailed information.
    """

    print("--- Sending email tool. ---")

    return send_mail(subject, body, receiver_email)


def send_mail(subject: str, body: str, receiver_email: str):
    """
    Send a plain-text email to receiver_email with the given subject and body.

    Args:
        subject (str): Subject of the email.
        body (str): Body of the email.
        receiver_email (str): Receiver email.

    Returns:
        str: Email successfully sent to receiver_email or failure.
    """

    try:
        validate_env()

        sender = os.environ["EMAIL_USER"]
        password = os.environ["EMAIL_PASSWORD"]

        msg = MIMEMultipart()
        msg["From"] = sender
        msg["To"] = receiver_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
            server.starttls()
            server.login(sender, password)
            print("--- SMTP sending message ---")
            res = server.send_message(msg)
            print(f"--- SMTP sending message output: {res} ---")

        return f"Email successfully sent to {receiver_email}"

    except smtplib.SMTPAuthenticationError as e:
        return f"Error: authentication failed, use a Gmail App Password. {e}"
    except Exception as e:
        return f"Error: {type(e).__name__}: {e}"


def validate_env():
    """
    Validate the environment variables.
    """

    missing = [n for n in ("EMAIL_USER", "EMAIL_PASSWORD") if not os.environ.get(n)]
    if missing:
        keys = list(dotenv_values(ENV_PATH)) if ENV_PATH else []
        raise RuntimeError(
            f"Missing: {', '.join(missing)} | .env used: {ENV_PATH or 'NOT FOUND'} "
            f"| keys in it: {keys} | script: {__file__} | cwd: {os.getcwd()}"
        )
