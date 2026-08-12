from webscraper.shared.ports import NotifierPort


class EmailNotifier(NotifierPort):
    def __init__(self, smtp_host: str = "localhost", smtp_port: int = 25,
                 smtp_user: str = "", smtp_password: str = ""):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password

    async def send(self, to: str, subject: str, body: str) -> bool:
        import smtplib
        from email.mime.text import MIMEText

        msg = MIMEText(body, "plain")
        msg["Subject"] = subject
        msg["To"] = to
        msg["From"] = self.smtp_user or "webscraper@localhost"

        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as s:
                if self.smtp_user and self.smtp_password:
                    s.starttls()
                    s.login(self.smtp_user, self.smtp_password)
                s.send_message(msg)
            return True
        except Exception:
            return False
