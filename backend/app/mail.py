"""Send the sign-up code by email."""
import os
import smtplib
import ssl
from email.message import EmailMessage


def read_settings():
    if not os.path.exists('.env'):
        return {}
    with open('.env') as file:
        return dict(line.strip().split('=', 1) for line in file if '=' in line)


def send_code(email, code):
    settings = read_settings()
    if not settings.get('MAIL_PASSWORD'):
        print('No email settings yet. Code for', email, 'is', code)
        return

    message = EmailMessage()
    message['Subject'] = 'Your InterNest code: ' + code
    message['From'] = settings['MAIL_ADDRESS']
    message['To'] = email
    message.set_content('Your InterNest code is ' + code + '. It works for 10 minutes.')

    secure = ssl.create_default_context()
    with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=15, context=secure) as server:
        server.login(settings['MAIL_ADDRESS'], settings['MAIL_PASSWORD'].replace(' ', ''))
        server.send_message(message)