"""HTML-Mails im Ibis-Layout (nach Bennu `backend/mail_utils.py`, ohne Logo-Anhang und Queue)."""
import html

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags


def send_branded_mail(subject: str, template_name: str, context: dict, recipient_list: list[str]) -> None:
    """Rendert `template_name` (erbt von `emails/base.html`) und versendet HTML + Text-Fallback."""
    context = {'frontend_url': settings.FRONTEND_URL, **context}
    html_content = render_to_string(template_name, context)
    msg = EmailMultiAlternatives(
        subject=subject,
        body=html.unescape(strip_tags(html_content)),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=recipient_list,
    )
    msg.attach_alternative(html_content, 'text/html')
    msg.send(fail_silently=False)
